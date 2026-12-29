# VURC notebook platform

Pitboard is the main interface on the notebook server. The same installation handles entry storage, backups and LaTeX/PDF publishing. See the [integration and cutover guide](workflow/PITBOARD.md). Original student records and attachments are retained; corrections create new revisions, and fixed notebook editions keep their selected sources and files.

**Contributing with us? Start with [contribution.md](contribution.md).** It covers setup, task ownership, branches, review, tests and private data. Clone this Git repository rather than copying a developer's local project folder.

## Current status

| Working now | Planned next |
| --- | --- |
| Capture inbox, issue timelines, original entries/uploads, correction history, previews and fixed editions. | Independently stored writing sections and student review. |
| Issue-wide synthesis demonstration with saved writing; no model service is called. | Versioned chapter/topic outline, cached LaTeX fragments and one master notebook assembly. |
| Team/admin sign-in, real-team mode, verified backups with YAML exports, restore, Windows startup/recovery, and an admin alert dashboard. | Broader server operational hardening. |

The server supports real-team installations and separate fictional test installations. Real records retain original bytes, revision history, and fixed editions. Individual writer names are self-declared within the authenticated team account. Private AI-written demonstrations remain test material; software checks do not establish event eligibility. See [server storage and recovery](workflow/OPERATIONS.md).

## Get started

Use Python 3.11 or newer and Node.js 24 for the contributor checks:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r notebook-renderer-poc/requirements.lock.txt
export NOTEBOOK_PYTHON="$PWD/.venv/bin/python"
sh scripts/check.sh
```

For the workbench and compiler setup, follow [workflow/README.md](workflow/README.md). Automatic Tectonic bootstrap supports Apple Silicon macOS; other systems need Tectonic 0.17.0 through `NOTEBOOK_TECTONIC`. Quick checks do not need the compiler.

## Repository map

```text
contribution.md        How two contributors work together
AGENTS.md              Project rules for coding agents
.github/               CI, pull request and work-item templates
docs/
  product/             Active documentation workflow
  architecture/        Proposed modular notebook assembly
  planning/            Next tasks and their dependencies
  reports/             Historical executed test reports
  research/            Audit and verification records
  history/             Initial checkpoint and earlier implementation prompt
pitboard/              Successor interface with immutable notebook source storage
workflow/              Local service, browser interface and workflow tests
notebook-renderer-poc/  Renderer, schema, fictional fixtures and tests
audited-source/        Preserved research source pack
scripts/               Contributor checks
```

See the [documentation index](docs/README.md) for implemented contracts, target designs and historical records. Code directories and frozen evidence keep their existing paths.

The [Pitboard successor](pitboard/README.md) preserves the supplied v12 workflow and adds source records and owner exports. See the [storage comparison](docs/architecture/PITBOARD_STORAGE_REVIEW.md) for the migration boundary.

## Next shared milestone

Build three stored writing sections under two topics, reuse unchanged LaTeX fragments, add a new topic and assemble one navigable notebook. Preserve edition A after later changes produce edition B. The [collaboration plan](docs/planning/NEXT_MILESTONE.md) splits this into two parallel work areas after the shared contract is agreed.

## Useful references

- [Documentation guideline](docs/product/DOCUMENTATION_GUIDELINE.md)
- [Modular assembly design](docs/architecture/NOTEBOOK_ASSEMBLY.md)
- [Implemented HTTP API](workflow/API.md)
- [Implemented renderer contract](notebook-renderer-poc/CONTRACT.md)
- [Fictional workflow evidence](workflow/evidence/final-artifact-index.json)
- [Renderer examples and checks](notebook-renderer-poc/README.md)
- [Original research pack](audited-source/notebook-standard/README.md)

Local records, personal team PDFs, imported Discord material and machine caches stay outside Git. Historical reports retain their original dates and environment details; navigation links have been made relative to this repository.

The workbench uses the **Eng. Book** label with a compact phone menu, writer selection beside the entry, administrator notification dots, seven-day restart-safe sign-ins, and recoverable device drafts including selected attachments. Device drafts remain local browser data until explicitly saved; see [API behavior](workflow/API.md) and [server operations](workflow/OPERATIONS.md).
