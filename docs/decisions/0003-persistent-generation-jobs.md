# ADR 0003: Persisted generation jobs

**Decision:** Jobs live in the database and are consumed by a replaceable
polling runner.

**Reason:** this survives UI refresh and process restart without prematurely
introducing Redis/Celery. A future worker queue keeps the same job port.
