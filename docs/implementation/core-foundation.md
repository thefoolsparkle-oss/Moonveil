# Core foundation

Moonveil Phase 2 is a clean-room FastAPI application with explicit `domain`,
`application`, `infrastructure` and `api` boundaries under `backend/app/`.
Routes validate and serialize only; `application/services.py` orchestrates use
cases, and `infrastructure/` owns SQLAlchemy, LocalStorage and FakeProvider.

Run locally from `backend/`:

```powershell
$env:PYTHONPATH='.'
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

The development server uses SQLite by default. Production/database deployments
set `MOONVEIL_DATABASE_URL`; the domain and services do not depend on SQLite.
No real provider, secret or third-party product code is present.

The local runtime emits JSON structured events. HTTP events carry a request ID
(accepting `X-Request-ID` when supplied); generation events add project, job,
provider, model, capability and normalized error fields.
