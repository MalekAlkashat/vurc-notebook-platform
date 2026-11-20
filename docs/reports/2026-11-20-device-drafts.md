# Device drafts, weekly sign-in and compact phone header

## Implemented

Eng. Book replaces the workbench brand while SPARC remains the stored team/export identity. Writer selection is above the entry; phone navigation is behind Menu. Only the Admin button carries an operational notification dot (red critical, yellow optional); ignored notices remove their dot contribution. The dashboard retains alert details.

Capture, detailed entry/correction and synthesis forms persist device drafts in IndexedDB, including selected original files and captions. Recovery is explicit. Concurrent tabs use separate working copies; revision-checked deletion preserves newer cached changes. Corrections and syntheses retain their original stale-edit checks. Successful server acknowledgements clear their draft; failures retain it. Cache failures are visible. Browser clearing, eviction and private browsing can remove this cache, so saving remains essential.

Sessions last seven days and persist across restarts in private authentication storage outside notebook backups. Only hashed tokens and credential bindings are stored. Logout and credential changes revoke access. The upgrade from the previous in-memory implementation needs one fresh sign-in.

## Verification

- Full repository checks: renderer and workflow tests, JavaScript syntax, whitespace, links and private-data boundaries. Added HTTP coverage restarts the server on its original port and reuses both role cookies, with student administration still forbidden. Session tests cover seven-day expiry, credential changes, logout, secret-free database contents and exclusion from verified backups.
- Browser walkthrough on a separate fictional notebook recovered exact multiline text and a selected attachment in a fresh tab. The server database still contained zero captures/assets before submission, confirming local caching did not submit writing.
- Browser continuation to the local QA tab was blocked by browser URL policy. Final layout and live-service checks are performed separately through the public hostname. Physical iPhone focus zoom and seven days of elapsed real time are not simulated claims.
- No renderer/PDF behavior, real source records, fixed editions or cloud synchronization implementation changed.
