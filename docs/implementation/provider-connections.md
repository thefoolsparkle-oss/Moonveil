# Provider connections

`ProviderDefinition` describes an adapter type; `ProviderConnection` is a named deployment configuration. A connection stores base URL, region, non-secret configuration, status and a `secret_ref` only. It never stores an API token.

Use `POST /provider-connections`, then `POST /provider-connections/{id}/credential`, and finally the offline `/test` endpoint. The response never includes the submitted credential. Connections are mutable through PATCH and models reference them by ID.

`MOONVEIL_ENABLE_REAL_PROVIDERS=false` is the default. The test endpoint is intentionally offline, so it cannot create a billable generation.
