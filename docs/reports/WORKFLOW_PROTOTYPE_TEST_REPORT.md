# First student workflow: executed test report

Executed 2026-10-12, Asia/Kuwait. All engineering content used here is explicitly TEST ONLY. This report covers the local prototype, not a real student pilot or approval for an event.

## Result

The complete capture, preview, fixed-edition and correction workflow runs through the browser, local HTTP API, persistent source store and LaTeX compiler. The original project checkpoint was committed and pushed as `89e7571bbb58f59ed308032b30ea35719d2a9d77` before workflow implementation.

| Verification | Result | Evidence |
|---|---|---|
| Renderer unit tests | 44 passed | `notebook-renderer-poc/tests/` |
| Source-store unit tests | 14 passed | `workflow/tests/test_store.py` |
| Real HTTP and real compiler acceptance | 13 passed, zero skips | [Executed report](../../workflow/evidence/final-http-acceptance.json) |
| Browser workflow and interface controls | Passed the recorded scenarios | [Browser record](../../workflow/evidence/browser-checks.json) |
| Mobile and desktop layout | No horizontal overflow in checked states | [Mobile](../../workflow/evidence/workbench-mobile.png), [desktop](../../workflow/evidence/workbench-desktop.png) |
| PDF page inspection | 31 pages across six final evidence PDFs inspected | [Inspection record](../../workflow/evidence/final-pdf-review.json) |
| Interface quality gate | Passed within tested prototype scope | [Gate](../../workflow/UI_GATE.md) |
| Source syntax and whitespace | JavaScript syntax, launcher syntax and authored-source whitespace checks passed | `node --check`, `sh -n`, `git diff --check`; frozen evidence preserves literal whitespace |

## What the workflow proves

The HTTP acceptance run submits exact source text, including leading/trailing whitespace and literal HTML/LaTeX characters; verifies original upload bytes; captures unknown work timing without inventing a date; and reports missing evidence without filling it in. It creates a preview separately from the edition list, freezes edition A, saves a reasoned correction, then requests edition B before another correction arrives. B keeps the revisions selected at request time. A's SHA-256 remains unchanged.

The tests also cover stale-edit conflicts, forbidden source updates/deletions, modified source/asset detection, withdrawn attachments retained with historical revisions, inert code uploads rendered with their captions and hashes, malformed uploads, filename/path confinement, local-origin restrictions, completed artifacts after restart and interrupted-job recovery.

The separate browser scenario created a student name, issue and test entry; uploaded a marked test image; saved a preview and edition A; corrected “3 simulated passes” to “2 simulated passes” with an explicit reason; detached the image from the current revision; and generated edition B. The original writing and image remain available in source history and B's history pages. No source was rewritten by an AI model.

- [Browser edition A](../../workflow/evidence/browser-edition-a/notebook.pdf): `ad73832d459f79852eb990a6689f82745360cf58aed54bea5bad75f9e0cf9d46`
- [Browser edition B](../../workflow/evidence/browser-edition-b/notebook.pdf): `52a9d07b4108b154ec7fa5745669acf880e4825c52d3c8744425dea810f3f276`

A's current file hash still matches its original completion record after B was built. [Artifact index](../../workflow/evidence/final-artifact-index.json) locates the complete frozen exports.

## Defect found and corrected

Browser edition B initially failed the renderer's strict layout check: a long revision identifier and omission explanation produced a 1.584-point overfull line. The worker reported failure and retained the captured source. The renderer now puts the full earlier-revision identifier and explanation on separate, wrapping lines. Rebuilding the same saved revision succeeded. The failed job remains in the test publication record; A was never regenerated or replaced. Future layout-error messages also explain that a renderer fix may be needed, avoiding an instruction to change student writing merely to fit a page.

The six final evidence PDFs were rasterized and inspected page by page using contact sheets. They have readable headings, source blocks and captions, no observed clipping or overlaps, and working internal destinations checked programmatically. First-edition PDFs retain a sparse source-history page; this is a presentation refinement for the next rendering iteration.

## Practical limits and next work

The workbench uses self-declared names and loopback-only serving. It has no authenticated accounts, team isolation, hosted deployment or backup/restore workflow. Source integrity checks demonstrate preservation in this test; they do not establish who actually typed an entry. Runtime setup on a fresh machine is documented but was not repeated on a clean second machine. Browser checks used Chrome and the Codex in-app browser, not a full cross-browser or assistive-technology certification.

The next concrete step is an observed practice session: one student records a real engineering activity in a test copy, then another tries finding the question, evidence, decision and correction history. Record friction before changing the model. Next expose coauthors/contributors, credits, issue-state changes and student-written summaries already supported by the renderer contract. Then add authenticated team access and tested backup/restore before hosted use. Resolve the event-specific packaging questions identified in the [research audit](../research/VURC_notebook_standard_audit.md) before any competition submission.

To run the workbench, follow [workflow/README.md](../../workflow/README.md). Normal writing changes source records in the interface; LaTeX is generated when a preview or fixed edition is requested. A new preview reflects current entries. A fixed edition preserves the revisions and artifacts selected when it was requested.
