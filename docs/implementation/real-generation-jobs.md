# Real generation jobs

Generation inputs are persisted as prompt and local asset-version IDs. Browser clients never send data URLs or provider credentials. The runner resolves referenced bytes only on the backend; Base64, where a provider needs it, exists only in the transient outbound request.

For a real model, `POST /generation-estimates` creates a ten-minute signed confirmation token. `POST /generation-jobs` must supply that token. The job records the price snapshot and either a known estimate or `unknown`; unknown is never represented as zero. Task IDs, provider request IDs, provider status and last poll time are durable.

Automatic recovery requeues legacy fake work and the real adapter polls saved remote task IDs. A remote cancellation failure is retained as `cancel_pending` rather than causing a second submission.
