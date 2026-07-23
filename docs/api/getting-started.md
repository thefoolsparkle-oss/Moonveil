# API getting started

After migration, start the API and open `/docs` for the generated OpenAPI UI.
`GET /health` proves process liveness and `GET /ready` proves database access.

The main resources are projects, characters/looks, scenes, props, shots,
assets/versions/relations, providers/models, generation jobs and project cost
records. Models are capability-filtered (`/models?capability=text_to_image`),
not brand pages. Pass a stable `idempotency_key` to `POST /generation-jobs`;
repeating it returns the original job.

List endpoints for projects, assets, shots, jobs and costs accept `limit`
(1–100, default 50) and `offset` (zero or greater) with stable secondary ID
sorting. Reusing an idempotency key with different normalized request content
returns `409 CONFLICT`. Business errors use a stable envelope with an error
code, message, details and request ID; schema validation remains `422`.

Frontend types are generated from the backend contract:

```powershell
python backend/scripts/export_openapi.py
cd frontend
node_modules/.bin/openapi-typescript.cmd ../backend/openapi.json -o src/api/generated.ts
node_modules/.bin/tsc.cmd --noEmit
```

The checked-in GitHub workflow regenerates both `backend/openapi.json` and the
typed client, then fails if either generated artifact is stale.
# Phase 3A provider safety

The default catalog contains only the fake provider. Configure a provider connection and model only for a deliberate real integration; obtain a cost estimate and confirmation token before a real job. See [provider setup](provider-setup.md).
