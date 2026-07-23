# Phase 2.5 verification record

## Scope

This phase verifies the existing clean-room persistence core. It adds no real
provider, canvas, timeline, Director Agent, Skill system or source imported
from an audited repository.

## Test matrix

The automated suite is organized under `backend/tests/unit/`,
`integration/`, `api/` and `e2e/`; every test has its own temporary SQLite
database and storage directory. The named end-to-end acceptance tests are
`test_full_fake_production_flow` and
`test_job_recovery_after_application_restart`.

| Acceptance area | Representative tests |
| --- | --- |
| Migration, rollback and seed idempotency | `test_empty_database_upgrade_is_idempotent_and_reversible` |
| Legal and illegal job transitions | `test_all_required_legal_job_transitions`, `test_required_illegal_job_transitions_are_rejected` |
| Version immutability and concurrent numbering | `test_asset_versions_are_append_only_and_use_distinct_files`, `test_concurrent_asset_versions_receive_distinct_numbers` |
| Relation scope and semantics | `test_relations_are_project_scoped_semantic_and_idempotent` |
| Job request and worker concurrency | `test_concurrent_idempotency_key_is_enforced_by_database`, `test_competing_workers_only_create_one_result_and_cost` |
| Fake-provider success/failure | `test_full_fake_production_flow`, `test_fake_provider_failure_creates_no_result_or_cost` |
| API contracts, pagination and errors | `test_health_ready_and_validation_error_envelope`, `test_project_pagination_not_found_and_stable_business_errors` |
| File security and secret exposure | `test_upload_validates_signature_size_and_hides_absolute_paths`, `test_storage_rejects_uri_escape_attempts`, `test_openapi_and_frontend_contract_contain_no_provider_secret_fields` |
| Restart recovery | `test_job_recovery_after_application_restart` |

The parameterized state-machine and storage tests expand into individual
pytest scenarios; the final command output is the authoritative count.

## Executed verification result

On 2026-07-22, the following Windows command completed with exit code `0`:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\verify-phase-2.ps1 -Python <workspace-python>
```

It ran Ruff, Python compilation, Alembic upgrade, the backend suite, OpenAPI
export, TypeScript type checking and Vite production build. Pytest reported
`60 passed, 0 failed, 0 skipped, 1 warning` in the final verification run. The warning is
Starlette's upstream `TestClient` deprecation notice for its current httpx
integration, not an application warning. The layer counts are: Unit 39,
Integration 10, API 9 and E2E 2. Parameterized tests account for 30 explicit
state-machine and storage scenarios.

## Verified outcomes

- Empty database migration, repeated upgrade, downgrade to base and re-upgrade
  run through Alembic in an isolated database.
- Seeding retains one Fake Provider and two stable Fake Model IDs.
- Asset versions use an atomic counter plus a unique constraint; concurrent
  writes produce unique version numbers.
- Reusing an idempotency key with different request content returns a conflict;
  the database unique key protects concurrent submissions.
- Queued-job claiming is compare-and-set. A competing local worker cannot
  create a second result or CostRecord.
- Restart recovery uses a second application instance over the same SQLite and
  storage paths, then verifies exactly one result, version and cost record.
- Storage validates supported signatures, emits logical `local://` URIs and
  prevents URI traversal outside the storage root.
- OpenAPI generation, generated frontend types and the Vite build are verified
  by the Windows script and CI workflow.

## Findings and repairs

1. The original migration imported live ORM metadata. It was replaced with an
   explicit historical snapshot; `0002_reliability_hardening` upgrades prior
   Phase 2 databases.
2. SQLite foreign keys were declared but not enforced. Connection setup now
   enables `PRAGMA foreign_keys=ON`; seed order was corrected accordingly.
3. Job idempotency previously reused a key even for changed content. A stable
   request fingerprint now rejects that ambiguity.
4. Job claim and AssetVersion allocation had concurrency windows. Compare-and-
   set job claims and an atomic asset counter now guard both paths.
   A cancellation re-check after provider submission prevents an in-flight
   Fake Provider from writing a result after cancellation wins.
5. Uploads trusted the MIME header. Supported image/video signatures and a
   10 MiB upload limit are now enforced.
6. Errors were inconsistent FastAPI details. API errors now use a stable,
   request-correlated envelope and are described in OpenAPI.

## Deferred risks before Phase 3

- SQLite serializes writes more heavily than PostgreSQL; the same invariants
  should use `FOR UPDATE SKIP LOCKED` or equivalent when the production queue
  moves to PostgreSQL.
- Local signature checks are intentionally not a malware scanner or full media
  decoder. Production object storage needs virus scanning and content analysis.
- JSON body size limiting is not yet installed at the ASGI boundary; Phase 3A
  should set an ingress/body limit before any public deployment.
- `belongs_to_shot` is deliberately rejected as an AssetVersion relation until
  an explicit asset-to-shot association is introduced.
