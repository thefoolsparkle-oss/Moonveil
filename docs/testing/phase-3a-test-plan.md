# Phase 3A test plan

Normal tests use `httpx.MockTransport`, the fake provider and `InMemorySecretStore`; they make no paid or internet calls. Coverage includes Ark image payload parsing, async video task polling without resubmission, connection credential write-only behavior, loopback output rejection, missing `ffprobe` reporting, migrations and prior Phase 2.5 flows.

Live tests are skipped unless all of `MOONVEIL_RUN_LIVE_PROVIDER_TESTS=true`, `MOONVEIL_ENABLE_REAL_PROVIDERS=true`, a configured secret reference and a positive `MOONVEIL_LIVE_TEST_MAX_COST` are present. A live test must declare its estimated upper bound before submission and must never print the credential.
