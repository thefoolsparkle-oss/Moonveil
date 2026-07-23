# ADR 0006: Database-enforced reliability guards

## Decision

Phase 2.5 keeps SQLite for local development but adds database-backed guards:
an atomic `Asset.next_version_number` increment, a unique job idempotency key
plus request fingerprint, a compare-and-set queued-job claim, unique semantic
asset relations, one default look per character, bounded job progress, and
decimal cost columns.

## Consequences

Two local workers cannot both successfully claim the same queued row, and
concurrent version writes receive distinct numbers. SQLite still serializes
writes more aggressively than PostgreSQL; a future PostgreSQL worker should
use `FOR UPDATE SKIP LOCKED` (or an equivalent queue claim) while preserving
the same invariants.

## Migration rule

`0001_initial_core` is now an explicit historical schema snapshot. It no
longer imports live ORM metadata. `0002_reliability_hardening` upgrades existing
Phase 2 databases and is tested through upgrade, downgrade and re-upgrade.
