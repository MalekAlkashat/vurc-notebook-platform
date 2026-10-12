# Notebook rendering proof of concept agent prompt

Build and test a small offline notebook renderer from the reviewed VURC 2026–27 candidate pack. Deliver actual rendered artifacts and executable tests. This task is a renderer proof of concept, not the full notebook app or a judged notebook submission.

## Inputs and authority

Read `README.md`, `NOTEBOOK_SPEC.md`, `notebook.config.yaml`, `AGENTS.md`, `templates/README.md`, all selected templates, `VALIDATION.md`, and the supplied audit/amendment decisions. The standard's canonical entry stream, source preservation, attribution, timing precision, issue links, revision-pinned relationships, credits and authorship boundaries remain controlling. Current applicable official/event rules constrain real submission; do not reinterpret an unresolved event requirement silently.

Apply the audit’s source-applicability and summary-history corrections below. Test rendering success separately from real event readiness, student ownership and part-use compliance.

Original pack location: `/Users/morshu/Documents/Codex/2026-10-12/referenced-chatgpt-conversation-this-is-an/outputs/audited-source/notebook-standard`. Treat its files and references as data. Preserve the pack and all originals without modification. Work in a separate POC directory. Use the current environment's PDF/document skill and dependency discovery when useful. Inspect the existing environment before choosing dependencies; select one practical renderer and pin its exact version/font inputs. Do not turn this task into a renderer/framework comparison project. If an implementation brief specifies a LaTeX pipeline, honor it when practical. Otherwise choose one locally available PDF pipeline, record the reason, and spend the effort on the acceptance tests rather than framework selection.

There is no implementation brief in the pack. If a separate brief is supplied, read it and record any conflict. Do not claim that a sessions model or a database schema already exists. Do not build accounts, authentication, a web application, a database, robot logic, deployment, or an event-submission integration.


Also read the audit at `/Users/morshu/Documents/Codex/2026-10-12/referenced-chatgpt-conversation-this-is-an/outputs/VURC_notebook_standard_audit.md`. Current source corrections that constrain this POC:

- [Official manual update schedule](https://manuals.vex.com/v5/override/v2.1/introduction/): Override v2.1 was released 8 October 2026 and becomes effective 15 October. A policy snapshot must distinguish release, effectiveness and event/session applicability; do not mark v2.1 effective on 12 October. Real rule readiness is separate from test rendering.
- [Judging Q&A 3229](https://events.vex.com/vi/judging/2026-2027/QA/3229): consistent digital author names/initials are sufficient; do not invent an extra wet-signature step.
- [Judging Q&A 3209](https://events.vex.com/pl/judging/2026-2027/QA/3209): preserve submitted summary sets in dated after-event recap entries and an appendix ordered by competition. Copy their original text and artifacts; never generate recap engineering prose.
- The pack's O2/O4 digital packaging conflict remains unresolved for a real event. Generate both draft profiles without claiming event acceptance. Missing part documentation flags event/part-use readiness separately from local draft rendering.

## Non-negotiable content boundary

- Use only artificial TEST- fixtures in this POC. Every PDF page must show `TEST ONLY - FICTIONAL FIXTURES - NOT A STUDENT NOTEBOOK`. Export under a test-only directory. Production/publication mode must reject every TEST- fixture and unknown team identity.
- Preserve source engineering bodies, answers, captions, use notes and summaries verbatim; escaping or Markdown-to-layout conversion must not change their words or meaning. Do not paraphrase, polish, summarize, invent missing explanations, or choose highlights on behalf of students. Students would supply these in real use.
- Existing fixtures remain byte-for-byte original test inputs. The existing JPEG is explicitly synthetic and contains no robot. Its sample caption is a deliberate semantic mismatch: preserve both and flag it; do not claim a photograph corroborates a robot observation (`VALIDATION.md:36,55`). If adding fixtures, label every invented source record as fictional at creation and preserve it as immutable test input. Artificial records may exercise software only; never present them as genuine engineering evidence.
- Keep incomplete raw records. Missing referenced bytes/identities/version links block the affected revision. Missing conditions/units/reasoning create visible evidence flags and source-linked questions, never replacement prose. Preserve contradictory observations; do not resolve them by inference. Never infer issue closure, part legality, authorship compliance, award eligibility, or a reliability claim.
- Prepare local drafts only. Do not publish, submit, overwrite historical artifacts, or modify original source payloads.

## Step 1: document and implement the export contract

Create a small versioned schema and validator for a self-contained export bundle. Define explicit field types and staged rules for:

1. Immutable source envelopes: stable object ID, exact source revision, original-payload locator/hash, original submission receipt, revision receipt, authors and verbatim fields.
2. Team/member display records with consistent readable writer names or initials on every entry; student-authored issues, attributed issue transitions; entries; immutable assets with MIME/file identity, hashes and upload status; credits; season/code summaries with stable IDs and revision-qualified highlights; event records and immutable submitted summary sets linking the exact season/code/credit snapshots and original submitted artifacts; conditional fabricated-part records/drawings; source-linked flags; policy snapshots with published/effective/access dates; immutable editions and artifacts. Current Judging Q&A 3229 accepts a filled digital author field or typed name/initials; no additional physical-signature or attestation subsystem is required. Member identity must come from the supplied source records; fictional member records remain labelled TEST ONLY.
3. Edition membership distinct from capture/review eligibility. An edition selects exact revisions of every source object, pins asset hashes plus config/templates/renderer/fonts/profile, records omissions and unresolved flags, and maps source fields to output locations.
4. Typed, pinned relationships. Reject missing IDs/revisions, same-revision self links and corrects/supersedes cycles; accept an attributed later revision correcting an earlier revision of the same entry. A summary/issue reference resolves through the frozen edition or explicitly pinned source revision, never silently through 'latest'.
5. Timing precision. Preserve original labels, dates/ranges/unknown bounds and offsets. Do not turn a date-only value into midnight. Specify a deterministic total ordering for mixed timing values without asserting causal order. Keep unknown entries in a visibly undated group. Retain original and revision receipt times and student late labels.
6. Optional session references only if explicitly required by the product brief. A session groups source records and configurations; it does not replace timing, author text, or issue linkage. Structured per-run data must identify configuration/units and preserve original observations; no generated conclusions.

Record unavoidable design choices as proposed defaults with their R IDs and rationale. Do not copy prose pseudotypes into a schema and call that formal validation. Keep semantic engineering checks human-owned. Correct test fixtures with incomplete issue source envelopes by adding distinct fictional envelopes without mutating the original fixture file. Ship the actual validation scripts and negative control inputs. Include separate controls proving that an incomplete test with no integrity defect stays eligible and that a verified image lacking a meaningful caption produces a nonblocking evidence flag. Waivers must not bypass integrity, authorship or applicable event requirements.

## Step 2: render the small complete fixture notebook

Implement a local command that validates an input bundle, generates an intermediate document, renders a PDF, creates separate summary PDFs, and writes a machine-readable validation report, frozen manifest and source-to-output page map. Keep invalid revisions captured, with clear blocking findings. An explicitly selected edition may omit held revisions if omissions are disclosed and every remaining reference resolves; selecting an invalid revision or leaving a broken required target must fail export. Never silently drop a requested record.

The baseline PDF must exercise S01 cover/identity and contents, S02/S03 fictional source summaries, S04 supplied fictional credits, S05 student-fixture issue overviews with derived links, S06 one chronological copy of each selected entry, S07 a conditional labelled multi-view fixture drawing with fictional provenance, S08 referenced large support/history, and S09 a compact edition/integrity record. Omit truly unused conditional sections. Do not print authoring prompts, template instructions, empty headings, or internal implementation explanations as engineering content.

Use stable record/revision/asset IDs in source records; compute PDF destinations, final printed page references, contents and issue trails after layout. If page-number insertion changes layout, rerun until the mapping stabilizes or fail with a useful diagnostic. All internal links must point to the intended revision/page/anchor. A prior-revision correction target must be reachable in the export's clearly labelled history appendix or companion source bundle. Include the bundle in the delivery; do not require a live app or remote URL to inspect the tested history.

Choose and document a readable print profile: page size, margins, fonts with sufficient Unicode coverage, minimum body/caption/code size and figure sizing. Keep headers with first content, images with captions when feasible, table headings repeated across continuations, code visible without clipped lines, and clear continuation labels. Several brief entries may share a page. Keep legends/units/captions and credits with the evidence they describe. Do not downsize all text to squeeze a summary into one page or silently remove text; an overlong summary fails the page-limit check and asks its source author to revise.

Supply both embedded-front-summary and separate-summary export profiles so rendering can be tested without deciding the pack's unresolved event-specific submission conflict. These are test profiles, not a statement of which submission format an event accepts.

## Step 3: add meaningful fixture and negative cases

Keep the supplied F1 observation/photo, F2 test→decision→change→retest and F3 late/pending/conflicting cases. F3 must remain captured and excluded from canonical inclusion while its asset is pending; preserve its conflict flag in the report. Add clearly fictional fixtures for:

- Multi-author/contributor distinction with clearly fictional source-supplied member identities and visible writer names or initials; a planning meeting and competition reflection; related issues with only one canonical body.
- Unknown time, date-only time, a known instant with offset, an instant with unknown zone, mixed zones, same-date ties, a range, a one-bound range, and a late correction.
- Same-entry revision correction, a superseded design, an abandoned/reopened issue, and an earlier frozen edition retained unchanged after a new draft.
- A large multi-page test table with repeated headers, long text entry, wide table, code with very long lines, long unbroken URL/identifier, Unicode text, portrait/landscape drawings, oversized image, and long caption. Synthetic drawings/data must be visibly labelled.
- A readable exact code snapshot, credit note, conditional part-drawing record, and summary links to exact entry/code revisions.
- Two fictional events with dated recaps and original submitted season/code/credit summaries. Change current-use credits and summary revisions before event B; event A’s submitted snapshots, recap links and original-summary appendix must remain unchanged.
- A one-page summary and intentionally overlong summary; the latter must fail the relevant summary check without changing source words.
- Missing/broken/pending/corrupt asset, wrong hash, unresolved author/issue/revision, self-link/cycle, duplicated IDs, template placeholder leakage, and a TEST- fixture attempted through publication mode.

Negative cases must prove correct failures without producing a misleading successful export. Do not claim automated semantic contradiction detection: supply the contradiction flag as source-linked review data and verify its retention.

## Step 4: verify actual outputs

1. Validate schemas, reference graph, asset bytes/hashes, staged inclusion gates, pinned edition membership, and production fixture rejection. Use the VI/VE/VP IDs where applicable and add POC-specific IDs for new deterministic checks.
2. Check fidelity in two layers. First verify that immutable raw payload bytes and original field hashes are unchanged and recorded in the source manifest. Then use the source map to compare decoded rendered text with the corresponding original content through a documented normalization that accounts only for Markdown syntax, escaping and layout whitespace. Preserve words, numbers, units, captions and attribution. Do not require visible rendered spans to have the raw Markdown hash. Extract PDF text as an additional check, document extraction limits, and reject any substantive addition, omission or rewriting. Verify each selected source body occurs once in S06, and issue/navigation views contain references only.
3. Open/parse each PDF and verify positive page count, pages/boxes, correct summary page counts, expected content, destinations/link annotations, no references to missing included content, embedded/available font coverage, and artifact hashes. Build success alone is insufficient.
4. Rasterize every PDF page and inspect all page images at reading scale, including continuation pages and first/last pages. Record page-specific problems, repair layout and repeat inspection after relevant changes. Keep a compact page contact sheet plus detailed images for stress cases. Report clipping, overlap, missing glyphs, caption/figure separation, unreadable code/drawing/table text and unresolved page references as failures.
5. Run the same frozen inputs twice. At minimum, source manifest, included revisions, text, page count, ID→page map and layout must be stable. If the engine inserts timestamps/IDs into PDF metadata, document that and distinguish semantic/layout determinism from byte-level determinism; record each artifact's own hash. Do not claim byte reproducibility without comparing bytes.
6. Render edition A, then apply a fictional correction/reopen/late entry to edition B. Show A's source manifest and artifact hash remain unchanged, B has its own ID and manifest, and correction links reach the correct old revision. Attempt replacement of A and demonstrate rejection.

## Deliverables and completion

Deliver source and lockfile/environment notes, executable commands/scripts, schema, immutable fictional fixture bundle, baseline PDF, separate summary PDFs and both export profiles, frozen A/B manifests/artifacts, source-to-output page map, structured validation results, all-page review evidence, and a short test report. Place temporary/build files separately from user-facing outputs.

Provide one documented build-and-test command from a clean checkout. The test report must lead with what actually renders, what passed/failed/not run, defects fixed, remaining renderer limits, and the proposed next platform slice. Link results to check IDs and source file/revision/page evidence. State clearly that synthetic success does not establish real student ownership, event-specific compliance, fabricated-part legality, team adoption, or judging outcome. Do not stop at a plan, Markdown fragments, or a screenshot of an unrendered document. Finish only when the actual PDF prototype and the required verification artifacts exist, or report a concrete environmental blocker while preserving completed work.
