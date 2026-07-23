# Database schema

The Alembic revision `0001_initial_core` creates: `projects`, `characters`,
`character_looks`, `scenes`, `props`, `shots`, `assets`, `asset_versions`,
`asset_relations`, `provider_definitions`, `model_definitions`,
`generation_jobs`, `generation_results`, and `cost_records`. It is an explicit
historical schema snapshot, not a call to live ORM metadata. Revision
`0002_reliability_hardening` adds atomic asset-version allocation, request
fingerprints, one-default-look and semantic-relation uniqueness guards, bounded
job progress, and decimal cost storage.

Foreign keys retain project ownership. Important constraints are unique
`(project_id, sequence_number)` for shots, `(asset_id, version_number)` for
immutable versions, one generation result/cost record per job, and globally
unique idempotency and provider task IDs. Indexes cover project, shot, asset,
job status, provider task ID, idempotency key and creation time.

The migration chain is reversible with `alembic downgrade base`. Later schema
changes must have their own explicit Alembic revision rather than calling
`create_all` at runtime.
