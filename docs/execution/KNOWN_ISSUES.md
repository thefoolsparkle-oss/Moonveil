# Known issues

| Issue | Effect | Mitigation | Status |
| --- | --- | --- | --- |
| Installed LGPL FFmpeg disables `libx264` | H.264 export is not currently verified | Probe uses the explicit executable path; record a compatible encoder runtime before release | External runtime |
| Ark live execution is unverified | No claim of live-provider success | Explicit gates and mock HTTP tests; no default traffic | Blocked by credentials/budget |
| PostgreSQL/MySQL runtime compose is unverified locally | Server database smoke test absent | Compose profiles and migration configuration documented | Blocked by Docker/runtime |
| Starlette TestClient deprecation warning | Verification reports one non-failing warning | Track dependency migration | Open |
| ComfyUI loopback output URL | Safe remote-media downloader rejects loopback output URLs | Add an explicit trusted-local media policy before claiming local ComfyUI end-to-end persistence | Open |
| Existing SQLite development database is read-only in this session | It remains at its prior Alembic revision | A clean SQLite migration to `0013_continuity_reports` passed; release the file lock or restore write access before upgrading the shared local database | Local environment |
