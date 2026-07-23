# ADR 0005: OpenAPI is the frontend contract

**Decision:** FastAPI OpenAPI is exported and fed to `openapi-typescript`.

**Reason:** generated types prevent a separately maintained client model from
drifting away from the REST contract.
