# Unified JPEG photo previews — 2026-11-20

New still-photo uploads retain their immutable original bytes and receive an independently hashed JPEG for browser display and PDF figures. JPEG, PNG, HEIC/HEIF, WebP, AVIF, TIFF, BMP and still GIF decode through pinned Pillow 13.0.0 and pillow-heif 1.8.1. This removes the Windows service dependency on an external HEIC converter being on PATH.

The derivative applies orientation, fits within 2560 pixels on its longest edge, normalizes to RGB/sRGB, flattens transparency onto white, and saves at JPEG quality 90 without copied EXIF/GPS. The original remains available with its metadata. Originals remain limited to 10 MiB, dimensions to 20,000 pixels per side and 100 megapixels. Animated/multi-page images and undecodable pixels are rejected rather than silently reduced to one frame. Existing assets and fixed editions are not rewritten.

Validation performed:

- Full repository checks: 106 tests, JavaScript syntax, whitespace, repository links and private-data boundaries.
- Actual generated codec files exercised all eight input formats; originals matched byte for byte and all previews decoded as RGB JPEGs.
- Tests checked EXIF portrait rotation, bounded dimensions, white transparency, metadata removal from derivatives, rejection before storage, and authenticated student HTTP HEIF/PNG upload with original and preview retrieval.
- A queued edition pinned both image hashes. Backup and restore preserved both representations; changing the queued preview blocked validation.
- A separate fictional notebook compiled a seven-page PDF containing HEIF, PNG, WebP and AVIF figures. All three figure pages were rasterized and visually inspected; orientation, labels, captions and colors appeared correctly.

Physical iPhone/Safari capture and every possible camera format have not been tested. HEIC fixtures were generated codec files, not private student photographs. Browser walkthrough and live service health are checked separately after deployment. No test images or entries are submitted to the live team notebook.
