# Notebook renderer proof of concept

This is a running local prototype of the first development milestone: preserved fictional records become a navigable LaTeX notebook and PDF. It tests the research standard's source, revision, timing, credit and edition rules.

The [local student workbench](../workflow/README.md) now uses this renderer. Its capture, correction, preview and edition flow is implemented. New contributors should follow the [collaboration plan](../docs/planning/NEXT_MILESTONE.md); the original application milestone below is retained as the renderer checkpoint, not a new task list.

All included engineering records are fictional and clearly labelled TEST ONLY. The original research pack is unchanged. This prototype includes an executable export contract, staged validation, a small Markdown-to-LaTeX renderer, source/page maps, frozen editions, one-page summary checks and repeatable tests.

## Compare the two editions

The final tested demonstration is in `artifacts/test-only/release-demo/`.

- `edition-a/notebook.pdf`: 14 pages, 11 selected entries; the earlier state of the fictional investigation.
- `edition-b/notebook.pdf`: 21 pages, 15 selected entries; added evidence, a correction, issue reopening, a long test table and historical summary versions.
- `edition-b-separate/notebook.pdf`: 20 pages; separate-summary draft profile with the submitted summary records preserved in the appendix.
- Each edition folder has separate season, code and credit summary PDFs, generated LaTeX, a manifest, preserved source files and a source/page map.
- `acceptance.json` records the executable checks. `visual-review.json` records the separate human/agent page inspection when complete.

Edition A remains unchanged after B is built. B retains the earlier observation behind its corrected version. These are two selected snapshots of the same source history; later knowledge does not silently rewrite the earlier edition.

## Run the demonstration

From this directory:

```sh
./run_demo.sh --offline
```

The current workspace contains a locally cached compiler and Python dependencies, so the command runs without downloading them. It creates a new demonstration directory rather than replacing an old edition.

The portable ZIP excludes the machine runtime and Python dependency cache. After unpacking that ZIP on Apple Silicon macOS, run:

```sh
./run_demo.sh
```

The first portable run downloads pinned dependencies and Tectonic 0.17.0 into this directory, verifies the compiler archive checksum, and warms the local TeX cache. Subsequent runs can use `--offline`. There is no global LaTeX installation. Other systems need a locally installed Tectonic 0.17.0 supplied through `NOTEBOOK_TECTONIC`; automatic bootstrap is currently Mac arm64 only.

The Python lockfile records all installed package versions. Python 3.11 or newer is required. The script uses the bundled Codex Python when available and otherwise the system Python. The [official compiler release](https://github.com/tectonic-typesetting/tectonic/releases/tag/tectonic%400.17.0) and [compiler documentation](https://tectonic-typesetting.github.io/book/latest/v2cli/compile.html) identify the pinned dependency and command behavior. Font files are included unchanged with their license.

## Inspect or build one edition

With the local runtime/dependencies initialized, the package exposes three commands:

```sh
PYTHONPATH=.deps python3 -m notebook_poc validate fixtures/baseline.json --edition TEST-EDITION-B
PYTHONPATH=.deps python3 -m notebook_poc build fixtures/baseline.json --edition TEST-EDITION-B --output artifacts/test-only/my-new-edition
PYTHONPATH=.deps python3 -m notebook_poc verify artifacts/test-only/my-new-edition
```

Use the same Python interpreter that installed `.deps`. `--warm-cache` on the build command permits downloading an uncached TeX support file. The default build is cached-only. Existing output directories are rejected. Any selected corrupt source or unresolved required dependency fails export; an explicitly disclosed held revision does not prevent unrelated eligible entries from being rendered.

An edition's `source-bundle.json` and preserved relative `sources/` and `assets/` paths support rebuilding that edition independently of the original fixture directory. Render source, font hashes, artifact hashes and raw source hashes are frozen in its manifest. Verification detects altered files against that manifest; production access roles and storage protection are future application work.

## Executed test scope

The tested run passed 44 unit tests, including formal JSON Schema checks, plus eight end-to-end cases:

1. Build B without changing A.
2. Reject replacing the frozen A directory.
3. Rebuild A from its saved source bundle with identical LaTeX, source/page map, PDF text and PDF bytes.
4. Show the correction and reachable earlier source in B.
5. Detect changed media bytes.
6. Detect changed font bytes.
7. Render both embedded and separate-summary profiles with resolving links.
8. Reject an overlong summary without shortening its source text.

Additional unit cases distinguish missing test detail/missing captions from broken referenced bytes, check revision-level cycles and historical summary pins, retain date-only/unknown time, validate asset aliases and paths, reject TEST fixtures in publication mode, and escape source text that resembles LaTeX commands.

Machine PDF checks cover named destinations, page ranges, mapped source-text presence, summary lengths, glyph/overflow diagnostics and frozen-file hashes. Source-text checks normalize markup and layout whitespace; they do not prove student authorship or independently judge engineering conclusions. Page inspection is recorded separately from executable checks.

## Implementation choices

See `CONTRACT.md` and `schemas/bundle.schema.json` for the executable export contract. `fixtures/README.md` identifies fictional sources and the original photo fixture's intentional caption mismatch.

The Markdown subset supports paragraphs, headings, bold text, inline code, fenced code, bullet lists, simple tables of up to six columns, and visible link labels/addresses. Figures come from explicit asset records. Arbitrary LaTeX and HTML in source text are displayed as text rather than executed. A4 pages use pinned DejaVu fonts, 22 mm margins and 11 pt body text; short entries can share a page. Tables repeat headers across pages, and figures remain with their captions.

Publication mode currently rejects the test bundle. No real team dataset, student adoption evidence, event acceptance decision, database, account system or student capture interface is included. This is a completed renderer experiment for the tested cases, not a production notebook platform.

## Original application milestone

The original renderer checkpoint proposed one complete student workflow using this export contract:

1. A student identifies themselves and creates one issue.
2. They save an entry and attach an original image or code snapshot.
3. The application retains the source and distinguishes integrity blockers from evidence questions.
4. Preview PDF generates a current draft.
5. Create edition freezes the selected records and artifacts.
6. A later correction creates a new source revision and a new edition while the earlier edition remains unchanged.

Use real student-authored pilot records after students evaluate/adapt the candidate structure. Test capture burden, original wording, correction visibility and export readability before adding sessions, broader reporting, deployment or automated submission. Integrate with an existing app/repository if one is supplied; no technology stack for the full application is assumed here.
