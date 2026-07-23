# Target architecture

## Recommendation: option C with a unified core

Build a clean-room, modular core and deploy the canvas, production workflow,
and editor as independently deployable modules behind one API and one domain
model. This is **not** three disconnected applications: all modules share the
same project, asset, entity, model catalog, job and provenance services.

```text
Web client
 ├─ Production Studio ─┐
 ├─ Creative Canvas ───┼─ API/BFF ─ Domain API ─ PostgreSQL + object storage
 └─ Timeline/editor ───┘               │
                                   Job orchestrator ─ queue/worker
                                        │
                                  Provider adapters
```

## Module responsibilities

| Module | Owns | Must not own |
| --- | --- | --- |
| Domain API | aggregates, authorization, provenance, selected-version policy | browser layout and provider secrets |
| Asset service | upload, metadata, dedupe, variants, relations | shot-only business rules |
| Model/provider service | catalog, validation, request normalization, credentials, provider lifecycle | React page state |
| Job orchestrator | durable job lifecycle, retries, polling/webhooks, limits, cost gates | unpersisted UI task queues |
| Production Studio | story→asset→shot→keyframe→video working views | duplicate domain tables |
| Creative Canvas | node projection, semantic links, selection-to-Agent context | canonical asset/entity records |
| Timeline/editor | clips/tracks/preview/export requests | media generation authority |
| Director Agent | planning, references resolution, Skill selection, confirmation policy, tool calls | direct database mutation without audited tools |

## API and security boundaries

- UI calls only the API/BFF; it never invokes a model provider directly.
- Provider secrets are stored in server-side secret management and are not sent
  to the browser, persisted in canvas JSON, or logged in request snapshots.
- Every mutation has an actor, project authorization check, correlation ID and
  audit trail. Every provider operation is performed by a server-side adapter.
- Object storage uses short-lived scoped upload/download URLs; metadata and
  relationships remain in the database.

## Integration seams

Use commands/events rather than importing candidate applications: e.g.
`CreateGenerationJob`, `GenerationJobUpdated`, `AssetVersionCreated`,
`ShotVersionSelected`, and `ExportRequested`. The canvas subscribes to entity
changes to refresh projections; the timeline reacts to selection changes but
does not own the media.

## Options considered

| Option | Completeness | Integration risk | License risk | Decision |
| --- | --- | --- | --- | --- |
| A: blank monolith plus extracts | medium | medium initially, high later | low | viable but couples canvas/editor too early |
| B: use one permissive project as base | high initially | high due to data and security mismatch | medium | reject; no audited project is a clean foundation |
| C: independent modules behind unified core | high over phases | medium, explicit seams | low | **recommended** |
