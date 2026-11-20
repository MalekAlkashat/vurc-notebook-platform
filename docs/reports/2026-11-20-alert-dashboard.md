# Alert dashboard and phone layout validation — 2026-11-20

The top-right alert indicator opens a native dialog. Administrator findings include backup failures/configuration, notebook storage readability and capacity, PDF compiler availability, latest failed builds, unfiled captures and an explicit unmonitored-cloud-sync reminder. Red findings cannot be dismissed. Yellow notices can be ignored per browser origin and restored. Polling continues while writing; operations details require administrator authentication. Student sessions see only connection/session alerts.

## Executed browser checks

An isolated fictional notebook on port 6768 used a deliberately invalid backup destination and missing compiler. No test captures, files or edits were inserted into the real notebook.

- Administrator sign-in displayed one red critical backup alert and two yellow notices. The alert popup led to the new admin dashboard, retaining backup, publishing and student-name controls.
- Both optional notices could be ignored. After reload, the critical alert remained and the ignored notices stayed hidden. Show/restore controls recovered them.
- Repairing the fictional destination and choosing Back up now produced a verified local snapshot and cleared the backup alert. Cloud sync remained explicitly unconfirmed.
- Student sign-in did not expose operational notices or the dashboard link. Stopping the isolated server produced a red connection alert with guidance to retain unsaved writing. Restarting it produced the expected expired-session guidance; signing in again restored access.
- At a 390px viewport, the dashboard stacked its status panels, alert cards remained contained and no horizontal overflow was observed. Focused visible inputs were at least 16px (the writing textarea was 18px), with page gutters. Desktop layout was also inspected. Manual pinch zoom remains enabled; physical iPhone/Safari verification was not performed.
- The final browser console had no errors. A fictional dashboard screenshot was saved locally outside tracked files.

## Server and recovery checks

Public administrator access to the deployed alerts endpoint succeeded. It reported readable storage, available compiler and no critical findings; the optional cloud-sync reminder remained. A logical SQLite fingerprint matched before and after the live code restart. Neither original data nor notebook identity was reinitialized.

Verification exposed that stopping a Windows task can leave a detached supervisor alive with its old environment. The supervisor now supports a cooperative shutdown marker, and the restart helper waits for confirmed child cleanup before restarting the launcher. Credential/environment edits require that full restart. The dedicated shutdown regression checks that the owned child exits and its port is released. The helper was exercised on the installed task, producing a fresh launcher/supervisor. Recovery tests also exposed a race where a running venv launcher could create its Python descendant before job assignment; Windows children now start suspended until assigned to their job, then resume. The crash regression deliberately delays assignment to reproduce that window. Tests tolerate normal child startup timing rather than depending on a brief transient status. The implementation follows Microsoft's [job-assignment](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject) and [thread enumeration](https://learn.microsoft.com/en-us/windows/win32/toolhelp/thread-walking) APIs.

The full repository checks cover 44 renderer and 52 workflow tests, JavaScript syntax, whitespace, documentation links and tracked-data boundaries. Seven new alert tests cover severity, role-protected HTTP behavior through the existing origin tests, old unchanged snapshots, storage/capacity failures, successful build retries and backup errors remaining visible while retrying. No PDF content changed, so PDF compilation was not repeated.

## Explicit current limits

Session cookies last eight hours, while server sessions remain in memory and end at restart. Unsaved form text and selected file bytes remain only in the open tab; there is no local draft cache or automatic server draft save. Browser leave warnings do not protect against mobile tab eviction. Only successful server saves become durable backed-up records. The dashboard monitors an open browser session; it does not send background notifications or prove OneDrive cloud synchronization.
