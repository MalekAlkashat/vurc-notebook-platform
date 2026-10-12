# Combined writing and reading workflow

2026-10-12. Scope: the local workbench's issue synthesis, source reading view and draft PDF export. The owner requested a coherent account assembled from scattered student ideas, inline pictures and less technical bookkeeping in the reading surface.

## Result

An issue now opens its synthesis as the primary reading view. The draft can combine entries by multiple students, keep its source revisions, include original pictures with short captions, and retain every editorial version. Source entries, original imports, receipts and file fingerprints remain available through expandable details. New or corrected entries mark the synthesis as needing an update.

The historical two-day example was rewritten by Codex from the supplied reports and saved through the editor. It is explicitly labelled AI-assisted and for student review. No measured engineering result was invented. The workbench does not yet call a model API automatically.

## Executed checks

- Storage: all 20 tests passed, including original capture integrity and six synthesis tests covering multiple contributors, append-only versions, source staleness, concurrent saves, attribution and fixed-edition selection.
- Existing HTTP/compiler workflow: all 13 acceptance checks passed with zero skips. Evidence is retained locally under `workflow/.test-output/synthesis-regression-20261012/`.
- New HTTP/compiler workflow: all four acceptance checks passed. They cover multi-student synthesis, pinned reading-PDF bytes, stale-source rejection, update/version history and restart persistence. Evidence is under `workflow/.test-output/synthesis-api-20261012/`.
- JavaScript: app, presentation and synthesis modules passed syntax checks.
- Browser: saved the combined draft through the real form; verified that editing reopens the supplied text and captions; required-title validation blocked an empty save; cancellation discarded only the temporary validation edit.
- Browser navigation: supporting-source buttons opened each original entry; Read synthesis returned to the combined view; record details, import notes, original-file details, source history and synthesis history expanded to their real contents.
- Existing controls: Write entry/cancel, student dialog/Escape, issue form/cancel, entry search and fixed-edition creation were exercised.
- Pictures: all four original images loaded with their actual dimensions; gallery links point to the verified original-asset endpoints.
- Keyboard: Enter operated the supporting-sources disclosure with focus on its summary. Existing focus outlines and native dialog focus management are retained.
- Responsive: inspected a 390-pixel phone viewport; no horizontal overflow, and all pictures fit in the single-column gallery. The viewport override was reset afterward.
- Browser console: no warnings or errors in the final reading view.
- PDF: inspected both rendered pages of the real combined draft. All narrative blocks and four captions passed the reading-PDF text check. Pictures retain their aspect ratios, with no observed clipping. The readable export has no internal IDs, prototype season cover or empty archive page.
- Integrity: earlier historical PDF hashes remained unchanged; source entry files and original pictures remain outside source control in the ignored local data directory.

## Interface quality gate

- Hard gate PASS: real supplied evidence, safe text-node rendering, working controls, required-field feedback, responsive layout and keyboard disclosures were verified. The inherited ink/paper, secondary-text and green-accent colors retain their recorded AA contrast ratios.
- Purpose gate PASS: the combined account is the reading focal point; pictures explain the design, and expandable details provide source inspection without dominating the page. No decorative assets, gradients or generic AI iconography were introduced.
- Liveliness PASS: ENERGY 1 / RHYTHM 2 / MOTION 1 remains the owner's compact workbench direction. Navigation, prose, pictures and publication records have distinct useful layouts.
- Craftsmanship PASS: source capture, editorial writing and frozen reading output have separately verified behavior. The new modules and documented decisions keep presentation logic separate from storage and rendering.

These results describe the local prototype and executed scenarios. They do not establish authenticated student authorship, student approval of the draft or production readiness. Private-source screenshots and rendered drafts are retained only under the ignored local import directory.
