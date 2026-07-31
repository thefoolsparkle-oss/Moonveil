# Moonveil project state

- **Current phase:** v1 local implementation complete; external deployment/provider gates remain.
- **Completed:** Durable domain/API/FakeProvider; configurable provider security boundary; Canvas; governed Skills and the Director state machine; scripts, assets, Studio, continuity review; TTS/audio Timeline; FFmpeg export; portable backup/import; Dockerfile and Compose profiles.
- **Director:** Runs transition through `planning`, `awaiting_confirmation`, `executing`, `reviewing`, and terminal states. Cancellation propagates to eligible jobs, retry creates a linked new run, and review records GenerationJob outcomes as AgentStep/ToolCall evidence.
- **Audio/editing:** Fake TTS yields WAV assets, the UI offers an audio preview, and Timeline audio/video track source types are enforced server-side.
- **Backup:** Download/import creates a ZIP with authoring data, referenced media and Timeline state. Restore always creates a new project and deliberately excludes credentials, connection configuration and transient jobs.
- **Runtime:** SQLite is default. PostgreSQL and MySQL 8 (`mysql+pymysql`) are documented and URL-validated but have not been connected locally. Gyan Full FFmpeg 8.1.2 is resolved by `scripts/start_local_server.ps1`; real local Timeline export was run and ffprobe reported H.264.
- **Latest verification:** 2026-07-23 backend suite from `backend/`: 92 passed, 4 explicit skips; Ruff passed. OpenAPI/client types were regenerated, TypeScript typecheck and Vite production build passed. Two real local FFmpeg runtime tests passed.
- **External blockers:** Ark live execution requires an approved credential, model and cost budget. Docker CLI is unavailable, so Compose and external database runtime smoke tests are deferred.
- **Last updated:** 2026-07-23
