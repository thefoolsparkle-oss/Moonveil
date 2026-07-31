# Known issues

| Issue | Effect | Mitigation | Status |
| --- | --- | --- | --- |
| Container/database runtime compose is unverified locally | Docker CLI is absent in this workspace | Run the documented Compose profiles when Docker Desktop is available | External environment |
| Ark live execution is unverified | No claim of live-provider success | Explicit gates and mock HTTP tests; no default traffic | Blocked by credentials/budget |
| Starlette TestClient deprecation warning | Verification reports one non-failing warning | Track dependency migration | Open |
| ComfyUI loopback output URL | Safe remote-media downloader rejects loopback output URLs | Add an explicit trusted-local media policy before claiming local ComfyUI end-to-end persistence | Open |
| Existing SQLite development database is read-only in this session | It remains at its prior Alembic revision | A clean SQLite migration to `0013_continuity_reports` passed; release the file lock or restore write access before upgrading the shared local database | Local environment |
