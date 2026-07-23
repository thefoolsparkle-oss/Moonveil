# Phase 3A implementation plan

## Objective

Add a configuration-driven, server-side Provider foundation while preserving
the Phase 2 Fake Provider and durable job/asset/lineage contracts. Standard
tests use mocked HTTP only. Ark is disabled unless explicit runtime flags and a
stored secret are present.

## Planned changes

| Area | Files / modules | Intent |
| --- | --- | --- |
| Schema | Alembic `0003`, SQLAlchemy models | ProviderConnection, secret references, catalog connection/model IDs, pricing, confirmation and provider-task audit fields. |
| Domain/application | provider protocols, request normalization, confirmation service, poll orchestration | Capability-first contracts with no FastAPI or Ark types. |
| Infrastructure | Ark HTTP adapter, SecretStore variants, secure downloader, MediaProbe, RemoteMediaStager interface | Server-only integration seams; no secret in a database row or job snapshot. |
| API | provider connection/model/estimate endpoints | One-time secret write; masked metadata only; stable error envelopes. |
| Frontend | internal provider/model settings and test controls | API-only controls; no secret read-back or provider SDK. |
| Runtime | Compose and database-runtime documentation | SQLite local mode and PostgreSQL deployment/worker-claim guidance. |
| Tests | unit/integration/api/e2e mock provider tests | No internet; explicit live marker remains skipped by default. |

## Ark safety strategy

The Ark base URL, provider model/endpoint ID, capability declaration, parameter
schema and pricing are connection/catalog configuration, never adapter
constants. The adapter uses `httpx` on the server. It receives a secret only
from SecretStore for a single request and redacts provider errors before they
reach logs or the API.

`MOONVEIL_ENABLE_REAL_PROVIDERS=false` is the default. A live smoke test also
requires `MOONVEIL_RUN_LIVE_PROVIDER_TESTS=true` and a positive configured
`MOONVEIL_LIVE_TEST_MAX_COST`; ordinary tests never call Ark.

## Cost strategy

Real jobs require a server-issued, short-lived confirmation token. Prices are
configuration snapshots, not remembered vendor values. Unknown pricing returns
`cost_estimate_status=unknown` and cannot be submitted without an explicit
unknown-cost policy reserved for live smoke tests.

## Explicit exclusions

No Creative Canvas, Production Studio, Timeline, Director Agent, full Skill
system, bulk execution, or unverified real image-to-video support. A
RemoteMediaStager interface is provided, but Ark image-to-video remains
disabled until a safe provider-compatible staging implementation is configured.
