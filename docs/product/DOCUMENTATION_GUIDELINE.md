# Engineering notebook documentation guideline

Updated 14 October 2026. Active direction for the next workflow milestone; the implementation boundary is recorded below. The archived research standard remains unchanged.

**Capture continuously, document meaningful dated steps regularly, and assemble the reviewed notebook on demand.** Keep an issue bank for ongoing investigations and an inbox for notes that have not yet been assigned. An issue can contribute several pieces of notebook writing before it is finished.

The book has a stored outline of front matter, chapters, topics, writing sections and appendices. Each writing section has reusable LaTeX output. A build creates missing fragments, refreshes changed fragments, reuses unchanged ones and compiles them under that outline. New topics update the outline, cover as applicable, contents and navigation. See [modular notebook assembly](../architecture/NOTEBOOK_ASSEMBLY.md) for the build contract.

## What the bank holds

| Record | Purpose | Essential information |
| --- | --- | --- |
| Capture | Preserve an original note, photo, sketch, test result or code reference, without requiring polished writing. | Student author and contributors, reported work date or unknown timing, original content and attachments. The system records receipt time and source provenance separately. |
| Issue | Keep one continuing question or investigation together. | Question or objective, owner, subsystem or category, engineering status and related investigations. |
| Writing section | Store an independently maintainable account, such as a dated design step or comparison. | Stable identity, title, reported work date or range or explicitly unknown timing; writers and contributors, issue links, selected source revisions, account and evidence. A section may contain several dated steps or span several pages. |
| Issue overview | Help the team find the current question, position and next work. | Short current context with links to sections and pending notes. It does not replace the dated record. |
| Notebook outline | Define the book hierarchy and where selected writing belongs. | Versioned front matter, chapter/topic containers, ordered section revision references, divider roles and appendices. |
| LaTeX fragment | Reuse the rendered form of one writing revision. | Validated generated source, exact content/asset dependencies and template version. Global numbering and page references are resolved by the master build. |
| Edition | Preserve exactly what was assembled or delivered. | Scope, work cutoff, selection freeze time, selected writing revisions, figures, summaries, ordering, coverage decisions and rendered files. Record an event and delivery details when applicable. |

Keep each piece of writing once. The bank can show it by issue, subsystem, date or readiness without making separate copies. Link shared evidence across investigations rather than duplicating its source. Show useful titles, dates and contributor names to students; keep internal identifiers and file checksums in supporting details.

## When documentation happens

1. **During or after a work session:** save notes and original evidence. Allow incomplete and unassigned captures. Record unknown dates honestly; uploading today does not mean the work happened today.
2. **When a decision, test or iteration becomes understandable:** students select the relevant captures and write a bounded section. Several students' notes can support one shared account. Do not require a complete design cycle or a full page for every session.
3. **At a regular team review:** link unassigned notes, resolve questions with contributors, and check which meaningful work still lacks writing. Start with a weekly review and adjust after the pilot; this cadence is a project choice.
4. **Whenever a readable notebook is needed:** request a preview. Review previews may include clearly labelled drafts; delivery previews use ready writing. Check flow, figures, navigation and gaps.
5. **For a checkpoint or event:** confirm the selection and delivery requirements, then freeze a named edition. Continue working in the bank afterward.

“Document issue” should open its source selection and section writing workspace. “Build notebook” should follow the stored outline, refresh the required LaTeX fragments and rebuild book navigation. A section that has never been rendered can be created from existing student writing; missing engineering writing remains a visible writing task. Neither action waits for an issue to close, and export should not be the first time the team tries to reconstruct its season.

## How to write a section

Write in the team's first-person voice: **we**, **our**, and **us**. Identify actual writers separately from everyone who contributed to the engineering. Explain the problem, the options or change considered, the reasoning, the evidence available and what remains unresolved. Include only the parts relevant to that step; these are prompts, not headings that every section must fill.

Use roughly 150–250 words as a starting point for an ordinary step, with more space where a comparison or test needs it. This is an editorial preference, not a limit or judging rule. Combine repeated updates, but retain alternatives, failed trials, contradictory observations and uncertainty when they explain a decision. Distinguish a planned result from an observed one. Missing measurements stay missing until a student supplies them.

Place selected pictures, drawings, data or code explanations near the reasoning they support. Use captions that explain their relevance. Keep all original uploads in the bank; a duplicate photo need not appear in every edition. There is no required page count per issue or section.

For judged notebooks and summaries, students write the substantive account. Software may arrange and render their writing; assistance can offer questions and feedback rather than supplying replacement prose. AI combining student notes into finished submission writing still supplies writing, and review or attribution does not create an exception to the current policy. The existing AI-written historical demonstration remains private simulation material. [Student-Centered Policy](https://library.globalrobotics.org/hc/en-us/articles/51372675292820-Student-Centered-Policy).

## How later work affects earlier writing

Keep original captures and append attributed corrections. Students can reorganize an unpublished section as they clarify their thoughts, retaining its earlier versions and selected sources. Record both the work dates and the writing or revision dates. A retrospective explanation must not appear to have been written at the time of the original work.

New work outside a section's date range normally becomes a later section. It does not make every earlier section obsolete. If a corrected source changes an earlier claim, return the affected section to needs review and save an attributed revision. If a later test changes the team's conclusion, explain the change in a new dated section and link back to the earlier one. Update the current issue overview without rewriting history to make the final design appear inevitable.

Fixed editions never change in place. A correction after publication appears in a later edition with its reason; the earlier writing and edition remain retrievable. LaTeX is generated from selected writing revisions. Students edit the writing records, and the renderer rebuilds a preview or new edition from them.

## Readiness and selection

Keep three decisions separate:

| Decision | Proposed states | Meaning |
| --- | --- | --- |
| Engineering progress | Active, paused, resolved, abandoned; allow reopening. | What is happening with the investigation. |
| Section writing | Draft, needs review, ready. | Whether the students have checked this account for assembly. |
| Edition selection | Included, deferred, excluded. | What appears in a particular edition, with a reason for deferral or exclusion. |

An active or abandoned issue can have ready sections. A resolved issue can still have documentation gaps. Before marking writing ready, its student writers and a designated student reviewer check attribution, dates, source links, evidence, outside-source credits and unresolved claims. Record readiness against that exact writing revision and its source selections; changed writing requires another review. “Ready” is a local workflow decision, not a claim of official eligibility. Missing evidence becomes a visible question; broken references or unavailable selected assets block assembly until repaired.

For a season edition, start with all ready sections through the work cutoff, carrying earlier development forward through its reviewed revisions. The work cutoff describes the reported work covered; the request-time freeze pins the writing and source versions actually selected. A late-written account of earlier work retains both dates. Place unknown timing explicitly rather than guessing its place in chronology. Select complete section revisions; a section spanning the cutoff needs an explicit scope or writing decision, not silent cropping.

Review material work in the bank that has no section, pending corrections and deferred writing. Resolve corrections affecting included claims, or describe their uncertainty in reviewed writing, before freezing a season edition. Do not silently carry a superseded claim forward. Record omissions and their reasons in the edition's coverage record. Duplicate or unrelated material may be excluded; failure or an unfinished outcome alone is not a reason to omit relevant engineering. A focused subsystem preview must be clearly named as a partial view.

Use the stored chapter/topic outline as the primary reading order, preserving dated development within each topic. Add issue and chronological navigation into the same sections. A chronological export can use an alternate outline without copying the writing. The current rubric permits organization by sections; global chronology is not the only accepted structure. [Engineering Notebook Rubrics](https://library.globalrobotics.org/hc/en-us/articles/50475256149268-Engineering-Notebook-Rubrics), [archived rubric, page 1](../../audited-source/engineering-notebook-rubric-v2.0.pdf).

Assemble student-written summaries and applicable supporting records with the selected sections. Summaries point into the evidence; they do not replace it. Confirm the event's format and deadline before delivery. The current policy calls for separate summaries, while the dedicated summary instructions call for embedded pages in digital submissions. Retain both draft packaging options pending event instructions or authoritative clarification. Preserve the actual submitted summary versions and delivery record. [Judging Engineering Notebooks](https://library.globalrobotics.org/hc/en-us/articles/50473866288148-Judging-Engineering-Notebooks), [Student-Centered Policy](https://library.globalrobotics.org/hc/en-us/articles/51372675292820-Student-Centered-Policy), [summary instructions](https://library.globalrobotics.org/hc/en-us/articles/52162916563604-Season-Code-and-Credit-Summaries-for-Judging).

## Example of one issue developing

Fictional illustration, not ACM season evidence:

| Issue bank | Notebook sections | What happens next |
| --- | --- | --- |
| Improve intake reliability; notes from several students, photos and trials remain together. | A dated geometry comparison; a later feeding trial with an unresolved jam; a later comparison of fixes. | Students add another section when the retest is available. The issue can remain active. |
| Current overview links to those steps and identifies the pending retest. | A preview includes the ready steps and reports the pending work. | A fixed edition pins those exact revisions. Later results appear in the next edition. |

## Evidence behind this direction

Purdue SIGBots describes notebook entry pages with dates, categories and export statuses, organized through database filters and views. This supports separating organization from export. Its older formatting-score advice is not current judging authority. [Purdue Notion workflow](https://wiki.purduesigbots.com/judging/notion).

The supplied reference analysis identifies dated, attributed development, alternatives, failures and retests across its assessed notebooks. Purdue's university example also groups work by topic. These are team examples, not a representative study of professional industry practice. The specific capture inbox, section review and frozen edition process here is our platform design. [Reference analysis](../../audited-source/notebook-standard/REFERENCE_ANALYSIS.md), [Purdue example release](https://wiki.purduesigbots.com/judging/resources/blrs2).

Current judging guidance values evidence of trying, learning and changing direction, including confusing results. That supports selecting coherent engineering steps without removing their setbacks. [Judging Engineering Notebooks](https://library.globalrobotics.org/hc/en-us/articles/50473866288148-Judging-Engineering-Notebooks).

## What the prototype supports today

| Today | Still to build |
| --- | --- |
| Issues, original entries requiring a primary issue, immutable uploads and attributed entry corrections. | Unassigned capture inbox, issue status changes, contributor lists and links across issues. |
| One current synthesis per issue, based on every current entry, with version history and an update flag. All syntheses remain drafts. | Several dated sections per issue with selected sources, student review and readiness. |
| Preview and fixed editions snapshot all current records. A separate reading PDF includes supplied syntheses. | A versioned book outline, explicit section selection, coverage review and cached LaTeX fragments, then one master compilation with navigation and event packaging. |
| Self-declared identities and local TEST ONLY storage. | Authenticated student identities, team access, backup and restore before a real pilot. |

The app stores supplied writing and does not call a model. Its AI-assisted draft label records origin; it does not authorize judged publication. The [API contract](../../workflow/API.md) describes implemented behavior. This guideline does not introduce new endpoints or change stored records.

## Next implementation sequence

1. Add the capture inbox and linking workflow while retaining existing source entries and original bytes. Keep quick capture separate from polished writing.
2. Add dated section records, selected source revisions, writers, related issues and version history. Retain existing syntheses as draft demonstrations; do not automatically turn them into ready sections.
3. Add student review, readiness and questions about missing evidence. Track source corrections affecting a section separately from later work awaiting a new section.
4. Add the versioned notebook outline, chapter/topic placement, edition scope, selection, cutoff and coverage review. Pin exact section revisions and dependencies; retain prior editions unchanged.
5. Add cached section fragments and a master LaTeX assembler following [NOTEBOOK_ASSEMBLY.md](../architecture/NOTEBOOK_ASSEMBLY.md). Rebuild cover metadata, dividers, contents, page numbers and links when book structure changes. Preserve separate and embedded draft summary packaging options and event history.
6. Test the complete local sequence with fictional material, then add identity and backup safeguards and run a small student pilot. Measure capture friction, writing time and whether readers can follow the development.

Acceptance must exercise two students contributing to one investigation, an unassigned capture, a failed trial, multiple sections, an open issue with ready writing, a deferred section and a late correction. Build edition A, add later work and build edition B. Verify A remains unchanged, B retains the meaningful earlier development, excluded material is accounted for, and original sources remain reachable. Inspect the actual rendered pages and navigation, not only stored records.
