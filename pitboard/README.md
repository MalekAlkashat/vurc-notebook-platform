# Pitboard with notebook source storage

This working copy starts from the supplied Pitboard source v12. It adds immutable entry and attachment records, corrections, captioned evidence, frozen owner exports, and source-aware backup/restore. See [notebook storage](NOTEBOOK_STORAGE.md) for the schema, compatibility, and hosting boundary.

Run `npm test` for the original regression suites and the notebook storage cases. The local preview supports `--owner` and an optional `--data-dir` for restart persistence.

Use the [integrated notebook service](../workflow/PITBOARD.md) for shared hosting. It uses the existing notebook accounts and private storage. The standalone Site and development instructions below describe the original deployment option.

## Original v12 setup

Use Node 22 or later. No npm install is required.
- Source templates, browser components and worker logic live in source/. The checked-in worker is generated.
- Run node scripts/assemble.mjs after any source changes. Run node scripts/test-access.mjs and node scripts/test-workshop.mjs for the guest, owner, persistence and rendering checks. Both use synthetic in-memory data.
- Run node scripts/dev.mjs --host 127.0.0.1 --port 4191 to preview locally with a temporary in-memory bucket. No production data is used.
- Run bash scripts/build.sh and node scripts/validate-artifact.mjs before publication.

The hosted site uses the same R2 bucket and revision checks as the previous board. Workshop version 3 preserves existing logs, files, edited jobs, tasks and history. It retires unclaimed, untouched generated repeats. Keep the stable roster indices, with participants at 0-5, volunteers at 6-8 and programming support at 9.

PITBOARD_OWNER_EMAIL is a secret environment binding, matched server-side to the platform-authenticated identity. PITBOARD_FUSION_PROJECT is an optional owner-only folder shortcut. Do not put these values in the client. Profile selection is for attribution only. Anyone with the URL can pick a name. All shared uploads, draft steps and links are visible in board data. Only the signed-in owner can publish manual pages and manage private coaching notes and participant assignments.

## Recovery

Management → Backups is restricted to the authenticated owner. Use Back up now before changing the site. For a portable copy, keep a JSON download with Pitboard-Recovery.html in a private folder. Open the HTML in a desktop browser, select a trusted JSON backup and check the roster, log, attachments and cat uploads. Offline edits last for that session only. Download another backup before closing. External images and CAD links are references. Offline mode blocks remote image loads. Never put an export into the public source tree.

The live board can be rolled back only to an owner-selected server snapshot. A confirmed restore first snapshots the current board, validates files and conditionally writes a higher revision. No uploaded JSON is executed or imported onto the shared board. Earlier exports without uploaded cat bytes open with a warning.

The built-in daily job has no user-supplied input. A GET of /backup-check asks the server to ensure today's single automatic point exists and read back its stamp. Only a generic dated success or failure is returned. Retry this same check once on failure. The first board change each Kuwait day also attempts the daily backup. Daily metadata rotates after 14 days, Friday metadata after 56 days. Manual and pre-restore copies are retained. Immutable asset bytes are deduplicated by path and kept separately in the same bucket, so independent off-site downloads are important. A JSON export includes private notes and should never go in the team folder.

Run node scripts/test-recovery.mjs to test recovery with artificial data. Generate a standalone recovery page with node scripts/assemble.mjs --offline /absolute/path/Pitboard-Recovery.html. For future releases, archive the published Git revision alongside that page outside the checkout. Production environment secrets are excluded.
