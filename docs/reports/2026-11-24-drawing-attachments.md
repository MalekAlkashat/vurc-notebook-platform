# Drawing attachment validation, 24 November 2026

The Draw button opens a blank whiteboard beside the capture attachment chooser. It offers six ink colors, three highlights, Fine/Medium/Bold widths, eraser, undo/redo and reversible Clear. Attach PNG adds an opaque 1600 × 1000 original to the pending capture. Save entry remains the explicit submission action. This does not add photo-background editing or vector editing of an already attached PNG.

Signature Pad 5.1.7 is bundled from its official npm release; the tarball integrity was verified before extracting the ES module. Its MIT license and file/package checksums are retained in `workflow/static/vendor/`. There is no runtime third-party request.

Executed against a separate fictional notebook on loopback port 6768:

- Drew twelve strokes using all six inks and all three highlights; inspected uniform highlighting over dark ink.
- Checked Undo, Redo, Clear and Undo of Clear, plus disabled attachment on an empty board.
- Closed the board and recovered all twelve strokes in a fresh browser tab, retaining marker and thickness selection.
- Resized between desktop and a 390 × 844 viewport; strokes retained proportions and controls stayed inside the dialog. Close remains alongside the title on phones.
- Attached the PNG, added fictional writing, recovered the capture and its attachment in another fresh tab, and explicitly saved to the fictional inbox.
- Compared stored original PNG bytes against the browser-exported PNG; verified 1600 × 1000 dimensions, opaque white background, asset checksum, JPEG preview and exact saved capture text.
- Ran `sh scripts/check.sh`: 44 renderer tests, 62 workflow tests, JavaScript syntax, issue-picker checks, new drawing resize/history tests, documentation links, data boundaries and whitespace passed.

No real notebook submissions were created during these checks. Physical iPhone/stylus hardware and browser-storage eviction were not tested. Device drafts can be cleared or evicted by the browser; successful server saves and verified backups remain the durable records. Renderer/PDF behavior is unchanged; no PDF compilation was performed for this UI change.
