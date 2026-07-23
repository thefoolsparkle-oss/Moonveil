# Secret store

The `SecretStore` interface supports an in-memory implementation for tests, a read-only environment implementation for deployed services, and the operating-system keyring implementation for local Windows development. The keyring adapter has no file or plaintext fallback.

Database rows contain only opaque references such as `moonveil/provider-connection/<uuid>`. HTTP responses, OpenAPI read models, structured logs and generated client snapshots do not return a credential. Environment mode accepts a reference such as `env://ARK_API_KEY`; it cannot be written through the API.
