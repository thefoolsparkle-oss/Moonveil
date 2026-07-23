# ADR 0004: Server-side provider adapter port

**Decision:** Providers implement one server-side capability interface.

**Reason:** the frontend never sees provider secrets; validation, cost and
normalization remain consistent across Fake, official, aggregator and local
providers.
