# Initial project checkpoint

Checkpoint date: 2026-10-12. This describes the state before implementation of the first student workflow.

## Preserved work

The uploaded `VURC_2026-27_notebook-standard_v0.1.0.zip` was inspected and extracted without changes. Its SHA-256 is `edbc6425124b7a0e6d307ac219f0cd027aeec6508a9f8263877a8d5e86f3cf51`. The extracted files are retained in `audited-source/notebook-standard/`; source integrity and cross-file results are recorded in `audit-verification.json` and `cross-file-checks.json`.

The research audit reviews structure, completeness, file consistency, reference evidence, current judging guidance, student authorship, blockers and the implementation sequence. Claims and timing limitations are attributed in that document.

The implemented renderer takes structured source bundles through validation, LaTeX generation, PDF compilation, source/page mapping and fixed edition snapshots. Original payloads, source revisions, media, fonts and rendering code are preserved with hashes. Source text is escaped rather than treated as executable LaTeX.

## Verified renderer results

- 44 unit tests passed with zero skips.
- Eight end-to-end acceptance cases passed.
- Saved edition A rebuilt with identical LaTeX, page map, PDF text and PDF bytes.
- Building B did not change A; overwriting an existing edition was rejected.
- Corrections retain earlier source, tampered media/fonts are detected, both summary profiles render, and an overlong summary is rejected without shortening its text.
- Recorded visual review covers 55 notebook pages and nine separate summary pages.

| Sample | Notebook pages | Selected entries | Notebook PDF SHA-256 |
| --- | ---: | ---: | --- |
| Edition A | 14 | 11 | `311044acb620a6d1a8ba619a63c4a18b7df0aa8b9970b3241751907ef125d65c` |
| Edition B | 21 | 15 | `f92748f2719e72d9e35875ecb1c46548ae438c959de06ae5ea9acc63f44c7861` |
| Edition B, separate summaries | 20 | 15 | `1f69d13ea57d36ef2c86d1c11dd5a368b51337e8ee1231f5d4007f5028965bc5` |

Evidence: `notebook-renderer-poc/artifacts/test-only/release-demo/acceptance.json` and `visual-review.json`. The frozen source bundle and manifest in each edition make these claims inspectable. Machine checks and visual review are recorded separately.

## Runtime and boundaries

The local prototype uses Python 3.11 or newer, pinned Python dependencies, Tectonic 0.17.0, and bundled unchanged DejaVu fonts with their license. Bootstrap currently supports Apple Silicon macOS; other systems must provide the pinned compiler. First-run dependency/cache downloads may be needed. Machine runtimes and dependency caches are ignored by Git.

The renderer is implemented. The student capture interface, application database, accounts, uploads workflow, application preview/edition controls and correction workflow have not yet been implemented at this checkpoint. No real team pilot, production deployment or event acceptance has been tested.

## Next acceptance target

Complete one local browser workflow using the existing renderer contract: identify student, create issue, save entry/upload, preview PDF, freeze edition A, correct entry, freeze edition B. Verify source preservation, correction history, A remaining unchanged, useful validation feedback and persistence across an application restart. Then have students evaluate/adapt the structure before collecting real pilot notebook records.
