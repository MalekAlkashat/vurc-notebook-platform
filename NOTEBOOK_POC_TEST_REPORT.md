# Notebook rendering prototype test report

The first implementation milestone now runs locally: structured fictional entries generate LaTeX, navigable PDFs, separate summaries, preserved source bundles and frozen edition manifests. The tested prototype is available in [the project README](/Users/morshu/Documents/Codex/2026-10-12/referenced-chatgpt-conversation-this-is-an/outputs/notebook-renderer-poc/README.md).

## Automated results

All 44 unit tests passed, with no skips, including formal JSON Schema validation. Eight end-to-end cases passed: A unchanged after B, frozen replacement rejection, independent snapshot rebuild, visible correction history, media and font tampering detection, both summary profiles and overlong-summary rejection. The saved A bundle rebuilt into a byte-identical PDF. [Executed acceptance results](/Users/morshu/Documents/Codex/2026-10-12/referenced-chatgpt-conversation-this-is-an/outputs/notebook-renderer-poc/artifacts/test-only/release-demo/acceptance.json).

| Output | Result |
| --- | --- |
| Earlier edition A | 14 pages, 11 selected entries, separate season/code summaries one page each |
| Later edition B | 21 pages, 15 selected entries, correction history and reopened issue, 55-row table with repeated headers |
| Separate-summary B profile | 20 pages; current and previous submitted summaries remain reachable in the appendix |
| Source preservation | Original payloads, images/code, source revisions, fonts and rendering code hashed and retained |
| Uncertain/incomplete evidence | Questions remain visible; missing referenced bytes hold the affected revision |
| Negative summary fixture | Export rejected for exceeding the page limit; no source words shortened |

The generated PDFs and the original fixture sources use explicit TEST ONLY labels. Artificial records exercise software behavior; they are not student notebook evidence.

## Page review

The latest page-by-page review is recorded in [visual review evidence](/Users/morshu/Documents/Codex/2026-10-12/referenced-chatgpt-conversation-this-is-an/outputs/notebook-renderer-poc/artifacts/test-only/release-demo/visual-review.json). Earlier review found overly narrow contents-number spacing, a navigation anchor preceding the actual heading, and split heading/relationship metadata. Those issues were repaired before the final exports. Figures and captions are kept together, long tables repeat headers, source code wraps, and digital authors remain visible.

## What to test with students next

The next milestone is a thin application flow: identify student → create issue → save entry/upload → review → Preview PDF → Create edition → save a correction → create the next edition. Keep the proven renderer behind that flow.

Students should then evaluate/adapt the structure and supply a small real pilot dataset. Confirm that they can capture ordinary work quickly, distinguish writers from contributors, explain any correction and find the earlier version. Review one complete investigation across mechanical, code and testing entries instead of requiring every entry to contain the whole design process.

The prototype does not yet provide accounts, database storage, a student interface, deployment or event submission. Its limited Markdown vocabulary and Mac arm64 bootstrap are documented in the README. Real event packaging and applicable rules remain event-specific decisions; those did not block the fictional local rendering tests.
