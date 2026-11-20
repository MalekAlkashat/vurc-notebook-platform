# Export contract 0.1.0

## Real-team workflow

Team installations persist their identity separately from code. Their bundles use `test_only: false`, `capture_mode: local_workflow_team`, and permanent non-TEST identifiers. Rendering real bundles applies the existing rejection of fictional records/assets/identities. This validation flag checks source integrity and test separation; it does not establish event eligibility or student authorship. No existing fictional fixture or fixed artifact is relabelled.

Real notebook manifests include `team`; their PDF headers identify the team, with working-draft labels for previews. Verification checks the team header instead of requiring a fictional-fixture notice. Original writing, correction history, source hashes, page links, and frozen-file checks still apply. Test bundles continue to require their test notices. Generated source and JSON use explicit UTF-8 on every platform.

This is the implemented software contract for the offline renderer. The original candidate standard remains unchanged. It follows its stable IDs, source revision strings, entry vocabulary, timing labels, attribution and revision-pinned relationships. It does not decide engineering truth, part legality, student ownership or event acceptance.

The formal capture schema is `schemas/bundle.schema.json` (JSON Schema draft 2020-12). `notebook_poc/contracts.py` adds inclusion and frozen-edition checks using the Python standard library. The schema validates actual string/boolean/array/object types; semantic checks verify available source bytes, hashes, identity/reference resolution and revision history. A renderer must pass edition validation before creating artifacts and still perform its own PDF checks afterward.

## Capture and inclusion

The bundle explicitly contains `schema_version: "0.1.0"`, `test_only`, a supplied `team`, and arrays for `members`, `issues`, `entries`, `assets`, `credits`, `summaries`, `parts`, `events` and `editions`.

Every versioned source record has its corresponding stable object ID, `source_revision` string, original `submitted_at`, this revision's `revision_received_at`, and `original_payload: {path, sha256}`. Receipt timestamps are valid offset-bearing RFC3339 instants. The first captured revision receipt equals the original submission receipt; subsequent revisions retain that original receipt and cannot predate it. Versioned member records supply `display_name` and explicit `student` status. Writers are students identified by `authors`; `contributors` remain distinct.

Source payload files are immutable JSON objects encoding the record without the self-referential `original_payload`. Both source SHA256 and exported source-field equality are checked. `record_status` is derived processing metadata and is excluded from semantic equality. Review flags already present in a source payload must be retained exactly; additional reviewer flags may be supplied when the original payload had none. The POC retains all original fixture files separately and creates distinctly labelled fictional source envelopes for adaptation. Hash verification never proves that a human wrote the content.

An entry requires source `title`, `body`, `authors`, exactly one resolved `primary_issue`, `entry_type`, `work_time` and `late_status`. Referenced assets, credits, identities and exact relationship versions must resolve. Missing test method/configuration/results, unknown timing, unconfirmed late status, absent captions and unknown historical credit use create evidence gaps. They do not hold otherwise integrity-complete source records. Missing/pending/unreadable referenced bytes, failed hashes, broken identities/revisions, same-revision self links and correction/supersession cycles hold the affected source revision. Raw held records remain captured.

Assets keep immutable `asset_id`, `original_locator`, `mime_type`, `status` and `sha256`. Status uses `verified`, `pending`, `missing`, `unreadable`; incomplete uploads may have null hashes. The validator checks available bytes/hash, UTF-8 text decoding and basic image/PDF container signatures. Actual decoding, PDF structure and image readability remain renderer checks; a matching hash alone cannot prove a valid file or meaningful evidence. Captions come from the supplied source; a captionless verified asset produces `VE-caption`.

Issue state uses `open`, `paused`, `resolved`, `abandoned` with student purpose and writers. Credits retain identifiable `source`, verbatim `student_use_note`, and nullable student-confirmed `current_use`. Part records use `current_use`, `drawings`, `makers`, `design_provenance` and `construction_provenance`; provenance entries pin exact revisions. Missing drawings/provenance leave visible part-readiness gaps for human review.

## Frozen editions and reachable history

An edition selects an exact `(id, revision)` for each canonical source object. Its shape is:

```json
{
  "edition_id": "TEST-EDITION-B",
  "created_at": "2026-10-12T12:00:00+03:00",
  "profile": "embedded",
  "selected": {
    "entries": [{"id": "TEST-entry", "revision": "TEST-entry-r2"}],
    "issues": [], "members": [], "credits": [], "summaries": [], "parts": []
  },
  "assets": [], "events": [],
  "omissions": [{"id": "TEST-entry", "revision": "TEST-entry-r1", "reason": "Earlier canonical revision retained as reachable correction history."}]
}
```

This is a shape illustration, not a valid complete notebook: entries also need their supplied member and issue versions. Every source group is explicitly listed. `profile` is `embedded` or `separate`; these test two packaging variants without choosing an event's accepted submission format. The build manifest additionally freezes renderer inputs, source/config/template/font hashes, profile and output artifact hashes.

Canonical selection cannot contain two revisions of the same object ID. Selected source receipts cannot be later than edition creation time. Every writer, contributor, primary/related issue and historical use credit resolves through an exact edition version; the code never substitutes a current "latest" record. Asset and event membership is explicit. Held records outside the selected dependency graph must have a disclosed omission reason. A historical revision omitted from the canonical stream may remain reachable in a labelled history appendix or frozen source bundle; selecting or reaching a held revision still fails export.

Relationships use the pack's eight types: `follows`, `tests`, `informs`, `changes`, `retests`, `corrects`, `supersedes`, `supports`. `target_id` plus `target_revision` resolves a versioned target. Optional `target_kind` makes the type explicit; absent kinds must resolve uniquely. Asset targets use immutable IDs/hashes and carry no source revision. Direction and meaning follow the pack. A newer revision may correct an earlier revision of the same entry; the same exact source pair cannot target itself. Corrects/supersedes edges are acyclic at revision level. These are structural checks, not automated judgments that the claimed relationship is scientifically justified.

Summary highlights pin exact entry revisions. An event carries `summary_snapshots`, `credit_snapshots`, original `submitted_artifacts` and a revision-pinned dated `recap`. Historical summaries/credits are resolved from those pins even after current summaries or credit use change. The renderer copies the original submitted summary sets into an appendix ordered by competition date and preserves the original artifacts; it does not synthesize recap prose.

## Timing and navigation default

`work_time` retains `precision`, `reported_label`, nullable `start`, nullable `end` and nullable `timezone`. Precision uses the pack enum `instant`, `date_only`, `range`, `unknown`. A date-only value remains an ISO date; it never becomes midnight. Instants without an offset stay literal local clocks with an evidence flag. Ranges may have one missing bound. Unknown timing has null bounds. `late_status` is the source label `on_time`, `late`, `possible_late` or `unknown`; no hour/minute delay is inferred from a date-only claim.

Proposed navigation default (R04/R05/R15/R23): known start dates sort by their literal reported calendar date. Within that date, date-only entries precede ranges, known-offset instants and unknown-offset clocks. Known-offset instants use a UTC key within that literal date; unzoned clocks keep their literal key in a separate lane. Receipt instant, entry ID and source revision break remaining ties. Records with no known start, including end-only ranges, appear in an explicitly undated group ordered by receipt/ID. This produces a reproducible total navigation order without asserting causal order or inventing missing timing. It refines the candidate pack's date/receipt tie rule for mixed precision and is an implementation default requiring student/product review before adoption.

## API and check outcomes

```python
validate_bundle(bundle, base_dir, publication=False)
validate_edition(bundle, edition_id, base_dir, publication=False)
select_records(bundle, edition_id)
order_entries(entries)
```

Both validation functions return `{ok, blockers, evidence_gaps, eligible, held}`. Findings include `code`, `id`, `revision`, `message`; eligible/held lists contain stable `id`/`revision` pairs. Capture validation reports every held raw source. Edition validation limits blockers to selected/reachable dependencies and rejects undisclosed held omissions. `select_records` returns the six canonical versioned source groups, `assets`, `events`, and six `history_*` groups for reachable prior pinned versions. It raises for unresolved selection rather than silently dropping data. The renderer is responsible for showing each selected entry body once and reachable older versions as explicitly historical content.

Local check IDs are `VI-*` for structural/source integrity, `VE-*` for evidence gaps and `VP-test-only` for attempted fixture publication. They identify implemented POC checks rather than claiming completion of every original validation checklist item. `publication=True` rejects TEST-labelled content and fixture mode. Passing this switch does not authorize publication or replace current rule/event/student ownership review; this deliverable has no publication integration.

Run unit tests from the POC directory with `python3 -m unittest discover -s tests -p test_contracts.py -v`. JSON Schema self-validation and malformed-type controls additionally run when `jsonschema` is available. The standard-library semantic tests run without it. Tests cover incomplete-but-eligible evidence, captionless verified assets, pending omission, hashes/raw-field fidelity, path confinement, authors/issues/edition identities, missing pins, cycles and valid same-entry corrections, calendar/zone/date precision, immutable receipts, frozen edition timing, exact event snapshots and TEST publication rejection.

This small implementation is a POC, not the platform ingestion layer. A production capture service needs storage-level append-only records, transaction constraints, concurrency-safe edition freezing, media decoding/quarantine, explicit student adoption and event applicability decisions. Engineering semantic completeness and captions remain student/reviewer responsibilities.

Photo assets may include `preview: { path, sha256 }`, with the path exactly `assets/<asset_id>/preview.jpg`. HEIC, WebP, AVIF, TIFF, BMP and GIF require this verified JPEG derivative; legacy JPEG/PNG assets may omit it. The renderer retains and hashes both original and preview, and uses the preview for PDF figures when present. Preview tampering blocks compilation. Existing frozen editions are not converted or rewritten.
