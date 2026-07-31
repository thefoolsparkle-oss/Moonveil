# Next action

- **Current point:** v1 local work is closed: Director runs have durable transitions, review, cancellation and retry; audio/TTS, timeline editing, portable backup/import and H.264 Timeline export are available.
- **Last verification:** Backend suite from `backend/`: 92 passed, 4 explicitly skipped. Ruff passed using a writable external cache. OpenAPI types were regenerated; TypeScript and Vite production build passed. A real local FFmpeg Timeline export produced an `h264` MP4 and ffprobe validated it.
- **Next external work:** Configure a bounded Ark connection and run `backend/tests/live/test_ark_live.py` only with its explicit environment guards. Then run the Compose application profile once Docker Desktop is available.
- **Known external risks:** No Ark credential/model/budget has been supplied, so no paid provider request has been sent. Docker CLI is not installed in this workspace, so PostgreSQL/MySQL and container runtime smoke tests remain unexecuted.
