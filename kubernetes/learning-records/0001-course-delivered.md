# Course delivery · 28 November 2026

Delivery records describe material and verification, not learner progress or mastery.

## Delivered material

The existing Kubernetes guide was imported into the learning library with all 58 lessons, four synthesis pages, glossary/defaults, original static and editable diagrams, labs and source tooling. The primary home is Quality, delivery, and operations; focused links surface the relevant material in technical foundations, architecture and security.

The interactive edition adds 58 four-snapshot guided walkthroughs, 17 bounded live models, a searchable course map, a visual lab, 14 retrieval/synthesis reference sheets, both full reading editions, course metadata and an independent capstone. Sources and rebuild instructions are recorded separately. Import hashes cover 560 source files. Original sources remain unchanged; no local binaries, kubeconfigs or cluster state were copied.

## Verification

- Navigation builder and audit passed across the library. The Kubernetes content audit checked 58 lessons, both full guides, 58 walkthroughs, 17 models, 90 HTML pages, 4,919 local links/anchors and SHA-256 preservation of all 560 imported files.
- Nineteen pure-model test groups passed, covering all 17 models, invalid inputs and every reachable rollout state under the declared budget.
- Real headless Chromium exercised the next/reset/arrow-key controls in every lesson, changed inputs and reset all 17 models, checked invalid numeric input, the lesson filter, skip-link focus, JavaScript-disabled text and direct file reading. All 90 HTML pages were checked at 1365px and 390px (180 page/viewport checks), with no document overflow, duplicate IDs, JavaScript exceptions or failed local resources. Four representative screenshots were visually inspected. [Browser report](../verification/browser-report.json).
- The original delivery verifier (with installed Helm), all eight staff sections and all six security/extension sections passed in a disposable copy. The original historical result files were not overwritten. [New offline results](../verification/imported-offline-checks.json).
- Shared course UI tests, JavaScript syntax and whitespace checks passed. The generated course and navigation were checked for deterministic rebuilding.
- Eight official-source excerpts were reviewed for the new models; the final probe-page request failed DNS resolution. Other citations retain their inherited provenance. See the resources page for exact limits.

Original cluster lab results and source-review dates remain historical. No cluster lab, credential issuance, policy installation, provider provisioning or real restore was run. Full Jekyll publication could not be tested locally because the required gems are absent (`bundle check` failed); static generation, the project-subpath browser preview and link checks passed. These local changes have not been pushed or deployed.

## Learner evidence

No independent explanations, exercise submissions or capstone results were supplied during migration. No claim of learner mastery is recorded.
