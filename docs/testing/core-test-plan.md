# Core test plan

The test suite is separated into `unit/`, `integration/`, `api/` and `e2e/`.
It covers every required legal/illegal job transition, version append-only and
concurrent allocation behavior, relation semantics and project isolation, MIME
signatures and storage path safety, migration upgrade/downgrade/re-upgrade,
seed idempotency, catalog validation, API envelopes/pagination/idempotency,
Fake Provider success/failure, worker claim races, full image-to-video lineage,
and application-instance restart recovery.

Run from `backend/` with an isolated in-repository temporary path:

```powershell
$env:PYTHONPATH='.'
python -m pytest -q --basetemp=.test-tmp/run
```

The suite uses independent SQLite files and independent storage directories.
It does not contact a remote provider or rely on a remote placeholder URL.
On Windows, run all checks with `powershell -ExecutionPolicy Bypass -File
scripts/verify-phase-2.ps1` from the repository root.
