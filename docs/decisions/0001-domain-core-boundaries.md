# ADR 0001: Domain core boundaries

**Decision:** Use Domain → Application → Infrastructure → API boundaries.

**Reason:** project/asset/job rules need to be shared by future Studio, Canvas,
Agent and Timeline clients without copying data structures into UI routes.
