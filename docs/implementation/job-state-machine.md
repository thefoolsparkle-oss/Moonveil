# Persistent generation-job state machine

`GenerationJob` is a database record, never an in-memory queue entry. Allowed
states are `draft`, `queued`, `submitting`, `submitted`, `running`, `succeeded`,
`failed`, `cancelled`, `recovering`, and `expired`.

The transition guard accepts `draft→queued`, normal submission and completion
transitions, `queued/submitting/submitted/running→cancelled`, `failed→queued`,
and `submitted/running→recovering`. Illegal transitions yield a stable `400`
business-rule response without changing the persisted state. Retry clears the
provider ID/error/progress and returns the existing job to `queued`; it does
not create a second job.

`JobRunner.recover()` is called at application startup. It finds persisted
non-terminal submitted/running/recovering jobs, marks them recovering, then
requeues them. Recovery is bounded by the tracked attempt count; after three
attempts the job fails with `recovery_attempts_exhausted`. A compare-and-set
claim lets only one local worker move a queued job to `submitting`.
# Phase 3A update

For real asynchronous work, `submitting -> submitted -> running` stores the remote task ID before polling. Restarts poll that ID rather than submit again. `cancel_pending` is an error code retained on a locally requested cancellation whose remote forwarding needs a retry.
