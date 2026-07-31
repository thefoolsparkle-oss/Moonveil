# Moonveil v1.0 release checklist

Legend: `[x]` complete, `[-]` partial/in progress, `[ ]` pending, `[E]` external/manual.

## Core and provider foundation

- [x] Domain entities, versioned assets, lineage, jobs and FakeProvider
- [x] SQLite migrations, OpenAPI client, error envelope and security limits
- [x] Provider connections, secret references, cost confirmation and recovery
- [x] FFmpeg media-probe and real local H.264 export verification
- [E] Live Ark verification with approved credential/model/budget
- [E] PostgreSQL/MySQL runtime smoke test (Docker CLI unavailable)

## Product phases

- [x] Creative Canvas persistence, semantic validation, snapshots, isolation, frontend and context protocol
- [x] Director Agent and Skill registry, including state transitions, cancellation/retry and persisted review evidence
- [x] Production Studio, scripts, prompt versions and asset history
- [x] Capability-first router plus mock-verified OpenAI-compatible and ComfyUI adapters
- [x] Audio, Timeline, source-type validation, editing controls and H.264 export
- [x] Continuity reports, acknowledgement API and Studio review controls
- [x] Portable backup/import, container image, Compose application profile and product backup controls
- [x] Offline v1 E2E flow and release state documentation

## Quality gates

- [x] Offline baseline verification: 92 passed, 4 explicit skips
- [x] Ruff, OpenAPI generation, TypeScript typecheck and Vite production build
- [E] Docker deployment verification
- [E] Live-provider smoke test
