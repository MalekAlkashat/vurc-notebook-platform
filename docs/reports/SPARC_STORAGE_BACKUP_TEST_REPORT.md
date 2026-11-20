# SPARC storage and backup verification

Executed on Windows, 20 November 2026 (Asia/Kuwait), using Python 3.14.6, the locked Python dependencies, and Tectonic 0.17.0. All acceptance records were explicitly fictional software fixtures in disposable directories, separate from the live notebook and its OneDrive destination.

## Checks executed

- `sh scripts/check.sh`: 44 renderer tests and 34 workflow tests, JavaScript syntax, documentation links, private-data boundaries, and whitespace. Backup tests cover identity separation, missing data, lost identity, original-source tampering, YAML revisions, inbox, synthesis history, retention, interrupted renders, and non-destructive restore. HTTP tests cover administrator-only backup endpoints.
- `workflow/scripts/test_team_backups_acceptance.py` with `--port 6767 --public-url https://notebook.malek.buzz` and a new disposable `--output`: passed through the existing Cloudflare tunnel. A final replay on port 6769 additionally exercised quick-capture inbox export. Separate admin/team credentials came from the server environment and were not included in artifacts.
- Acceptance verified anonymous denial, student creation/upload/download, admin restrictions, corrections and stale-edit conflicts, preview/draft labels, two fixed editions, unchanged edition A after B, original source/asset bytes, backup verification, restore, session revocation, and reopening the same data from a separate copied code directory.
- Browser walkthrough on an isolated port: administrator and shared-team sign-in, sign-out, team identity, administrator backup status, manual backup busy/completed states, and desktop/390-pixel phone layouts. The manual backup completed and its button became available again. Backup failure persistence and continued local saves were checked in automated tests.
- Rasterized and inspected all five pages of the fictional SPARC edition B and the one-page synthesis PDF with Poppler. Team/draft headers, contents, correction history, original code, and integrity record were visible without fixture banners, missing glyphs, clipping, or overflow. The source writing itself explicitly identified the verification material as fictional.

## Live installation

Before initialization, the live database had zero records, assets, captures, syntheses, and jobs. Its previous directory was preserved separately. The installation was explicitly initialized as team SPARC; no existing submission was relabelled. Public authenticated state reported SPARC, team mode, and zero issues/entries after acceptance ended.

The configured destination is the owner's AUK OneDrive `SPARC Notebook Backups` folder. The initial snapshot verified with `python -m notebook_workflow --verify-backup <snapshot>`. A fresh manual snapshot was also requested through the public Admin API, verified, and restored by the CLI into a separate local recovery-check directory. Status reported **Backup prepared locally for OneDrive**; cloud synchronization was not asserted. The local launcher selects the data directory outside Git and rejects a missing identity or database. Credentials remain outside the checkout and outside snapshots.

## Limits

This is evidence for the tested software flows, not a student-authorship or event-eligibility decision. Automatic startup after reboot and broader operational server hardening were not implemented. OneDrive cloud upload/recovery was not verified; snapshot integrity was verified locally. Historical fictional fixtures, archived sources, and prior saved renderer editions were not regenerated.
