# VURC notebook platform

An engineering notebook platform with a verified LaTeX/PDF renderer and a local issue and entry workflow. Student records are the source of truth. New knowledge is recorded in later entries; attributed corrections retain earlier source revisions. A generated edition pins its sources and artifacts instead of changing when new entries arrive.

The next workflow uses an **issue bank and capture inbox**: collect notes continuously, document meaningful dated steps in student-written sections, and assemble reviewed writing on demand. A stored book outline places those sections under chapters and topics. Builds reuse unchanged LaTeX fragments, refresh changed ones and regenerate book navigation through one master compilation. See the active [documentation guideline](DOCUMENTATION_GUIDELINE.md) and [assembly design](NOTEBOOK_ASSEMBLY.md). The inbox, stored sections, outline and fragment cache are not implemented yet.

## Current workflow

The first local student workflow is running: create an issue, save original writing and attachments, preview a PDF, create a fixed edition, and record a correction with its earlier source retained. See [workflow/README.md](workflow/README.md) to run it and [WORKFLOW_PROTOTYPE_TEST_REPORT.md](WORKFLOW_PROTOTYPE_TEST_REPORT.md) for executed checks.

The initial commit `89e7571` was pushed before workflow implementation. [CURRENT_STATE.md](CURRENT_STATE.md) preserves that historical checkpoint.

- [Run the student workbench](workflow/README.md)
- [Active documentation guideline](DOCUMENTATION_GUIDELINE.md)
- [Modular notebook assembly](NOTEBOOK_ASSEMBLY.md)
- [Workflow test report](WORKFLOW_PROTOTYPE_TEST_REPORT.md)
- [Browser example: edition A](workflow/evidence/browser-edition-a/notebook.pdf)
- [Browser example: edition B with correction history](workflow/evidence/browser-edition-b/notebook.pdf)
- [Renderer and running instructions](notebook-renderer-poc/README.md)
- [Implemented export contract](notebook-renderer-poc/CONTRACT.md)
- [Executable schema](notebook-renderer-poc/schemas/bundle.schema.json)
- [Research audit](VURC_notebook_standard_audit.md)
- [Renderer test report](NOTEBOOK_POC_TEST_REPORT.md)
- [Rendering implementation prompt](Notebook_rendering_POC_agent_prompt.md)
- [Untouched research standard](audited-source/notebook-standard/README.md)
- [Executed renderer acceptance evidence](notebook-renderer-poc/artifacts/test-only/release-demo/acceptance.json)
- [Recorded page inspection](notebook-renderer-poc/artifacts/test-only/release-demo/visual-review.json)

The original research standard, including its archived `AGENTS.md`, is reference material. The renderer's implemented contract and schema describe its actual behavior. The audit identifies corrections and unresolved event-specific packaging questions.

## First workflow milestone, implemented

Select a self-declared student, create an issue, save an entry and original attachment, preview a current PDF, create a fixed edition, then save a correction and create another edition. Automated and browser checks confirm that the earlier edition remains unchanged and the original writing remains reachable.

All committed example engineering content is fictional and marked TEST ONLY. Accounts, a real student pilot, production storage and deployment follow this local workflow test. The repository does not establish event eligibility or student authorship.

Some archived reports retain the absolute paths of the original workspace. Use the relative navigation above when reading this repository elsewhere. Frozen evidence is retained byte for byte.
