# Contributing to the notebook platform

Use one shared `main` branch, short task branches and review by the other contributor. Keep the current prototype runnable while adding the section and outline workflow. Two people do not need a shared `develop` branch or separate frontend/backend release branches.

## Set up your own copy

Get access to the private repository using your own GitHub account. Clone the Git repository, not a zip of someone else's development folder: their local folder can contain private notebook records and machine caches.

```sh
git clone https://github.com/MalekAlkashat/vurc-notebook-platform.git
cd vurc-notebook-platform
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r notebook-renderer-poc/requirements.lock.txt
export NOTEBOOK_PYTHON="$PWD/.venv/bin/python"
sh scripts/check.sh
```

Use Python 3.11+ and Node.js 24; CI uses Python 3.12 and Node.js 24. `NOTEBOOK_PYTHON` and `NOTEBOOK_NODE` can select explicit executables. The virtual environment and local dependencies are ignored by Git.

To run the full workbench on Apple Silicon macOS, initialize its pinned compiler/cache once:

```sh
./workflow/run_workflow.sh --setup
```

Setup also starts the workbench; stop it with Ctrl-C when finished. On later runs:

```sh
./workflow/run_workflow.sh --data-dir "$PWD/workflow/.data/my-practice-copy"
```

Use fictional practice records in your own data directory. Other platforms need Tectonic 0.17.0 through `NOTEBOOK_TECTONIC`; automatic compiler installation is Apple Silicon macOS only. See [workflow setup](workflow/README.md) and [renderer setup](notebook-renderer-poc/README.md). The developer default remains TEST ONLY. Real single-team installations require an explicit persistent identity and separate data/backup configuration; see [server operations](workflow/OPERATIONS.md). Never run contributor tests against a live notebook.

## Agree on one small task

Create a GitHub work item using the repository template. These are software-development tasks, separate from engineering investigations stored as issues inside the app. Describe the outcome, affected area, acceptance example, dependencies and task owner. Put your name on it before starting. Keep work small enough that the other person can understand and test it in one sitting; split storage, UI and renderer work when that makes review clearer.

Use these work areas to reduce overlap, choosing an owner per task rather than permanently reserving files:

| Area | Typical changes | Coordinate before changing |
| --- | --- | --- |
| Workbench | `workflow/` storage, HTTP API, browser controls and tests. | Source revisions, request/response fields and export snapshots. |
| Renderer | `notebook-renderer-poc/` fragments, templates, master assembly and verification. | Input schema, section identities, dependency pins and manifest fields. |
| Shared contract | `docs/architecture/`, schemas and interface fixtures. | Both contributors review before parallel implementations depend on it. |

Start with the [next milestone plan](docs/planning/NEXT_MILESTONE.md). Agree a minimal section/outline contract and fictional example together; then workbench storage and renderer assembly can progress independently. Name expected files in the work item. If both tasks need the same core file or schema, agree the sequence or pair on that part.

## Branch and commit

Begin from a current, clean `main`:

```sh
git switch main
git pull --ff-only
git switch -c feat/stored-sections
```

Use `feat/`, `fix/`, `docs/` or `chore/` followed by a short task name. Stage explicit files and inspect the staged diff, especially when you have private local examples:

```sh
git add path/to/changed-file
git diff --cached
git commit -m "Store writing sections with revision history"
git push -u origin feat/stored-sections
```

Open a draft pull request early if an interface is still being agreed. When ready, fill in the PR template and request the other contributor's review. Keep refactors, features, dependency upgrades and fixture regeneration in separate PRs unless required for one behavior.

Before merging, fetch the latest `main`, merge it into your task branch and rerun relevant checks. Resolve conflicts by checking both changes' intended behavior, not by choosing an entire side of a core file. Do not force-push `main` or another person's branch. If a shared change breaks the baseline, stop dependent work and land a focused repair or revert through a PR.

## Protect working records and contracts

- Preserve original writing, uploaded bytes and receipt timestamps. Corrections append attributed revisions rather than overwriting earlier records.
- Preserve exact source/asset selections and fixed-edition files. Building a new edition must not alter an old one.
- Keep stale-edit conflicts, path confinement and source escaping. Imported writing is data, not executable HTML, code or LaTeX.
- Describe API, schema and renderer-input changes; update the contract and relevant tests, and agree compatibility before the other implementation depends on them.
- For storage migrations, use an additive or explicitly versioned approach. Include a disposable-data test, recovery plan and explanation of how old records remain reachable. Never test against someone else's working database.

Keep student writing readiness, fragment freshness and book rebuild requirements separate. Reordering a topic should not rewrite an unchanged account. The [assembly design](docs/architecture/NOTEBOOK_ASSEMBLY.md) explains these boundaries.

## Keep personal data and evidence separate

Never commit live SQLite databases, `.data/`, credentials, private Discord imports, personal notebooks such as `AUK2.pdf`, local dependencies or compiler caches. Do not share or synchronize a live data directory between developers. Exchange a deliberately fictional fixture to reproduce a bug.

`audited-source/`, existing fictional source fixtures, `workflow/evidence/` and the renderer's saved release evidence are historical baselines. Do not regenerate or edit them as incidental cleanup. A deliberate baseline update needs its own reviewed change, explanation and new evidence; retain prior fixed editions. New exploratory output belongs under ignored `workflow/.test-output/` or `.local/`.

Avoid broad cleanup commands that delete ignored files: ignored data can still be valuable. AI-assisted platform development is separate from judged notebook prose; the [documentation guideline](docs/product/DOCUMENTATION_GUIDELINE.md) governs student content.

## Check the change

Run from the repository root:

```sh
sh scripts/check.sh
```

This runs renderer and workflow unit tests, JavaScript syntax checks, active documentation links, tracked local-data path checks and whitespace checks. CI runs the same command. It does not compile a PDF or exercise the full browser/HTTP workflow.

| Change | Additional evidence before merge |
| --- | --- |
| Capture, corrections, jobs, API or storage | Relevant regression tests; HTTP/compiler acceptance for affected flows. Show existing records and old editions remain reachable. |
| LaTeX, figures, pagination, manifests or assembly | Renderer acceptance into a new ignored directory, then inspect actual pages, navigation and old-edition hashes. |
| Browser controls or styling | Browser walkthrough including failure/empty states, keyboard use and a narrow viewport. |
| Documentation only | Quick checks and a read-through; do not claim a new runtime result from an old report. |

After compiler setup, run acceptance from the repository root with the selected Python and package paths. Give each run a new folder; these examples must not overwrite earlier runs:

```sh
export PYTHONPATH="$PWD/notebook-renderer-poc/.deps:$PWD/notebook-renderer-poc:$PWD/workflow"
"$NOTEBOOK_PYTHON" workflow/scripts/test_acceptance.py --output workflow/.test-output/my-task-http-1
"$NOTEBOOK_PYTHON" workflow/scripts/test_synthesis_acceptance.py --output workflow/.test-output/my-task-reading-1
"$NOTEBOOK_PYTHON" notebook-renderer-poc/scripts/run_acceptance.py --offline --output workflow/.test-output/my-task-renderer-1
```

The renderer's offline option needs an initialized TeX cache. Report commands and results in the PR, including anything not run. A unit-test pass does not replace a failed rendering check.

## Review and merge

The other contributor checks behavior, compatibility, scope and test evidence, then approves or requests a concrete change. Resolve review comments and wait for quick CI to pass. The task owner or reviewer can then merge; squash merging is preferred for a multi-commit task when available. Both contributors update local `main` afterward.

Repository files do not themselves enforce peer approval or prevent direct pushes. Once both contributors have access, the owner should require one approval, resolved conversations and the **Unit tests and JavaScript syntax** status check on `main`, where the repository plan supports protection. This setup does not change hosted protection settings or invite collaborators. [GitHub branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches).
