# Pitboard storage review and implemented improvements

## Outcome

The supplied Pitboard v12 is now a separate successor application under [pitboard](../../pitboard/README.md). Its board, task, workshop, practice, build-manual, and management flows remain available. An immutable notebook archive now records the evidence behind those operational views.

The existing Python notebook service and renderer remain available in their original directories. Choosing the production host determines the final integration. The current Pitboard build uses its existing worker/R2 hosting contract. Serving it through the Python notebook installation requires an authentication and storage integration.

## Existing notebook architecture

The Python [Store](../../workflow/notebook_workflow/store.py) saves source envelopes into append-only SQLite records, writes original source/request JSON and retains original asset bytes. Attribution and reported work timing are stored separately from receipt timing. Corrections append revisions and reject stale expected revisions. Edition jobs pin exact record versions, verify original hashes and copy inputs before rendering.

The [agent index](../../workflow/API.md) groups current records under issues and exposes their ordered attachments. The renderer works from frozen inputs. This is a useful foundation for later student-authored sections because the evidence remains retrievable after editing and publication.

The notebook's useful contract is a source record with stable identity, revision, original writing, named writer, work timing, receipt, and ordered original assets. Its LaTeX build is downstream of that contract.

## Pitboard v12 as supplied

The inspected ZIP contains the worker, source templates, browser components, build scripts and three existing regression runners. Its README identifies R2 as the live storage binding. The separate START-HERE file says the code archive excludes current board records, uploads and hosting secrets. The portable JSON is a separate input to the offline staging tool.

| Area | v12 behavior | Consequence for later book development |
| --- | --- | --- |
| Board updates | A single `board.json` is replaced with an ETag condition. Requests carry the expected board revision. | Concurrent saves are guarded, but a current board alone is insufficient to retrieve every original record revision. |
| Engineering logs | Stable log ID, actor index, work date, receipt-like `at`, minutes, task link, note, choices, test and next-step fields. | The basic evidence is already structured and should be preserved. |
| Writing normalization | The action handler trims text before saving it to the board. | Raw submitted wording needs its own retained source. |
| Uploaded assets | Immutable generated file IDs, separate original bytes, filename/size/image metadata, six files per submission and 25 MB per file. | Useful identity and byte preservation, with missing content hashes, captions and durable notebook selections. |
| Task deletion | Removes the task and clears task IDs from logs/files while retaining the former title. | Historical task identity and its engineering context need a separate retained record. |
| Profiles | Fixed roster indices and self-selected profile attribution. Owner privileges come from platform identity. | Freeze the name/role with the evidence. Preserve the distinction between attribution and authenticated identity. |
| Other evidence | Practice runs and build-manual steps are stored separately. Steps can be edited and publication status changes. | Their revisions should be available alongside engineering logs. |
| Backups | Conditional recovery catalog, immutable snapshots, original uploaded bytes, safety copy before restore and offline recovery. | Extend the existing recovery flow to include notebook objects and exports. |

These findings come from the supplied v12 ZIP's `source/server.js`, `source/common.js`, `source/workflow.js`, `source/recovery.js`, `source/client.js` and `source/backup.js`. The working copies now include the changes below.

## Implemented storage contract

[Notebook storage](../../pitboard/NOTEBOOK_STORAGE.md) documents the object layout and API. The implementation is in [notebook.js](../../pitboard/source/notebook.js).

- Each existing task, log, file, practice run, build step and profile gets an independent source envelope with revision history.
- The first capture imports the board's available evidence as a baseline and retains the original board bytes. It marks the import provenance instead of claiming earlier revisions were available.
- Requests and exact uploaded bytes are retained in an immutable namespace. Every reference has SHA-256 and a byte count.
- Incoming log fields are available to agents before normalization. The existing operational board can continue using its normal display fields.
- The board selects the committed archive head through its existing conditional write. Failed and concurrent losing actions leave no selected entry.
- Log/file retries reuse stable form and upload identities. Identical uploaded bytes and previously committed submissions can be retried without another log.
- Corrections require a reason and retain the earlier content, original writer, attachment links and receipt. Task deletion preserves historical issue identity.
- An owner-only export pins a source head, task/entry revisions, writer snapshots, practice records, build steps and original attachment references. Private coaching notes remain outside that export.
- Recovery version 3 includes the notebook source graph, immutable exports and original files. Restore records a further revision rather than rewinding the archive.
- Offline recovery verifies the source objects and preserves them when saving another portable copy. Offline edits remain working-session data until an explicit future import workflow is implemented.

## Student interface

The entry form now shows selected-photo previews and lets a student caption each attachment. Captions remain attached to original files and appear under the saved evidence. A student can correct their own log, and the owner can correct a log on their behalf. Existing task-specific questions, camera controls and work dates are retained.

The owner can choose **Download notebook sources** in Management → Backups. The browser downloads a readable, structured source manifest. An agent can follow its selected entry revisions and ordered file references while using the students' original fields.

## Verification completed

- Existing access tests passed, including owner isolation, guest entry capture and original file access.
- Existing workshop tests passed, including all views, task assignment, volunteers, CAD links, build steps, practices and task deletion.
- Existing recovery tests passed, including safety restore and portable recovery.
- New source-storage tests passed for raw wording, asset bytes/hashes, captions, correction history, frozen selections, failed writes, concurrent requests, retry deduplication, deleted task links, restored history and tamper detection.
- A version 3 portable archive was decoded with the notebook source objects present. Removing an archived object caused validation to fail.
- A phone-sized Chrome walkthrough saved a captioned image, retried after a deliberately lost successful response, corrected the entry and verified its revision history in the owner export. Reload persistence and desktop rendering passed.

## Existing notebook server

The [hosting guide](../../workflow/PITBOARD.md) covers the implemented adapter, data layout and cutover sequence. The integrated server keeps a single public endpoint. The notebook SQLite transaction selects the Pitboard revision and the corresponding issue, entry and asset records together.

A temporary rehearsal combined a v12 export with a fictional notebook snapshot, compared imported log contents, writer mappings, dates and ordered attachments, and restored a full combined backup. This tests the migration path. The running team's data and launcher still need the final cutover. Browser checks used a phone-sized Chrome viewport. Physical camera permissions and the production tunnel need separate verification.
