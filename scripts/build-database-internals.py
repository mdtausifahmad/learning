#!/usr/bin/env python3
"""Build the offline companion from unchanged uploads and reviewed enhancements."""

from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "books/sources/database-internals"
OUTPUT = ROOT / "books/database-internals.html"


def between(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def script(text):
    return between(text, "<script>", "</script>")


def correct(text):
    replacements = {
        "PACELEC": "PACELC",
        "Grounded strictly": "Independent companion",
        "Recreated from": "Illustrative model associated with supplied",
        "Recreated From": "Illustrative model associated with supplied",
        "φ reflecting crash probability": "φ reflecting heartbeat-arrival surprise, not crash probability",
        "Guaranteed overlap ensures linearizable/latest read": "Overlap is necessary here, NOT proof of linearizability",
        "Sloppy / stale quorum": "Nonintersecting read/write sets",
        "at least ${w + r - n} node(s) hold the newest write": "read and completed write sets overlap on at least ${w + r - n} node(s); reconcile versions",
        "dirty pages stay pinned": "dirty pages require WAL-before-data flushing",
        "DIRTY (Pinned)": "DIRTY (Not yet flushed)",
        "Buffer Pool (pinned)": "Buffer Pool (dirty; pinning is a separate concern)",
        "1. Pin Dirty Page": "1. Modify Cached Page",
        "Tombstone stays until bottommost level (RocksDB) or GC grace (Cassandra) to avoid resurrection.": "Keep the tombstone until older versions and active snapshots no longer need it; distributed repair also constrains removal.",
        "preserving tombstones until reaching the bottommost level": "preserving tombstones while older versions or snapshots still require them",
        "Guaranteed ≥ 1 overlapping acceptor": "Guaranteed ≥ 1 overlapping acceptor",
        "noncryptographic hashes (e.g., MD5)": "compact hashes (MD5 is a cryptographic hash with known collision weaknesses)",
        "fast noncryptographic hashes like MD5": "compact hashes rather than full values",
        "rare hash collisions are eventually caught by other background anti-entropy subsystems": "a matching digest is evidence, not a collision-free proof; use consistent encodings and appropriate hashes",
        "entire datasets match in O(1)": "root comparison takes O(1) communication after matching snapshot/range hashes have been built (subject to collisions)",
        "gossip tolerates arbitrary node crashes and link drops effortlessly": "redundant paths improve resilience, provided enough live nodes remain connected",
        "Signed digest": "Authenticated digest",
        "signed payload digests": "authenticated payload digests",
        "2f+1 matching replies still outvote f silent + f lying nodes": "two sets of 2f+1 replicas intersect in at least f+1 nodes, including an honest replica",
        "⌈3N/4⌉": "⌊3N/4⌋ + 1",
        "3f+1 or ⌊3N/4⌋ + 1": "a larger quorum satisfying the fast/classic intersection constraints",
        "foreground threads never stall on disk I/O": "buffering reduces foreground I/O; cache misses and pressure can still stall writers",
        "matching every CPU cache/disk block size": "improving locality across a hierarchy without choosing a fixed block size",
        "Space Amp (~1.1x)": "Space Amp (workload-dependent)",
        "no deterministic</text>": "no guaranteed termination</text>",
        "consensus with 1 crash.": "in all runs with 1 crash.",
        "R3 (Witness): Votes only, 0 payload!": "R3 (Witness): No readable payload",
        "Saves 33% storage while keeping R+W &gt; N": "Voting quorum is NOT a data-read quorum",
        "once 2f confirmations reach the next primary": "once the new primary assembles the required view-change certificate",
        "waits for acks from a majority of followers": "waits for a majority of voting servers, counting itself",
        "Only keys between B → D move from C to D!": "Only keys in the B → D arc move C → D",
        "Relocated: ~K/n keys (vs. ~100% with % n)": "Expected new share: K/(n+1); ring spacing matters",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def dispatch(text, names):
    for name in names:
        text = re.sub(r"\b" + name + r"\(", f"DBI.modelAction(this, '{name}', ", text)
    return text


def build():
    originals = {name: (SOURCE / f"{name}.html.txt").read_text() for name in ("part-1", "part-2", "figures")}
    parts = {name: correct(script(text)) for name, text in originals.items()}
    p1 = parts["part-1"]
    p1_data = p1[p1.index("const THEMES"):p1.index("// APPLICATION STATE")].rsplit("// ===", 1)[0]
    p1_engine = p1[p1.index("function renderVisual("):p1.index("// BOOTSTRAP")].rsplit("// ===", 1)[0]
    p1_engine = p1_engine.replace('viewBox="0 0 540 155"', 'viewBox="0 0 620 155"')
    p1_engine = p1_engine.replace("if (cells.length >= 6) return;", "if (cells.filter(c => !c.dead).length >= 6) return;")
    p1_engine = p1_engine.replace("const target = cells.find(c => !c.dead);", "const live = cells.filter(c => !c.dead); const target = live[Math.floor(live.length / 2)];")
    p1_engine = p1_engine.replace("RUM Conjecture: spending small RAM on Bloom filters dramatically reduces Read Amplification without slowing Updates.", "Bloom filters trade RAM and hash computation for fewer unnecessary reads. These are preset probes, not measured hashes.")
    p1_engine = p1_engine.replace("Can Discard WAL?", "This page still needs recovery WAL?")
    p1_engine = p1_engine.replace("canTruncateWal ? `YES` : `NO (Must flush Page A)`", "canTruncateWal ? `NO (Other consumers may retain it)` : `YES (Must flush Page A)`")
    p1_engine = p1_engine.replace("NO (Locked!)", "NO (Needs safe flush)")
    p1_engine = p1_engine.replace("Durability secured on disk!", "Update recovery record is durable.")
    p1_engine = p1_engine.replace("Now Page A can be safely evicted AND its WAL records can be discarded.", "Now Page A can be safely evicted. Checkpoints and other consumers can still require the WAL.")

    p2 = parts["part-2"]
    p2_data = p2[p2.index("const THEMES"):p2.index("/* ================= STATE")]
    p2_state = p2[p2.index("const appState"):p2.index("/* ================= PERSISTENCE")]
    p2_engine = p2[p2.index("function buildVisualHTML("):p2.index("/* ================= DUAL-INPUT")]
    p2_engine = dispatch(p2_engine, ("setVizProp", "syncQuorumN", "syncQuorumW", "syncQuorumR"))
    p2_engine = p2_engine.replace("openZoomVisual(", "DBI.enlargeModel(this, ")
    p2_engine = p2_engine.replace("const phiVal = z === 0 ? 0.3 : (0.3 + 0.45 * z * z).toFixed(2);", "const phiVal = DBI.math.phi(delay, mean, sd).toFixed(2);")
    p2_engine = p2_engine.replace("DEAD (φ ≥ 8)", "SUSPECT (φ ≥ 8)")
    p2_engine = p2_engine.replace("HEALTHY (φ < 3)", "LOW SUSPICION (φ < 3)")
    p2_engine = p2_engine.replace("read(x)→1, read(x)→2' : m === 'sequential'", "read(x)→2, read(x)→2' : m === 'sequential'")
    p2_engine = p2_engine.replace("Fast Quorum = ⌊3N/4⌋ + 1 avoids collision", "Larger fast quorum; collisions can require recovery")
    p2_engine = p2_engine.replace("TrueTime.now()", "Illustrative fixed-bound TT.now()")
    p2_engine = p2_engine.replace("Wait 2ε = ${eps * 2}ms", "Bound width ${eps * 2}ms")
    p2_engine = p2_engine.replace("Commit-Wait (${eps * 2} ms) guarantees real time &gt; s before locks release → External Consistency!", "Wait until TT.after(s): earliest &gt; s; 2ε is only the idealized fixed-bound width.")
    p2_engine = p2_engine.replace("Coordinator reads full value from R1 (v2) and lightweight MD5 digests from R2 & R3. Digests match → returns v2 fast!", "R1 returns v2; R2/R3 digests match → return v2.")
    p2_engine = p2_engine.replace("R3 digest differs! Coordinator issues full read to R3 (sees stale v1), returns v2 to client, and sends v2 repair to R3.", "R3 differs → fetch v1, reconcile to v2, repair R3.")
    p2_engine = p2_engine.replace('x="30" y="34" class="svg-head"', 'x="30" y="22" class="svg-head"')
    p2_engine = p2_engine.replace('x="650" y="34"', 'x="650" y="46"')
    p2_engine = p2_engine.replace("Returns to P2 → Max is P5! Circulate Coordinator(5)", "P1 appends ID: [2, 3, 5, 1] → forwards to P2")
    p2_engine = p2_engine.replace("`P1 appends ID: [2, 3, 5, 1] → forwards to P2`\n", "`P1 appends ID: [2, 3, 5, 1] → forwards to P2`,\n            `Returns to P2 → Max is P5! Circulate Coordinator(5)`\n")
    p2_engine = p2_engine.replace("(${v.ringStep} + 1) % 4", "(${v.ringStep} + 1) % 5")
    p2_engine = p2_engine.replace("${v.ringStep}/3", "${v.ringStep}/4").replace("v.ringStep === 3 && n.id === 5", "v.ringStep === 4 && n.id === 5")

    gallery = parts["figures"]
    gallery_data = gallery[gallery.index("const CHAPTERS"):gallery.index("const state")]
    gallery_engine = gallery[gallery.index("const DEFS_ARROW"):gallery.index("    // Initialize") if "    // Initialize" in gallery else gallery.index("    (function")]
    gallery_engine = dispatch(gallery_engine, ("setFigVar", "setFigSlider", "setInspector"))
    gallery_engine = gallery_engine.replace('viewBox="0 0 760 165" role="img" aria-label="Bw-Tree', 'viewBox="0 0 800 165" role="img" aria-label="Bw-Tree')
    gallery_engine = gallery_engine.replace("const phi = (delay * 0.95).toFixed(1);", "const phi = DBI.math.phi(delay, 1, 0.4).toFixed(1);")
    gallery_engine = gallery_engine.replace("delay >= 8 ?", "Number(phi) >= 8 ?").replace("delay >= 5 ?", "Number(phi) >= 3 ?")
    gallery_engine = gallery_engine.replace("'HEALTHY';", "'LOW SUSPICION';")
    gallery_engine = gallery_engine.replace('x1="60" y1="50" x2="700" y2="50"', 'x1="60" y1="61" x2="700" y2="61"')
    gallery_engine = gallery_engine.replace('x="68" y="44"', 'x="68" y="55"')
    gallery_engine = gallery_engine.replace("122 - delay * delay * 0.95", "125 - Math.min(12, Number(phi)) * 8")
    gallery_engine = gallery_engine.replace("114 - delay * delay * 0.95", "117 - Math.min(12, Number(phi)) * 8")
    gallery_engine = gallery_engine.replace('M 60 122 Q 300 116 460 88 T 690 24', "${Array.from({length: 101}, (_, i) => { const t=i/10; return (i?'L':'M')+' '+(60+t*62)+' '+(125-Math.min(12,DBI.math.phi(t,1,0.4))*8); }).join(' ')}")
    gallery_engine = gallery_engine.replace('x="${Math.min(580, 72 + delay * 62)}" y="${Math.max(38, 117 - Math.min(12, Number(phi)) * 8)}"', 'x="300" y="24"')
    gallery_engine = gallery_engine.replace("Sliding window estimates next heartbeat arrival;", "Illustrative normal arrival model: mean=1s, deviation=0.4s;")
    gallery_engine = gallery_engine.replace("Linear Memory Order:", "Schematic subtree grouping:")
    gallery_engine = gallery_engine.replace("keeping the newer timestamp (v4)", "keeping the newer illustrative sequence-4 value")
    # The input's illustrative merge invents k4 and puts two heads from one iterator in the heap.
    gallery_engine = gallery_engine.replace("pq: '{k1:v1, k2:v2, k2:v4}'", "pq: '{k1:v1, k2:v4}'")
    gallery_engine = gallery_engine.replace("it2: '{k4:v2}'", "it2: '{k3:v5}'").replace("pq: '{k3:v5, k4:v2}'", "pq: '{k3:v5}'")
    gallery_engine = gallery_engine.replace("3: { it1: '{}', it2: '{k3:v5}', pq: '{k3:v5}', out: '{k1:v1, k2:v4}' }", "3: { it1: '{}', it2: '{k3:v5}', pq: '{k3:v5}', out: '{k1:v1, k2:v4}' },\n          4: { it1: '{}', it2: '{}', pq: '{}', out: '{k1:v1, k2:v4, k3:v5}' }")
    modules = f"""
window.DBI = {{}};
DBI.p1 = (() => {{
{p1_data}
{p1_engine}
return {{themes: THEMES, concepts: Object.values(CONCEPTS), glossary: GLOSSARY, render: renderVisual}};
}})();
DBI.p2 = (() => {{
{p2_data}
return {{themes: THEMES, concepts: CONCEPTS, glossary: GLOSSARY, make() {{
{p2_state}
{p2_engine}
return {{state: appState.vizState, render: id => buildVisualHTML(id, true)}};
}} }};
}})();
DBI.gallery = (() => {{
{gallery_data}
return {{chapters: CHAPTERS, make() {{
const state = {{figState: {{}}}};
function getFigVar(key, fallback) {{ return state.figState[key] ?? fallback; }}
{gallery_engine}
return {{state: state.figState, render: id => RENDERERS[id](id)}};
}} }};
}})();
"""
    provenance = {
        "sources": [{"file": f"{name}.html.txt", "sha256": hashlib.sha256(text.encode()).hexdigest()} for name, text in originals.items()],
        "book": "Supplied PDF, 371 PDF pages; private reference, not included in this companion.",
    }
    template = (SOURCE / "layout.html.txt").read_text()
    css = "/* Embedded assets/navigation.css for standalone reading. */\n" + (ROOT / "assets/navigation.css").read_text() + "\n" + (SOURCE / "companion.css").read_text()
    js = "\n".join((SOURCE / name).read_text() for name in ("additions.js", "interactive-models.js", "interactions.js", "companion.js"))
    html = template.replace("<!-- INLINE_STYLE -->", f"<style>\n{css}\n</style>")
    links = "/* Embedded assets/course/links.js. */\n" + (ROOT / "assets/course/links.js").read_text()
    html = html.replace("<!-- INLINE_APP -->", f"<script>\n{modules}\nDBI.provenance = {json.dumps(provenance)};\n{js}\n{links}\n</script>")
    if re.search(r'<(?:script|link)[^>]+(?:src|href)="https?://', html):
        raise ValueError("The standalone companion must have no remote runtime dependency")
    OUTPUT.write_text(html)
    print(f"Built {OUTPUT.relative_to(ROOT)} ({len(html.encode()):,} bytes)")


if __name__ == "__main__":
    build()
