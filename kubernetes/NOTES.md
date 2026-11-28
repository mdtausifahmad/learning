# Teaching and authoring notes

The learner explicitly asked to bring the complete Kubernetes material into the software engineering library and add many interactive diagrams because they learn visually. Keep the depth and progressive `web` thread of the imported lessons rather than replacing them with summaries.

## Visual language

Reuse `assets/course/course.css` and the shared navigation. The course layer uses Kubernetes blue `#2458a6` for intent and active steps, teal `#147565` for execution or a passed check, amber `#aa6b00` for waiting and red `#b33131` for failed checks. White `#ffffff` and pale blue `#f3f7fc` keep diagrams readable. Color is always paired with text. The shared Palatino/Georgia reading face is retained; system sans-serif distinguishes the actor boards and controls. Text stays left aligned.

The main visual device is a labeled actor board: four snapshots with actual values, a narrated transition and a text transcript. A grid keeps responsibilities visible together on desktop and wraps to two columns on mobile. The live models use state boxes, replica tokens and explicit permitted/blocked outcomes, rather than decorative animation. Native buttons, selects and numeric inputs support keyboard use; the course adds no autoplay and respects reduced motion. A filter helps find a concept among 58 lessons.

A walkthrough is a fixed trace; a live simulator recomputes bounded behavior from input. Both are simplified teaching tools, not cluster evidence. Do not turn an asynchronous diagram into a claim of strict global sequencing. Preserve the original images, SVGs, editable sources, font license and icon provenance notes.

## Authoritative content and rebuilding

- `docs/*.md` are the imported authoritative lesson/reference sources, preserved byte for byte. They are authoring inputs excluded from the published Jekyll site; generated interactive lessons are the public edition.
- `content/traces.json` contains 58 authored four-snapshot mechanisms. `scripts/build.mjs` defines the eight stages, simulator placement, reference sheets, link transformation and reading editions.
- `assets/models.js` contains pure bounded computations; `assets/interactive.js` contains the accessible controls. Keep the explanations and tests aligned with their bounds.
- Generated outputs include `index.html`, `lessons/*.html`, `reference/*.html` (except generated section indexes), `visual-lab.html`, `GUIDE.md`, `GUIDE.html` and `content/course-map.json`. Edit the inputs and rebuild them.
- The original prediction exercises and hidden explanations remain in each lesson. These are open reasoning/retrieval tasks rather than mechanically converted multiple-choice questions. Added independent tasks ask for a concrete state prediction, evidence and alternative explanation. No reading or simulator action automatically records mastery.
- `labs/`, the original Python/diagram scripts and `diagrams/` retain their source organization so relative file paths and explicit target helpers continue working. Their old evidence dates remain historical. Generated HTML editions of lab/diagram Markdown and `lab-tools/` copies of the imported scripts keep downloadable material and reading links available on the published site without altering the sources.

From the learning root:

```bash
cd kubernetes
npm install
npm run build
npm test
cd ..
python3 scripts/build-library.py
python3 scripts/build-navigation.py
python3 scripts/check-navigation.py
python3 kubernetes/scripts/check-content.py
```

The generator uses pinned `marked` 17.0.5 (Node 20 or later). In the Codex desktop runtime it can resolve the bundled package using `NODE_PATH`; no runtime dependency is sent to the learner's browser. The Python audit uses the standard library. Browser verification uses Playwright when available; see `scripts/test-browser.mjs` and its environment variables. Run the build plus navigation after changing content and verify a second build is deterministic.

The imported lab verifier scripts may create a cluster workload or overwrite recorded result files. Read their headers and lab READMEs before running them. Prefer offline verification in a disposable copy if preserving historical evidence. Do not blanket-apply alternative or example manifests.
