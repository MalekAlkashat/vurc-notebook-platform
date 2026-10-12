# Fictional renderer fixtures

Every record, name, event, drawing, code sample and engineering statement here is **TEST ONLY**. These AI-created examples are software test data and must never be presented as student-authored engineering evidence or submitted for judging. This dataset tests faithful assembly, chronology, revision history and printable layout; it demonstrates no real robot performance or compliance.

`baseline.json` contains 15 canonical entry IDs and 17 captured entry revisions. `TEST-EDITION-A` freezes the source selection at the first fictional event. `TEST-EDITION-B` adds later work, a correction, an explicit withdrawal of a pending photograph reference, revised summaries and a reopened issue. Rebuilding A from the same inputs must continue to select A's exact versions.

`negative-overlong-summary.json` is a separate negative fixture. Its event B season summary deliberately exceeds one page. It preserves its own exact source payload and checksum so the expected failure concerns the rendered page budget, rather than a corrupt source locator.

## Preserved research-pack fixtures

The complete original `evidence/test-only/fixtures.json` is copied byte for byte to `imported-originals/pack-fixtures.json`; the original JPEG is also copied without modification. Individual records are extracted as JSON for inspection. The derived fixture records preserve the F1/F2/F3 body wording, titles, submitted times, original work-time labels and reported test details. The original capture metadata stays in the copied source pack; adapted records add concrete source-file locators, explicitly mark their fictional origin and select asset IDs from the local asset registry.

The original issue has no source revision or receipt timestamps. A separate fictional issue record supplies those capture fields. It does not modify the imported issue. Two later fictional revisions demonstrate closure followed by reopening, preserving both attributed transitions.

`TEST-F1-photo` deliberately retains the supplied caption “Left roller next to the rail.” The source pack explicitly states that the JPEG depicts no robot. The asset's `fixture_flags` explain that this is a deliberate caption/bytes mismatch; a verified checksum proves byte identity, not the truth of the caption. The renderer must surface the fixture notice and must not treat this image as genuine robot evidence.

`TEST-F3-E1-r1` retains the original pending photograph and incomplete test details. It is captured and explicitly omitted from both edition streams. A new fictional `r2` withdraws the unavailable photograph reference with an attributed explanation and leaves the original body wording unchanged. Its missing test method and configuration remain evidence gaps, rather than inferred engineering text.

## Additional coverage

| Fixture | Purpose |
| --- | --- |
| `TEST-MEETING-E1` | Two writers, separate contributor, UTC instant preserved alongside receipt time |
| `TEST-CODE-E1` / `TEST-code-file` | Offset instant, Greek Unicode, literal LaTeX-sensitive characters, exact 30-line C++ attachment and version/hash |
| `TEST-DESIGN-E1` / `TEST-DESIGN-E2` | Superseded design history, reported date range, portrait image, multiview fabricated-part fixture |
| `TEST-F3-E0-r1` / `r2` | Contradictory original and correction, same record ID, pinned `corrects` relationship |
| `TEST-F3-E1-r2` | Late submission, unknown battery identity and visible incomplete test evidence |
| `TEST-STRESS-E1` | 55-row Markdown table with units, wide image, long caption, verified captionless image |
| `TEST-UNKNOWN-E1` | Explicitly unknown work time and unknown current-use credit status |
| `TEST-credit-current-r1` / `r2` | Current-use event credit snapshots pinned to exact authored versions |
| `TEST-credit-historical` | Historical credit retained at the earlier design |
| `TEST-credit-unknown` | Unknown use is not silently classified as current or historical |
| `TEST-COMP-E1` / `TEST-COMP-E2` | Multi-author recaps and event-ordered season/code/credit archives |
| `TEST-EVENT-A` / `TEST-EVENT-B` | Exact submitted snapshot attachments and version references; these JSON files are test archives, not official event submissions |
| `TEST-issue-roller-r1` / `r2` / `r3` | Open, resolved and reopened issue history; prior conclusions remain available |

All PNG images were generated locally with Pillow and carry visible fictional labels. `TEST-part-bracket` is a hypothetical part record; its drawing and provenance links test conditional section routing. No physical part was fabricated. The synthetic C++ file is not a robot control program.

Every authored source payload lives under `sources/` and excludes its own `original_payload` locator to avoid a recursive checksum. The exported record includes the relative source path and SHA-256. Asset paths are relative to this fixture directory. Pending asset bytes intentionally do not exist.

Regenerate the examples from the project folder with `python3 scripts/create_fixtures.py`. This script writes only generated fixture files and does not alter the audited source pack.
