# Validation and executed dry runs

Version 0.1.0; 2026-10-12. Integrity failures block the affected revision/export; qualitative evidence gaps stay visible in honest records. These checks do not certify an award, complete investigation, student ownership or part legality.

## Acceptance checks

| ID | Severity | Target | Detection method | Resolution owner | Requirements |
| --- | --- | --- | --- | --- | --- |
| VI01 | Block inclusion | capture/inclusion metadata | Check field stages/types, immutable ID/revision/receipt and original-payload locator | publisher | R02/R04/R22 |
| VI02 | Block inclusion | attribution | Require nonempty student writer IDs resolved to member records; keep contributors distinct | student + publisher | R06 |
| VI03 | Block inclusion | primary issue | Require scalar primary_issue resolving to one issue; secondary issues must resolve | student + publisher | R03 |
| VI04 | Block export/inclusion | links/version graph | Resolve IDs, prohibit same-revision self links and cycles in corrects/supersedes revision graph; pin source/code revisions | publisher; students confirm meaning | R09/R13/R15/R24 |
| VI05 | Block affected revision | referenced assets | Verify original bytes open/are readable, upload status, path/hash; retain pending files | student upload + publisher | R08/R22 |
| VI06 | Block export | published placeholders | Inspect assembled records for unanswered prompts/template instructions; exclude TEST- IDs from real publication | publisher | R25 |
| VI07 | Block publication/change | historical edition integrity | Compare edition/source manifests and SHA256; prohibit modifying frozen edition; new correction produces new edition | publisher + authorized student publisher | R02/R13/R14/R21 |
| VI08 | Block publication | authorship boundary | Compare source/output student text exactly; any invented, paraphrased or synthetic engineering/summary/caption text needs removal | publisher + student writers | R01/R19 |
| VI09 | Block known-time export | timing representation | Validate RFC3339 offset when known, ISO date/range types and ordered bounds; retain unknown/date-only precision without midnight | student + publisher | R04/R05 |
| VI10 | Block judged publication | event submission | Confirm current event format/deadline and O2/O4 summary conflict, student adoption and publication authority | students/event contact | R18/R21/R26/R28 |
| VI11 | Conditional compliance blocker | used fabricated parts | Check student provenance and multi-view drawing availability for each used part; inspect current VUR7 and requested documentation | student designers/makers; event inspectors | R18/R29 |
| VE01 | Evidence gap / visible question | tests | Review question/method/configuration/results; missing conditions/units/repetitions stay unreported rather than invented | student test authors | R11/R16 |
| VE02 | Evidence gap / visible question | decision/investigation | Follow actual options/criteria/prototypes/test-choice-change-retest links across issue; no full-cycle requirement per entry | student issue authors | R10/R12/R16 |
| VE03 | Evidence gap / credit ownership review | figures/sources/code | Student explanation supports figure; units/credit/source use confirmed; exact code version linked | student writers | R08/R17/R20/R24 |
| VE04 | Evidence gap / conflict flag | contradictory accounts | Human comparison of claims, dates, configurations and evidence; preserve both, ask source-linked question | students who made observations | R13/R16/R28 |
| VE05 | Evidence gap / visible uncertainty | unknown or late timing | Show unknown/late/possible_late labels and ask for remembered context; no retroactive invented timestamp | student writers | R04/R05/R16 |
| VP01 | Block illegible export | rendering/navigation | Render every output page; check clipping, links, captions, table/code continuation, pagination and summaries one page | publisher; students approve content | R15/R17/R19 |
| VP02 | Quality preference | writing/visual burden | Ask students whether prompts aid faithful capture; omit unused prompts and empty sections; no decoration/length scoring claims | students | R07/R17/R25/R26 |

## Executed environment checks

Ruby Psych parsed native YAML safely and its data was compared to the canonical contract. Custom assertions checked IDs/order, field references, requirement origins and template paths; **no external formal schema validation was performed**. The TEST-ONLY dry-run script tested required metadata, literal link resolution, upload hash/path/status, work-type evidence gaps and exact body copying. A source-linked human review flag represents the deliberately contradictory fixture; the script does not claim automatic semantic contradiction detection.

Detailed machine results are in [validation-results.json](evidence/validation-results.json) and [dry-run-results.json](evidence/test-only/dry-run-results.json). The scripts are research aids, not a production notebook application.

## Fixtures and preservation boundary

All statements below are **artificial TEST-ONLY inputs**, not student work or team-season evidence. Fixture IDs use TEST-; files live exclusively in evidence/test-only and are excluded from real publication. The simulated JPEG exercises an uploaded-photo reference/hash; it contains a TEST-ONLY label and no robot. No genuine photograph or caption/evidence match is claimed. Fixture bodies are copied verbatim into eligible example fragments, never replaced with an AI-written narrative.

## F1 — Short observation with one photo upload

### TEST-F1-E1

Exact fixture wording (`body`):

> The roller rubbed the left rail once. We have not measured the gap.

Reported work: 2026-10-02 (date_only); submitted: 2026-10-02T12:03:00+03:00; late_status: unknown.
Mapping: `update` → `templates/base-entry.md` → S06, with S05 linking TEST-issue-roller. Writer TEST-member-A. Original revision TEST-F1-E1-r1; revision received 2026-10-02T12:03:00+03:00. No duplicate body in the issue view.

Cross-references: `supports` → TEST-F1-photo.

Attachments: TEST-F1-photo (verified).

Checks: literal identity/issue/links and upload checks passed for this fixture; eligible for TEST-ONLY assembly.

Remaining question: what measurement, if any, would help understand the gap? A short observation does not require an experiment. The artificial image cannot substantiate a robot caption; genuine figure explanation/legibility review remains a human check.

## F2 — Multi-date test → decision → change → retest

### TEST-F2-E1

Exact fixture wording (`body`):

> Three runs: 2 jams and 1 clear pass.

Reported work: 2026-10-03 (date_only); submitted: 2026-10-03T15:00:00+03:00; late_status: unknown.
Mapping: `test` → `templates/test-entry.md` → S06, with S05 linking TEST-issue-roller. Writer TEST-member-A. Original revision TEST-F2-E1-r1; revision received 2026-10-03T15:00:00+03:00. No duplicate body in the issue view.

Checks: literal identity/issue/links and upload checks passed for this fixture; eligible for TEST-ONLY assembly.

### TEST-F2-E2

Exact fixture wording (`body`):

> We will move the rail 2 mm away from the roller and repeat the three runs.

Reported work: 2026-10-04 (date_only); submitted: 2026-10-04T15:00:00+03:00; late_status: unknown.
Mapping: `decision` → `templates/decision-entry.md` → S06, with S05 linking TEST-issue-roller. Writer TEST-member-A. Original revision TEST-F2-E2-r1; revision received 2026-10-04T15:00:00+03:00. No duplicate body in the issue view.

Cross-references: `supports` → TEST-F2-E1.

Checks: literal identity/issue/links and upload checks passed for this fixture; eligible for TEST-ONLY assembly.

### TEST-F2-E3

Exact fixture wording (`body`):

> We moved the rail 2 mm away from the roller.

Reported work: 2026-10-05 (date_only); submitted: 2026-10-05T15:00:00+03:00; late_status: unknown.
Mapping: `update` → `templates/base-entry.md` → S06, with S05 linking TEST-issue-roller. Writer TEST-member-A. Original revision TEST-F2-E3-r1; revision received 2026-10-05T15:00:00+03:00. No duplicate body in the issue view.

Cross-references: `changes` → TEST-F2-E1; `follows` → TEST-F2-E2.

Checks: literal identity/issue/links and upload checks passed for this fixture; eligible for TEST-ONLY assembly.

### TEST-F2-E4

Exact fixture wording (`body`):

> Three runs: all clear. We have not tried a different object.

Reported work: 2026-10-06 (date_only); submitted: 2026-10-06T15:00:00+03:00; late_status: unknown.
Mapping: `test` → `templates/test-entry.md` → S06, with S05 linking TEST-issue-roller. Writer TEST-member-A. Original revision TEST-F2-E4-r1; revision received 2026-10-06T15:00:00+03:00. No duplicate body in the issue view.

Cross-references: `retests` → TEST-F2-E1; `tests` → TEST-F2-E3.

Checks: literal identity/issue/links and upload checks passed for this fixture; eligible for TEST-ONLY assembly.

The source sequence records three actual synthetic trial outcomes, the student-fixture decision, a dated 2 mm change, and three retest outcomes; original dates and text remain separate. Questions: was any other condition different, and should other objects be tested? No broad reliability claim or issue closure is inferred from three clear runs.

## F3 — Late incomplete entry and conflicting earlier observation

### TEST-F3-E0

Exact fixture wording (`body`):

> The battery indicator was green during the run.

Reported work: 2026-10-02 (date_only); submitted: 2026-10-02T12:03:00+03:00; late_status: unknown.
Mapping: `update` → `templates/base-entry.md` → S06, with S05 linking TEST-issue-roller. Writer TEST-member-A. Original revision TEST-F3-E0-r1; revision received 2026-10-02T12:03:00+03:00. No duplicate body in the issue view.

Checks: literal identity/issue/links and upload checks passed for this fixture; eligible for TEST-ONLY assembly.

### TEST-F3-E1

Exact fixture wording (`body`):

> I think the battery was low during that run. I do not remember which battery we used.

Reported work: 2026-10-02 (date_only); submitted: 2026-10-10T18:00:00+03:00; late_status: late.
Mapping: `test` → `templates/test-entry.md` → S06, with S05 linking TEST-issue-roller. Writer TEST-member-A. Original revision TEST-F3-E1-r1; revision received 2026-10-10T18:00:00+03:00. No duplicate body in the issue view.

Cross-references: `follows` → TEST-F3-E0.

Attachments: TEST-F3-photo (pending).

Checks: VI05 correctly holds this revision because its referenced upload is pending. The raw late entry remains captured; the earlier record remains eligible.

Triggered flags: VI05: Referenced upload incomplete; VE03: No student caption; VE01: Test field not reported: test_method; VE01: Test field not reported: test_configuration; VE04: Conflicting attributed observation requires student clarification.

Questions to fixture authors: which battery/configuration, what repeatable method, and what supports the remembered low-battery claim? Upload the referenced evidence or submit an attributed revision explicitly withdrawing it. The green-indicator and low-battery accounts remain separate; the publisher neither decides which is true nor converts the late account to a correction without student input. Date-only work is displayed without a fabricated hour.

## Checks deliberately not executed

No actual team notebook/member/issue dataset was supplied. Consequently no real notebook was assembled/rendered; final pagination, real summary page limits, all production link/assets and historical publication comparisons were not run. Student ownership/understanding, template adoption, current-use credits, event-specific submission, publication authority and VUR7 fabricated-part compliance require real student/event evidence. Empty source fields do not satisfy them.

Reference-source review is a separate research activity: see REFERENCE_ANALYSIS and coverage.json for exact page/method/readability coverage. Retrieval checks prove downloaded file identity/openability, not that every visual was read or every season entry is present.


## Final cross-file results

The final inventory and consistency checks below were executed after the comparison and coverage files were written. PASS applies only to the stated scope. The current official/PDF evidence audits found no material inaccuracies; they do not constitute official approval.

| Check | Result | Executed scope |
| --- | --- | --- |
| XV01 | PASS | Ruby Psych safe_load parsed native YAML; its data exactly equals canonical contract. |
| XV02 | PASS | Final inventory: all 24 required pack/evidence paths exist and are nonempty; all generated local Markdown links resolve with companion source folder present. |
| XV03 | PASS | All 29 requirement IDs and 9 section IDs exist in specification; IDs/order are unique and consecutive. |
| XV04 | PASS | All 32 entry field IDs,5 entry types and 7 template paths resolve; requirement references exist. |
| XV05 | PASS | Three TEST-ONLY walkthroughs executed; F1/F2 eligible; late F3 held for pending upload, semantic gaps/conflict retained. |
| XV06 | PASS | Every eligible fixture body, supplied test/decision answers and caption copied exactly; source/late headers and pinned relationships emitted; no replacement narrative produced. |
| XV07 | PASS | All fixture IDs use excluded TEST- prefix and stay in evidence/test-only; no real notebook created. |
| XV08 | NOT RUN | Real notebook renderer, final pagination, summary page limits and production asset/link checks require actual student records and renderer. |
| XV09 | NOT RUN | Student adoption, event summary format, fabricated-part compliance and student understanding are human/event decisions. |
| XV10 | PASS | Pinned fixture relationships resolve to exact target revisions; negative graph controls reject same-revision self links, cycles and missing revision while accepting same-entry prior-revision correction. |
| XV11 | PASS | All 32 field types/suppliers/stages and requirement references exactly match specification tables; all 29 requirement statements/origins and 9 section orders/statuses match YAML; all 16 rubric mapping IDs and cited pattern IDs resolve. |
| XV12 | PASS | Coverage visual/unviewed ranges partition each downloaded export exactly; canonical totals 2,515 text/OCR slots and 417 visual pages agree with independent logs. N8 author comparison contributes 5 extra visual pages only; nine preserved source sizes unchanged. |
| XV13 | PASS | All pack JSON parses, required deliverable inventory is complete, and generated relative file links resolve. ZIP CRC/file-list check is recorded separately after packaging. |

Official HTML/full rubric and relevant game-manual passages were reviewed; no real event listing or exhaustive Q&A audit was performed. Source coverage is in [coverage.json](evidence/coverage.json). Every-page visual inspection of the reference PDFs was not performed. Final packaging integrity is recorded in the companion outputs/packaging-report.json.
