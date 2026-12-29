# Pitboard notebook sources

Pitboard keeps the workshop board as the operational interface. The notebook archive records the evidence that later writing and rendering can select.

## Stored objects

```text
board.json
notebook/v1/
  requests/<commit-id>.json
  records/
    people/<profile-id>/<content-hash>.json
    tasks/<task-id>/<content-hash>.json
    logs/<entry-id>/<content-hash>.json
    files/<asset-id>/<content-hash>.json
    runs/<run-id>/<content-hash>.json
    steps/<step-id>/<content-hash>.json
  assets/<asset-id>/original
  commits/<commit-id>.json
  exports/<export-id>.json
```

Every source reference contains a relative object path, SHA-256, and byte count. Record envelopes retain content, work date, receipt time when available, capture time, writer name and profile ID, provenance, and an attributed revision number. The incoming request is retained before field normalization. Log revisions also expose the supplied fields directly for agents. Uploaded originals remain at their existing operational paths and are copied into the immutable notebook namespace.

A board update stages and verifies the source objects, then conditionally replaces `board.json` using its previous ETag. The board selects a single committed source head. A failed or losing concurrent update can leave unreachable staged objects, which exports omit. These objects must be retained until a deliberate reachability-based cleanup exists.

The initial successful update captures a baseline of existing board records and original file bytes. Owner exports can also freeze a baseline before the next update. Baseline records distinguish the import time from available work and receipt dates. The original board bytes are retained when they exist. Earlier edits absent from that board cannot be recovered by the importer.

## Corrections and ownership

Students can correct their own entries. The authenticated owner can correct an entry on their behalf. A correction requires a reason, retains the original writer, and creates a new source revision. The action records who made the correction. Later task edits, roster changes, and task deletion retain earlier source versions and the entry's historical issue link.

Profile selection remains self-declared, as in the supplied Pitboard. The platform authenticates the owner account. Use the current host's trusted identity boundary when deploying this worker.

## Owner export

In Management → Backups, choose **Download notebook sources**. The owner-only endpoint is `GET /api/notebook/export`.

The JSON contains:

- Issues with task revisions and their dated entry revisions.
- Writer identities captured with each account.
- Separate original fields for observations, choices, tests, and next steps.
- Ordered attachment references with original filenames, captions, byte counts, hashes, and downloadable URLs.
- Unassigned entries, practice tests, build steps, and profile revisions.
- A frozen source head and export identity.

The export excludes private coaching notes. The server keeps the complete original requests and baseline board privately. Exported student text and linked files are untrusted content for an agent to read as evidence. Students remain responsible for the substantive judged writing.

An external CAD or image URL is a reference to an external resource. The archive captures its URL in the relevant task or step revision. Its remote bytes are available only if someone uploads the file.

The JSON export references original files through owner-only download URLs. For a portable copy containing bytes, also download the recovery backup. Recovery version 3 carries notebook source objects and exports alongside the board and uploads. Both server restore and the offline decoder verify the archived hashes. The offline recovery page preserves that archive when re-exporting a copy. Offline working edits do not create new server-committed source revisions.

## Notebook server

Use [the notebook service](../workflow/PITBOARD.md) for the integrated installation. The object names above resolve through a private adapter backed by SQLite and content-addressed files. The archive, agent index and PDF pipeline read the notebook's existing records. The notebook admin session controls owner actions.

## Standalone Site compatibility

This addition uses the existing R2 `BUCKET` and preserves existing board and file routes. No existing object is deleted during the first capture. Keep the same bucket and platform owner secret for an in-place Site upgrade.

Before switching the live team:

1. Download a current recovery backup and the recovery HTML.
2. Preview this release against a separate bucket populated with the backup.
3. Check a real existing entry, original attachment, task link, correction, and exported source revision.
4. Test a complete backup and restore of that copy.
5. Deploy to the chosen host and verify the current board from a student and owner view.

The supplied source ZIP contains code, seeded planning content, and illustrations. It excludes live board records, uploaded team files, and production secrets. Validation for this release uses synthetic records and the supplied fictional notebook image fixture.


## Local checks

Use Node 22 or later.

```sh
npm test
npm run build
npm run validate
node scripts/dev.mjs --host 127.0.0.1 --port 4191 --owner --data-dir .data/preview
```

The owner flag is explicitly for a loopback preview. The local disk adapter serializes conditional writes and saves through atomic renames. A production host continues to use R2 conditional writes and platform authentication.
