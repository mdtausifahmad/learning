/** Render and measure lesson SVGs with a real browser font engine.
 * Usage: NODE_PATH=/path/to/node_modules node scripts/render-diagram-pngs.mjs
 * Requires Playwright and its Chromium browser. Does not access a cluster/network.
 */
import { createRequire } from 'node:module';
import { copyFile, mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const root = fileURLToPath(new URL('../', import.meta.url));
const directory = path.join(root, 'diagrams');
const only = process.argv.find(a => a.startsWith('--only='))?.slice(7).split(',');
const synthesisOnly = process.argv.includes('--synthesis');
const names = (await readdir(directory)).filter(n => /^\d\d-.*\.svg$/.test(n) && (!only || only.includes(n.slice(0, 2))) && (!synthesisOnly || n.endsWith('-synthesis.svg'))).sort();
const measureOnly = process.argv.includes('--measure-only');
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1200, height: 720 }, deviceScaleFactor: 2 });
const issues = [];
const metrics = {};
try {
  for (const name of names) {
    const svg = await readFile(path.join(directory, name), 'utf8');
    const scene = JSON.parse(await readFile(path.join(directory, name.replace('.svg', '.excalidraw')), 'utf8'));
    const frame = scene.elements.find(e => e.type === 'frame');
    await page.setViewportSize({ width: Math.ceil(frame.width), height: Math.ceil(frame.height) });
    await page.setContent(`<style>body{margin:0;background:white}svg{display:block}</style>${svg}`);
    await page.evaluate(() => document.fonts.ready);
    const measurements = await page.evaluate(() => [...document.querySelectorAll('text')].map(t => ({
      id: t.dataset.elementId, text: t.textContent, width: t.getComputedTextLength(),
      bounds: { x: t.getBBox().x, y: t.getBBox().y, width: t.getBBox().width, height: t.getBBox().height },
    })));
    metrics[name] = measurements;
    for (const m of measurements) {
      const e = scene.elements.find(e => e.id === m.id);
      if (e && m.width > e.width + 1) issues.push({ name, id: m.id, text: m.text, measured: m.width, allowed: e.width });
      if (m.bounds.x < 0 || m.bounds.y < 0 || m.bounds.x + m.bounds.width > frame.width || m.bounds.y + m.bounds.height > frame.height)
        issues.push({ name, outsideCanvas: m });
      if (e) {
        const containers = scene.elements.filter(r => r.type === 'rectangle' &&
          r.x <= e.x && r.y <= e.y && r.x + r.width >= e.x + 1 && r.y + r.height >= e.y + 1)
          .sort((a, b) => a.width * a.height - b.width * b.height);
        const r = containers[0];
        if (r && (m.bounds.x < r.x - frame.x || m.bounds.y < r.y - frame.y ||
          m.bounds.x + m.bounds.width > r.x - frame.x + r.width ||
          m.bounds.y + m.bounds.height > r.y - frame.y + r.height))
          issues.push({ name, outsideContainer: { text: m.text, id: m.id, container: r.id } });
        if (m.text.trim()) for (const other of scene.elements.filter(r => r.type === 'rectangle')) {
          const b = m.bounds, x = other.x - frame.x, y = other.y - frame.y;
          const overlaps = b.x < x + other.width && b.x + b.width > x && b.y < y + other.height && b.y + b.height > y;
          const contains = b.x >= x && b.x + b.width <= x + other.width && b.y >= y && b.y + b.height <= y + other.height;
          if (overlaps && !contains) issues.push({ name, textCrossesBoxEdge: { text: m.text, box: other.id } });
        }
      }
    }
    for (let i = 0; i < measurements.length; i++) {
      for (const b of measurements.slice(i + 1)) {
        const a = measurements[i];
        if (a.id === b.id || !a.text.trim() || !b.text.trim()) continue;
        const overlapX = Math.min(a.bounds.x + a.bounds.width, b.bounds.x + b.bounds.width) - Math.max(a.bounds.x, b.bounds.x);
        const overlapY = Math.min(a.bounds.y + a.bounds.height, b.bounds.y + b.bounds.height) - Math.max(a.bounds.y, b.bounds.y);
        if (overlapX > 1 && overlapY > 1) issues.push({ name, textOverlap: [a.text, b.text], ids: [a.id, b.id] });
      }
    }
    for (const arrow of scene.elements.filter(e => e.type === 'arrow')) {
      const points = arrow.points.map(([x, y]) => [arrow.x - frame.x + x, arrow.y - frame.y + y]);
      for (let i = 0; i < points.length - 1; i++) {
        const [x1, y1] = points[i], [x2, y2] = points[i + 1];
        for (const m of measurements.filter(m => m.text.trim())) {
          const b = m.bounds;
          const horizontal = Math.abs(y2 - y1) < 0.1 && y1 > b.y && y1 < b.y + b.height &&
            Math.min(x1, x2) < b.x + b.width && Math.max(x1, x2) > b.x;
          const vertical = Math.abs(x2 - x1) < 0.1 && x1 > b.x && x1 < b.x + b.width &&
            Math.min(y1, y2) < b.y + b.height && Math.max(y1, y2) > b.y;
          if (horizontal || vertical) issues.push({ name, arrowCrossesText: { arrow: arrow.id, id: m.id, text: m.text } });
        }
      }
    }
    if (!measureOnly) {
      const pngPath = path.join(directory, name.replace('.svg', '.png'));
      await page.locator('svg').screenshot({ path: pngPath });
      // Refresh the asset the lesson actually embeds, including when its path
      // was changed so an old preview cannot reuse the previous image URL.
      const lessonPath = path.join(root, 'docs', name.replace('.svg', '.md'));
      const markdown = await readFile(lessonPath, 'utf8');
      const embeddedPng = markdown.match(/!\[[^\]]*\]\(([^)]+\.png)\)/)?.[1];
      if (embeddedPng) {
        const embeddedPath = path.resolve(path.dirname(lessonPath), embeddedPng);
        if (!embeddedPath.startsWith(directory + path.sep)) throw new Error(`Image target is outside diagrams/: ${embeddedPng}`);
        if (embeddedPath !== pngPath) {
          await mkdir(path.dirname(embeddedPath), { recursive: true });
          await copyFile(pngPath, embeddedPath);
        }
      }
    }
    console.log(`${name}: ${measureOnly ? 'measured' : `rendered ${frame.width * 2} x ${frame.height * 2}`}; ${measurements.length} text lines checked`);
  }
} finally {
  await browser.close();
}
const report = { diagrams: names.length, issues };
if (process.env.DIAGRAM_QA_REPORT) await writeFile(process.env.DIAGRAM_QA_REPORT, JSON.stringify(report, null, 2));
if (process.env.DIAGRAM_METRICS) await writeFile(process.env.DIAGRAM_METRICS, JSON.stringify(metrics, null, 2));
if (issues.length) {
  console.error(`${issues.length} layout findings; details in DIAGRAM_QA_REPORT.`);
  process.exitCode = 1;
}
