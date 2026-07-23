# Moonveil project state

- **Current phase:** Phase 7/8 timeline export and continuity review
- **Completed:** Phase 1 audit and licensing; Phase 2/2.5 durable domain/API/FakeProvider; Phase 3A provider connections, SecretStore, Ark adapter, safe downloader, media-probe boundary, costs and confirmation.
- **In progress:** Timeline/editor and continuity-review UI integration.
- **Latest completed:** Durable FFmpeg export jobs now validate a timeline before queueing, invoke FFmpeg without a shell, validate output through `ffprobe`, and persist each successful output as a new AssetVersion. Advisory continuity checks now produce immutable review artifacts and can be acknowledged without changing Shot selections. The declarative Skill Registry now loads all eight domains and lets Director plans record only authorized tools and required capabilities.
- **Database runtime:** SQLite remains default; PostgreSQL and MySQL 8 (`mysql+pymysql`) are now documented, dependency-backed and URL-validated. Neither external server has been connected in this workspace.
- **Next task:** Complete `backend/app/application/director.py` with durable state transitions, cancellation/retry and tool-result review, then surface the existing Director history in the Studio UI.
- **Latest verification:** 2026-07-23 backend full suite: 85 passed, 2 skipped, 1 Starlette TestClient deprecation warning; Ruff passed. OpenAPI types were regenerated, and frontend TypeScript plus Vite production build passed. No live provider call occurred.
- **Alembic head:** `0013_continuity_reports`; migration chain was verified on a clean SQLite database on 2026-07-23. The existing development database could not be migrated in this session because it is read-only.
- **Tests:** 89 passed, 2 intentionally skipped runtime/live checks.
- **Unresolved issues:** no live Ark credentials/configuration; PostgreSQL compose has not been run; the installed LGPL FFmpeg lacks `libx264`, so MP4/H.264 export needs a compatible encoder runtime.
- **External blockers:** none for current non-live work.
- **Last updated:** 2026-07-23
