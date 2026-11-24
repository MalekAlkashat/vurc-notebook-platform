# Workbench interface decisions

## Device drafts and compact header — 2026-11-20

- Eng. Book is the product label; the stored SPARC team identity remains unchanged.
- On phones the header contains the brand, Admin (when authorized) and Menu. Writer selection sits immediately above the entry workspace.
- Admin alone carries a red/yellow dot when active findings exist, with severity/count in its accessible label. Connection/session failures remain visible to all affected users.
- Device draft storage includes attachment bytes and supports explicit recovery across tabs/reloads. It never submits writing automatically or changes pinned correction/synthesis revision checks. Cache errors remain visible; browser data is not a substitute for saving.
- Seven-day sign-ins survive server maintenance; changing credentials or signing out revokes access.

## Operational alerts and phone inputs — 2026-11-20

- The top-right indicator stays available while scrolling. Critical findings use red with an explicit action-needed label; optional notices use yellow. Severity is also written in text for accessibility.
- Admin is now a status dashboard: local notebook/storage, backup and compiler readings, actionable alerts, backup controls, publishing and retained editions. Operations remain restricted to the administrator role; student alerts cover their connection and session only.
- Optional notices can be ignored locally and restored. Critical alerts stay visible until their underlying condition resolves. Status refreshes do not rebuild unchanged alert cards, preserving focus and reading position. The Admin dashboard opens on request; the header no longer has a separate alert popup or counter.
- The dashboard reports local backup verification separately from unknown OneDrive cloud sync. It does not infer that a quiet notebook needs a new snapshot merely from an old snapshot date.
- Phone text inputs are at least 16px to avoid focus zoom. Forms remain within page gutters; manual pinch zoom is available. Responsive browser checks cover 390px layouts, but do not replace physical iPhone testing.

Executed checks and limitations are recorded in the [alert dashboard report](../docs/reports/2026-11-20-alert-dashboard.md).

The owner chose **during-build** interface quality rules and **a compact workbench with denser lists and utility controls** on 2026-10-12. DESIGN.md records that supplied direction. The optional skill installation wizard was not invoked.

Design read before generation: a notebook workbench for VURC students, compact utility controls with visible evidence and revision history, **ENERGY 1 / RHYTHM 2 / MOTION 1**.

## Decisions and purposes

- A two-column issue/entry index and writing surface keeps the student's question beside the source they are reviewing; this follows the supplied workbench direction.
- Dense index rows and generous writing space distinguish navigation from substantive engineering writing. The fixed-edition strip has a separate horizontal record layout because it serves publication history.
- Dark ink, warm paper and a restrained green accent make the notebook feel like a working engineering record. The green identifies selected records and the save action, rather than decorating every component.
- System sans text supports compact utility controls. Georgia is used for student writing and entry titles to echo reading a printed notebook without introducing another font download.
- The fixed light theme supports prolonged writing against a paper-like page and aligns with the existing printable notebook. No theme toggle is shipped.
- No logo, people imagery, testimonial, statistics or decorative icon was invented. Counts are calculated from actual current records.
- The recurring title/source-revision/date treatment is the identity motif: every record states what was written, who wrote it and which revision is being read.
- Plain borders separate source records; shadows appear only on the floating background-build panel to distinguish its temporary foreground position.
- One workspace focal point is the entry title and body, or the empty guidance before any entry exists. The surrounding utility controls are smaller.
- A persistent TEST ONLY notice states that writer selection is self-declared rather than authentication, and that exports are marked for testing.
- Native dialogs handle short student and edition forms, provide modal focus management and close with Escape. The substantive editor remains on the main writing surface.
- Source writing is displayed using textContent with preserved whitespace; the interface does not interpret student HTML or silently rewrite prose.
- Uploads are attached by immutable server asset IDs. Detach changes the current entry selection and does not claim to delete an original file.
- A preview and a fixed edition have separate actions and destinations. The background job panel explains the distinction and exposes PDF, LaTeX, manifest and source snapshot links after completion.
- Reduced-width screens stack the writing surface below two compact index panes, with wrapping text and controls at least 44 pixels high. There is no entrance or scrolling animation.
- Missing evidence is displayed as a question after a saved entry, rather than silently fabricating test detail or claiming judging quality.

## Combined reading view

The owner requested that scattered student entries be reorganized into new coherent writing and that technical bookkeeping be removed from the main reading surface.

- Selecting an issue opens the combined account, making the design's progression the focal point. Original entries remain one click away in the source index.
- A plain AI-assisted / student-review label explains authorship without a promotional badge. Source names and entry counts identify the evidence behind the writing.
- Pictures use their original aspect ratios and short editorial captions. A two-column gallery on desktop becomes one column on mobile; each picture opens the original file.
- Original reports render a small safe Markdown vocabulary using DOM text nodes. Imported provenance notes, receipts, revisions and file fingerprints sit in expandable sections to preserve evidence while keeping reading concise.
- Synthesis editing is a separate form and version history. It reorganizes supplied ideas without changing the original source record or disguising AI assistance as student writing.
- A new or corrected entry produces a visible update request. The reader can distinguish the current working account from a retained edition.
- Read PDF is the primary export when a synthesis exists. Technical files and the original-entry PDF are grouped under Files and sources.
- The readable PDF starts with the actual design title and human source references. It omits the prototype season header, internal identifiers and empty archive pages because those obscure the account being reviewed.

## Delivery gate evidence

The drawing attachment dialog uses the existing warm-paper controls and a white canvas, with six named ink colors, three named highlights and three thicknesses. Selection has a visible ring and accessible pressed state. Native dialog focus/Escape behavior is preserved. Attach PNG is deliberately separate from Save entry; closing retains unfinished work and device draft recovery includes strokes. Highlights flatten each complete stroke before multiplying, avoiding dark seams between curve segments. A fixed export coordinate space preserves proportions when the viewport changes. Signature Pad is bundled locally with its MIT license and checksum metadata. The [drawing validation report](../docs/reports/2026-11-24-drawing-attachments.md) records executed checks and limits.

The mandatory antislop Delivery Gate was executed after integration. The [gate report](UI_GATE.md), [browser record](evidence/browser-checks.json), [desktop screenshot](evidence/workbench-desktop.png) and [mobile screenshot](evidence/workbench-mobile.png) record the evidence.

Static review recorded during construction: every displayed button has an event handler or native submit/dialog behavior; all output uses textContent; no shipped theme toggle, external font, fabricated data or decorative visual asset exists; dialogs are native and focus indicators are defined. Responsive and live-flow verification is recorded by the main integration task after the API and renderer are running.

Executed static checks: JavaScript passed `node --check`; the HTML has no duplicate IDs or orphaned label targets; every literal JavaScript ID reference exists in the HTML; no interface source contains an em dash. Calculated text contrast is 11.65:1 for ink on paper, 6.35:1 for secondary text on paper, 5.61:1 for secondary text on the index background, 8.69:1 for green links on paper, 8.77:1 for white save-button text on green, 7.57:1 for the test notice, 8.69:1 for evidence-question text, and 7.42:1 for error feedback. Disabled-control text was darkened after its initial contrast check fell below 4.5:1.

## Phone drawing workspace

Desktop follow-up: the owner requested a single-screen default. At widths of at least 1000px the app uses a viewport-height flex shell, with a compact shared writer/draft row and independent composer/history overflow. The textarea takes remaining height with a readable minimum. Expanded controls and long records stay accessible through internal scrolling; the admin dashboard has its own scroll region. Phone layout retains document scrolling.

Phones are the primary drawing input. The drawing dialog fills the viewport and puts a collapsible Tools palette over the top-right corner of the canvas. Selecting a color or eraser returns focus to the palette toggle and collapses it; Escape first closes the palette. Undo/Redo use compact, labelled buttons beside Clear and Attach PNG. Touch targets are at least 44px. New blank boards use the available screen aspect ratio; saved strokes retain their dimensions across rotation, avoiding stretching or clipping. Existing landscape drafts remain compatible. Device draft caching and explicit submission are unchanged.
