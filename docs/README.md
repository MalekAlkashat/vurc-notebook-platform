# Project documentation

Start with the [project overview](../README.md), [contribution guide](../contribution.md) and [next milestone](planning/NEXT_MILESTONE.md).

## Active guidance and implemented behavior

| Document | Use |
| --- | --- |
| [Documentation guideline](product/DOCUMENTATION_GUIDELINE.md) | Target capture, section writing, review and edition workflow. |
| [Modular notebook assembly](architecture/NOTEBOOK_ASSEMBLY.md) | Target stored sections, outline, fragment reuse and global book compilation. |
| [Next milestone](planning/NEXT_MILESTONE.md) | Small tasks, parallel work areas and shared acceptance example. |
| [Workflow API](../workflow/API.md) | Requests and behavior implemented in the local prototype. |
| [Renderer contract](../notebook-renderer-poc/CONTRACT.md) and [schema](../notebook-renderer-poc/schemas/bundle.schema.json) | Implemented renderer input and validation. |
| [Interface brief](../workflow/DESIGN.md) and [UI decisions](../workflow/UI_DECISIONS.md) | Owner preferences and recorded implementation choices. |

Target designs guide the next implementation; they do not mean a feature has shipped. Update implemented contracts and tests alongside behavior changes. Agree shared interfaces before parallel work begins.

## Research and historical records

- [Original research pack](../audited-source/notebook-standard/README.md), unchanged. Its `AGENTS.md` is archived source material, not active repository instructions.
- [Research audit](research/VURC_notebook_standard_audit.md), with [archive verification](research/audit-verification.json) and [cross-file checks](research/cross-file-checks.json).
- [Initial pre-workflow checkpoint](history/CURRENT_STATE.md).
- [Earlier renderer implementation prompt](history/Notebook_rendering_POC_agent_prompt.md), retained for provenance rather than current task assignment.
- [Renderer test report](reports/NOTEBOOK_POC_TEST_REPORT.md).
- [First workflow report](reports/WORKFLOW_PROTOTYPE_TEST_REPORT.md).
- [Synthesis workflow report](reports/SYNTHESIS_WORKFLOW_TEST_REPORT.md).
- [Saved workflow evidence index](../workflow/evidence/final-artifact-index.json).
- [Saved renderer acceptance evidence](../notebook-renderer-poc/artifacts/test-only/release-demo/acceptance.json).

Reports describe particular historical runs. Their links now use repository-relative destinations; original commands and environment paths in historical prose remain provenance. Use current setup instructions rather than an old report as a fresh-clone guide. Source PDFs, fixtures, frozen manifests and saved edition outputs remain in their original directories.

Current official/event requirements govern real judging; old research conclusions and successful software checks do not establish event acceptance. The product guideline identifies student-authorship and event-packaging boundaries.
