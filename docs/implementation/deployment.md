# Container deployment

Moonveil's API image applies Alembic migrations before starting Uvicorn. It
does not enable real providers by default and does not embed credentials.

For a local container with durable SQLite data:

```powershell
docker compose --profile app up --build app
```

For MySQL 8, first configure `MOONVEIL_DATABASE_URL` in your shell or a local
ignored `.env`, then start both services:

```powershell
$env:MOONVEIL_DATABASE_URL = 'mysql+pymysql://moonveil:password@mysql:3306/moonveil?charset=utf8mb4'
docker compose --profile mysql --profile app up --build mysql app
```

PostgreSQL follows the same pattern with the `postgres` profile and a
`postgresql+psycopg://...@postgres:5432/moonveil` URL. Keep all passwords,
provider credentials and confirmation signing keys out of version control.

The image does not package FFmpeg. For production Timeline exports, provide a
compatible `ffmpeg`/`ffprobe` runtime in the image or mount it and set
`MOONVEIL_FFMPEG_PATH` and `MOONVEIL_FFPROBE_PATH` explicitly.

## Portable project backups

Use `GET /projects/{project_id}/backup` to download a project-scoped ZIP, then
use `POST /backups/import` with the ZIP as form field `file` to restore it as a
new project. The bundle includes authoring records, asset versions and their
media bytes, Canvas documents, scripts, and Timeline tracks/clips. It never
includes provider credentials, provider connections, or transient/live job
state. The web UI exposes the same download and restore controls.

## Windows one-click launcher

Double-click `Moonveil.exe` in the repository root to start the local API and
open `http://127.0.0.1:8000/ui/` in the default browser. The root URL redirects
there as well. Keep the executable next
to the `backend/` and `scripts/` folders; it is a launcher rather than a
standalone packaged server. Rebuild it after launcher changes with
`scripts/build_exe.ps1`.
