# Phase 2 implementation plan

## Scope

Build Moonveil's clean-room, persistence-first core and a testable fake-media
vertical slice. The slice creates a project and creative entities, uploads a
reference image, creates a durable generation job, runs it through a local Fake
Provider, writes immutable asset versions and lineage, and survives a process
restart because all business state is database-backed.

## Planned structure and files

```text
backend/
  app/
    domain/              # entities, enums, state-machine rules
    application/         # use cases and job orchestration
    infrastructure/      # SQLAlchemy repositories, storage, fake provider
    api/                 # FastAPI routers and response/request schemas
    main.py              # composition root only
  alembic/               # formal schema migrations
  tests/                 # unit, API and end-to-end integration tests
frontend/
  src/api/generated.ts   # OpenAPI-generated API types
  package.json           # OpenAPI and type-check scripts
  src/                   # small developer UI; API calls only
docs/implementation/
docs/api/
docs/testing/
docs/decisions/
```

## Database tables

`projects`, `characters`, `character_looks`, `scenes`, `props`, `shots`,
`assets`, `asset_versions`, `asset_relations`, `provider_definitions`,
`model_definitions`, `generation_jobs`, `generation_results`, and
`cost_records`. The initial migration will add foreign keys, controlled enum
values, unique version/idempotency constraints and indexes for project, shot,
asset, job status, provider task ID, idempotency key and creation time.

## API surface

Implement the specified health/readiness, project, entity, shot, asset,
provider/model, generation-job and project-cost endpoints. Responses use Pydantic
schemas; ORM objects never escape route handlers. OpenAPI is emitted by FastAPI
and used to generate the TypeScript client types.

## Tests

- Unit: job transitions, version sequencing, relation validation, catalog
  capability validation, Fake Provider validation/costs and storage checksum.
- Integration/API: creation workflow, upload, image generation, video
  generation from the new image, idempotency, cancellation, retry and recovery.
- Tooling: migration from a clean SQLite database, Python lint/type-oriented
  checks where configured, and TypeScript type checking after generation.

## Major risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Real provider coupling or secret leakage | only a server-side FakeProvider, no network client or provider secret fields |
| In-memory job loss | database-backed job repository; startup reconciliation requeues recoverable work |
| Asset overwrite | immutable `AssetVersion`, uniqueness on `(asset_id, version_number)` and append-only service |
| Cross-project relation or job references | application-level ownership validation plus foreign keys |
| Frontend/backend contract drift | generated `frontend/src/api/generated.ts` from `/openapi.json` |

## Explicitly deferred

No infinite canvas, full timeline, real provider, production Director Agent,
multi-user authorization, complete Skill catalog, or remote object store is
implemented in this phase.
