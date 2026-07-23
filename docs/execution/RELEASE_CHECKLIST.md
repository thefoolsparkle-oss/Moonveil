# Moonveil v1.0 release checklist

Legend: `[x]` complete, `[-]` partial/in progress, `[ ]` pending, `[E]` external/manual.

## Core and provider foundation

- [x] Domain entities, versioned assets, lineage, jobs and FakeProvider
- [x] SQLite migrations, OpenAPI client, error envelope and security limits
- [x] Provider connections, secret references, cost confirmation and recovery
- [-] FFmpeg media-probe runtime (installed; alias verification pending)
- [E] Live Ark verification with approved credential/budget
- [-] PostgreSQL runtime smoke test

## Product phases

- [x] Creative Canvas persistence, semantic validation, snapshots, isolation, frontend and context protocol
- [-] Director Agent and Skill registry (eight-domain declarative registry and authorized plan metadata complete; Agent execution/review state machine remains)
- [-] Production Studio and prompt versions
- [-] Capability-first router plus mock-verified OpenAI-compatible and ComfyUI adapters
- [-] Audio, Timeline and validated export (timeline export contract, offline runner tests and output validation complete; H.264 runtime verification remains external)
- [-] Continuity reports and review workflow (durable advisory reports and acknowledgement API complete; Studio UI remains pending)
- [ ] Backup/import, deployment and product UX
- [ ] Full v1.0 E2E suite, demo project and release documentation

## Quality gates

- [x] Offline baseline verification
- [ ] Unified `verify-all.ps1`
- [ ] Full security scan and all v1.0 E2E scenarios
- [ ] Docker deployment verification
