# First collaborative milestone

Build independently stored notebook sections under a versioned book outline. Reuse unchanged LaTeX fragments, refresh changed fragments and compile one complete notebook with working navigation. Keep the current capture/correction/edition flow working throughout.

## Shared example

Use fictional student writing: three small sections under two topics, with dates, two contributors, a useful image and an unresolved or failed trial. Both contributors should be able to inspect every rendered page. Keep personal team records out of the example.

## Task sequence

Create one GitHub work item per row and agree the owner before starting. Either contributor can take a task; suggested work areas help reduce overlap.

| Order | Work item | Suggested owner | Done when |
| --- | --- | --- | --- |
| 1 | Minimal section/outline/export contract and fictional interface example | Together, with one contract editor | Both agree identities, revision selections, dates, review state, placement, dependencies and failure behavior. Example validates against the proposed contract, distinct from existing contracts. |
| 2A | Section storage and API with compatibility | Workbench contributor | Create/revise/read a section, select exact sources, reject stale edits and expose review state. Existing entry APIs and history tests still pass. |
| 2B | Independent fragments and master outline | Renderer contributor | Shared example produces one real PDF with cover, hierarchy, contents, labels and reusable fragments. Reuse decisions are inspectable. No live database dependency. |
| 3A | Connect existing quick capture and inbox filing to section controls | Workbench contributor | An unassigned capture can be linked; students save writing and select sources. Existing entries remain reachable. Coordinate UI/API changes. |
| 3B | Versioned outline and edition selection | Workbench contributor, with renderer review | Placement, selected revisions, cutoff and coverage decisions freeze into renderer input. New work cannot silently modify a queued snapshot. |
| 4 | Connect preview/fixed editions and verify complete sequence | Together | Browser actions produce the master notebook. Missing writing, failed renders and pending review stay visible; earlier editions retain their bytes. |

Tasks 2A and 2B can run in parallel after task 1. Task 3A follows storage; 3B follows the contract and storage, coordinating shared files with 3A. Task 4 waits for both sides. Avoid implementing incompatible section models and reconciling them at the end.

## Shared acceptance walkthrough

1. Capture fictional notes from two contributors, including an unassigned note.
2. Save and review three bounded writing sections; arrange them under two topics.
3. Build edition A and inspect every page and link.
4. Build unchanged and confirm all section fragments are reused.
5. Revise one section; confirm only its affected fragment is regenerated.
6. Add a new topic and dated section; confirm dividers, contents and later page references update while unaffected fragments are reused.
7. Correct evidence used by an earlier section; check it needs review and its earlier version remains reachable.
8. Build edition B after review. Verify A is unchanged and B preserves meaningful earlier development.
9. Trigger a missing reference or failed compile. Check the failure is visible and the last successful edition is intact.

Use a feature branch per task and the [contribution workflow](../../contribution.md). Run quick checks for each PR; renderer and integration tasks also need actual compiler/browser evidence. Unit tests alone do not establish final notebook layout.

## Later work

Add authenticated identities, team access and tested backup/restore before a real shared student pilot. Event packaging, summary snapshots, credits and applicable part documentation follow their explicit contracts. Deployment and automatic model services are outside this first milestone.
