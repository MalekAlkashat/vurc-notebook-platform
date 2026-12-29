# Pitboard and notebook server

Start one service with Node.js 24 on PATH or set `NOTEBOOK_NODE` to its executable. After team sign-in, `/` opens Pitboard. Choose a profile and use **Engineering log → Log work**. The administrator adds names and publishes in **Publishing & notebook archive** at `/notebook`. The [integration and cutover guide](PITBOARD.md) explains how to rehearse a combined migration and restore a complete backup.

This milestone connects student capture to the existing notebook renderer. It runs on your computer and keeps issue records, entry revisions, original uploads, previews and fixed editions in local storage. The compact workbench follows the owner's requested direction.

Explicit team installations store real records and use the saved team identity in PDFs. The default developer installation and fictional fixtures remain TEST ONLY. See [server storage and recovery](OPERATIONS.md) for initialization, backups, and restore.

The active [documentation guideline](../docs/product/DOCUMENTATION_GUIDELINE.md) sets the next workflow: a capture inbox, an issue bank, independently stored student-written sections, review and on-demand notebook assembly. The [assembly design](../docs/architecture/NOTEBOOK_ASSEMBLY.md) adds a stored chapter/topic outline and reusable LaTeX fragments, with cover, contents and page references resolved by a master compilation. Quick updates can go directly to an issue or wait in the inbox. The prototype keeps one current synthesis per issue and exports all current records. Stored sections, review readiness, an editable outline and fragment caching remain to be built.

## Run locally

From this directory:

```sh
./run_workflow.sh
```

Open the Local URL printed by the application. The default is `http://127.0.0.1:8765`. The current workspace already has the renderer dependencies and compiler cache.

In a fresh clone on Apple Silicon macOS, initialize the pinned runtime once:

```sh
./run_workflow.sh --setup
```

Setup downloads the renderer's locked Python dependencies and verified Tectonic compiler, then warms the TeX cache using the existing fictional fixture. Later runs use the local cache. Other systems need Tectonic 0.17.0 through `NOTEBOOK_TECTONIC`; `NOTEBOOK_PYTHON` can select a Python 3.11+ interpreter. No new web framework or JavaScript package installation is required.

An alternate port/data directory can be supplied:

```sh
./run_workflow.sh --port 8766 --data-dir /absolute/path/to/local-practice-records
```

Local records and uploads are excluded from Git. The default data directory is `workflow/.data/`. Keep that directory if you want to retain your practice work between runs.

## Admin publishing

Notebook access requires sign-in. Set `NOTEBOOK_ADMIN_USERNAME`, `NOTEBOOK_ADMIN_PASSWORD`, `NOTEBOOK_TEAM_USERNAME`, and `NOTEBOOK_TEAM_PASSWORD` in the server environment. The team account has student access; only the administrator can add names and create previews or editions. Individual writer names remain self-declared. When using a trusted HTTPS reverse proxy, set `NOTEBOOK_PUBLIC_ORIGIN` to its exact HTTPS origin; the server still binds to loopback. Protect this prototype with an authenticated access layer and keep credentials private.

Keep credentials private and outside Git. The shared team account can capture and correct records; administrators can also add names, create previews and editions, and inspect or request backups. Sessions last seven days across restarts. Signing out or changing credentials revokes access. Concurrent signed-in browsers have independent sessions.

## Archive workflow at `/notebook`

1. Select your name in **Writing as** before saving. If your name is missing, ask an admin to add it. This browser remembers the writer using a first-party cookie for 180 days and local storage when available. Switch names in **Writing as** when sharing a device.
2. Create an issue with the question or purpose being investigated.
3. Under **New entry**, type part of an issue title or description into **File under**. Your four most recently contributed-to matching issues appear first. A thin divider introduces all matching issues, sorted by latest entry submission. Your recent issues also appear in that full list. Writers and named contributors count toward personal suggestions. Tap a match, or use the arrow keys and Enter. Escape restores the previous destination. For a new issue, select the create option to use your search as its title. Write your session notes, confirm the work date, and select any teammates and files. Use **Add photos or files** in **Attachments**. On phones, **Take photo** opens the rear camera when the browser supports camera capture. Caption photos and choose **Save entry**. Use **Inbox** for loose updates and file them under an issue later. In **Index**, expand **Search entries**. **Write entry** opens the detailed test or decision form.
4. Read any evidence questions. A missing test detail or caption does not invent a value or silently rewrite the source.
5. Open **Admin**, sign in, and request a PDF preview and open the resulting draft. A preview does not add a fixed edition to the edition history.
6. Create a named edition. Its source revision selections are pinned when you request it.
7. Open the saved entry, begin a correction, give the reason and save a new revision.
8. Create another edition. Open both PDFs and the source history to compare them.

Each entry save keeps supplied writing as entered. Students edit source records in the interface; generated LaTeX is an artifact. Corrections retain the original submission receipt, add a new system receipt and link to the preceding revision.

New still-photo uploads support JPEG, PNG, HEIC/HEIF, WebP, AVIF, TIFF, BMP and GIF through pinned Pillow/pillow-heif dependencies, including on Windows. Every accepted photo keeps its exact original bytes and receives a JPEG preview for the timeline and PDF: EXIF orientation applied, maximum edge 2560 pixels, quality 90, transparency on white, and no copied EXIF/GPS metadata. Animated and multi-page files are rejected instead of silently selecting a frame. The archive accepts 10 MiB per file. The Pitboard form accepts up to six files of 25 MB each. Existing assets and fixed editions are unchanged; older JPEG/PNG assets can still render directly. No external HEIC converter is required. CAD uploads provide the original download and a filename in the PDF. The [agent index](API.md) provides entries and ordered attachments grouped by issue.

## Read related entries in the current demonstration

Selecting an issue opens its dated timeline. Choose **Read synthesis** to open the combined account. A synthesis connects the students' observations, decisions and reasons into one account, with short captions and inline original pictures. Source entries remain in the index. Import notes, technical identifiers, file fingerprints and history are expandable details.

Use **Write synthesis** or **Edit synthesis** to save a combined account based on all current entries in that issue, including entries from different students. Every version pins its source entry revisions and records writing assistance. AI-assisted writing is labelled **For student review** and keeps that attribution after later edits. The label describes this simulation; review does not make AI-written substance eligible as student notebook writing. Each synthesis save creates a new version, always with draft status. New or corrected source entries mark the synthesis as needing an update; they do not silently rewrite it.

This local app stores supplied synthesis writing and does not call an AI model. The historical ACM example was synthesized by Codex at the owner's request and entered through the editor as a private simulation. It is not student-authored competition documentation. Operational notebook sections and summaries must be written by students under the current [Student-Centered Policy](https://library.globalrobotics.org/hc/en-us/articles/51372675292820-Student-Centered-Policy). Future assistance should provide questions and feedback while software arranges and renders the students' writing.

### Writing direction for the next workflow

The owner clarified on 2026-10-13 that shared writing should use the team's first-person voice: **we**, **our**, and **us**. Students combine the source ideas into coherent accounts of meaningful design steps, with actual writers and contributors identified separately. A typical step can start around 150–250 words plus useful figures; this is an editorial preference, not a hard limit or judging standard.

Keep multiple dated sections under a continuing issue rather than endlessly rewriting one account. Later work adds another section; source corrections flag affected writing for revision. Selected sections appear once in a new edition, with failed attempts and uncertainty preserved. Earlier versions and fixed editions remain available. LaTeX is generated from those writing records.

The [documentation guideline](../docs/product/DOCUMENTATION_GUIDELINE.md) defines capture timing, writing, review and edition selection. The current synthesis editor does not yet implement that section model.

When a synthesis exists, PDF builds also produce a readable `synthesis.pdf`, available through **Read PDF**. It contains the combined account, supporting-entry references and selected pictures, with a draft label and no internal record IDs. The original-entry PDF and source/manifest files remain under **Files and sources**. Each edition pins both the synthesis and the original entries at request time. Old editions retain their bytes. Unsynthesized issues and outdated syntheses are explicitly identified in the reading PDF.

## Implementation boundaries

The shared team and administrator accounts are authenticated; individual writer selection remains self-declared. The process binds to loopback behind an explicitly configured HTTPS tunnel. Its small HTTP server remains a prototype implementation; automatic startup and broader operational hardening are separate work. Persistent records use SQLite, with source and asset records appended rather than updated. Verified backups support recovery without replacing an active notebook.

Rendering runs in one local background worker. Completed artifacts survive restarts. An interrupted job is reported as failed with a retry message; this milestone does not provide a durable distributed queue. PNG/JPEG and UTF-8 code/text uploads are supported, with a 10 MiB limit. Uploaded text is displayed and rendered as source, never executed.

The interface does not yet collect issue state changes, external-source credit records, fabricated-part records or student-authored season/code summaries. Issue syntheses can combine entries from multiple students and name the source contributors. Separate per-student accounts, multi-team hosting, and automatic machine startup remain future work.

See [API.md](API.md) for the request contract, [DESIGN.md](DESIGN.md) for the owner's interface brief, and the [test report](../docs/reports/WORKFLOW_PROTOTYPE_TEST_REPORT.md) for executed evidence.

## Verify the workflow

From this directory, with the renderer dependencies installed:

```sh
PYTHONPATH=../notebook-renderer-poc/.deps:../notebook-renderer-poc:. python3 -m unittest discover -s tests -v
PYTHONPATH=../notebook-renderer-poc/.deps:../notebook-renderer-poc:. python3 scripts/test_acceptance.py --output .test-output/acceptance
PYTHONPATH=../notebook-renderer-poc/.deps:../notebook-renderer-poc:. python3 scripts/test_synthesis_acceptance.py --output .test-output/synthesis-acceptance
```

The acceptance runners start their own loopback servers and use the real compiler. Use a new output directory for each run. Set `NOTEBOOK_TECTONIC` if the compiler is not at the renderer's standard local path. The current storage suite passed 20 tests; the existing HTTP/compiler suite passed 13 checks and the synthesis suite passed four. The unchanged renderer's original suite passed 44 tests. See the [synthesis report](../docs/reports/SYNTHESIS_WORKFLOW_TEST_REPORT.md) for the executed reading-view checks.

Saved examples are in [evidence/final-artifact-index.json](evidence/final-artifact-index.json). Each example contains its PDF, LaTeX, selected source bundle, raw capture requests, original assets, renderer snapshot and manifest. Earlier evidence is retained separately without changing its bytes. The reports may contain the original execution paths; the artifact indexes supply portable paths relative to `evidence/`.
