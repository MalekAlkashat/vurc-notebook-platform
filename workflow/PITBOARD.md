# Pitboard on the notebook server

Students open the existing notebook URL, use an approved browser or legacy team session and choose their profile. **Engineering log → Log work** saves their writing, work date, task, minutes and captioned files. An administrator uses **Publishing & notebook archive** for the roster, full backups, previews and fixed editions. The archive remains at `/notebook` on that same server.

## What runs

Keep one notebook service and the existing HTTPS tunnel. The Python process starts a private Node.js child over standard input and output. It has no HTTP listener. Use Node.js 24 on the service account's PATH or set `NOTEBOOK_NODE` to the absolute executable path. Retain the Python dependencies, Tectonic, existing credentials, team identity, backup destination and public origin described in [operations](OPERATIONS.md). Include `pitboard/package.json`, `pitboard/worker/index.js` and `pitboard/scripts/server-bridge.mjs` alongside the workflow and renderer. No npm install, R2 account, platform owner header or separate Pitboard server is required.

The Site worker still has a separate development preview. Do not direct the team to that preview. The notebook host derives owner access from its own admin session. Students self-select their names on approved browsers or a shared account. This does not verify individual identity.

## Password-free student access

Set NOTEBOOK_DEVICE_ACCESS=1 in the private launcher and restart. Open /admin with existing administrator credentials. Choose **Student devices** in the Pitboard sidebar and create one link per browser. Share each link privately through a trusted channel. The first browser to open it within 15 minutes receives team access for 180 days. Students then use the root URL directly. Choose a name at the first contribution and use the profile button to switch. The name is saved separately in local storage.

On shared or lost devices use **Forget device** or have an administrator revoke all devices and outstanding invitations. A cleared browser, expired approval or snapshot restore needs a fresh link. Admin sign-out leaves a separately approved student browser usable. An unapproved visitor sees setup instructions and no team content. Keep the host on HTTPS. Leave the flag unset for existing shared-login installations.

## Private shortcuts and availability

Set `NOTEBOOK_PITBOARD_SETTINGS` to an absolute path to a private JSON file outside the checkout, then restart the service. The optional `links` object takes HTTPS strings named `base`, `folder` and `discord` shared with signed-in users. The optional `management` object takes `availability`, `guide` and `handoff` arrays of label and text pairs for the admin dashboard. Keep a separate private copy of this configuration alongside the launcher settings. Without it the board uses generic guidance and omits the private shortcuts. The roster comes from the notebook records or the staged backup.

## How a save reaches the book

| Pitboard action | Notebook result |
| --- | --- |
| Add a task | Issue with a stable ID and a link to the board task. Imported tasks use the owner or a contributor as the issue contact. Unassigned imported tasks without contributors stay in the board until attribution is possible. |
| Save a log | Verbatim submitted fields, original writer and timestamp, work date, minutes, category, next step and ordered asset IDs. A general log goes under **General workshop entries**. Completion actions are distinguishable by category. |
| Upload evidence | The original is retained under `assets/<asset_id>/original.*` with a hash, attributed metadata and a separate JPEG preview for supported photos. File-only uploads carry task context and remain separate from authored logs. CAD links stay external. |
| Correct an entry | A new revision in `sources/entries/<entry_id>/` preserves the earlier receipt, reason and writer. The board action identifies the correcting profile. Deleting a task keeps the entry and its historical filing. |
| Edit through the archive | The next board request imports the current record and advances the board revision. Stale board saves return 409. Unfiled inbox captures stay in the notebook inbox until filed. |
| Export | `/api/agent-index` groups current writing and files by issue and lists standalone files separately. Admin **Download notebook sources** also covers board history, practice runs and manual steps. Private coaching notes are excluded from the writing exports. |

The [adapter](notebook_workflow/pitboard.py) stores board object references and ID links in the notebook SQLite database. A board save and its notebook changes commit together. Verified object bytes live in `sources/pitboard/objects/`. The complete backup includes those bytes, SQLite, the existing issue and entry YAML exports, original files and fixed editions. An interrupted save can leave unreferenced immutable files. These are outside the selected records. An upload is a separate request and can finish before an entry does.

Board-only recovery points and downloadable JSON are useful for offline inspection. A full restore uses the [notebook snapshot procedure](OPERATIONS.md). Board-only rollback is disabled on this host to keep the notebook and board consistent. Treat all backups as private, including the retained original import, portraits and admin notes. Never send the full backup to a model.

## Stage a migration without touching the live installation

1. Obtain a complete, verified **pre-integration notebook snapshot** and a current **Pitboard v12 portable JSON** with embedded uploads (format version 2). The source ZIP contains code. A newer integrated installation uses the full notebook snapshot for recovery.
2. Run from the repository root with the notebook dependencies installed. The first command below checks the Pitboard export in temporary storage. It prints counts and removes the copy on exit.

```powershell
$env:PYTHONPATH = 'workflow;notebook-renderer-poc;notebook-renderer-poc\.deps'
$env:NOTEBOOK_NODE = 'C:\Program Files\nodejs\node.exe'
$python = '.\.venv\Scripts\python.exe'
& $python -m notebook_workflow.stage_pitboard C:\Private\Pitboard.json
```

3. Match each existing notebook display name to its exact Pitboard name. Exact matches need no mapping. For differing names, place a private JSON object such as `{"Fictional Writer One":"Writer One"}` in the map file. The importer rejects missing and overlapping matches and preserves the existing writer IDs. For a confirmed unused member with no Pitboard counterpart, explicitly assign JSON null to that name in the private map. The importer keeps that member and ID in the archive without consuming a board slot. Referenced members cannot be archived this way. Archive-only members cannot author new work. The source has ten fixed positions, including six participants, three volunteers and one support profile. Review the roster, roles and student status before using the records in an edition. The notebook treats imported profiles as student writers, and it cannot verify that status. Earlier versions absent from the export cannot be reconstructed.
4. Rehearse with both sources by running this command without the last line and its preceding continuation character. Include the last line to keep a staged copy. The target must be new, private and outside the snapshot. Never target the active data directory. Existing integrated boards cannot be overlaid.

```powershell
& $python -m notebook_workflow.stage_pitboard C:\Private\Pitboard.json `
  --notebook-snapshot C:\Private\VerifiedSnapshot `
  --profile-map C:\Private\writers.json `
  --destination C:\NotebookData-Staged
```

5. Check the combined counts. Test the staged copy privately with the same server command and its own data and backup directories. Check the roster, representative entries in both directions, originals, captions, admin export, and a full backup and restore. Keep any validation edits on disposable copies. An archive and a Pitboard may contain independently recorded accounts of the same work. The importer preserves both and does not guess duplicates.
6. For cutover, pause writes to both old surfaces, collect final backups, repeat staging with those backups and stop the old service. Point the existing launcher at the new code and staged directory. Start only the integrated service on the existing port. Verify both login roles, the board, archive, original downloads and a full backup before inviting writes. Restored installations require a fresh sign-in. Keep the previous code and data intact for rollback. If new writes have arrived, capture and reconcile them before rolling back.

For a notebook-only installation, start on a copy of the existing data. Its current writers, issues, filed entries and linked assets populate Pitboard. Empty slots cannot submit work. An admin can add names through the archive. To combine both sources later, start from the pre-integration snapshot and the portable export, before allowing new board writes.
