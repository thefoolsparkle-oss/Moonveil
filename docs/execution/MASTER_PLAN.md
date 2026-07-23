# Moonveil v1.0 master plan

Moonveil is a local-first, single-user, web-first AI audiovisual production platform. Its Canvas, Production Studio and Timeline share one domain core, asset/version system, task system and provider gateway.

| Phase | Outcome | Completion signal |
| --- | --- | --- |
| 1–2.5 | Audited foundation, durable domain, fake generation | Complete |
| 3A | Secure configurable provider foundation | Complete; live verification remains external |
| 3A closure | FFmpeg runtime, PostgreSQL runtime check, live gate | In progress |
| 3B | Creative Canvas MVP and Context Protocol | Pending |
| 4 | Director Agent and governed Skills | Pending |
| 5 | Production Studio, scripts, prompts and shots | Pending |
| 6 | Provider expansion and capability router | Pending |
| 7 | Audio, timeline and FFmpeg export | In progress — Timeline export jobs and offline validation are complete; H.264 runtime and Studio controls remain |
| 8 | Continuity and quality reports | In progress — advisory review artifacts are complete; Studio review controls remain |
| 9 | Product polish, backup and deployment | Pending |
| 10 | Full E2E hardening and v1.0 release | Pending |

## Delivery rules

- Do not access or reuse code from unrelated projects.
- Preserve all completed foundation contracts unless a migration/ADR justifies a compatible change.
- Normal verification is offline and cost-free; live providers need an explicit flag, credential and cost ceiling.
- Every implemented scope has tests, docs and a state-file update.
- External credentials, domains and paid activity never block unrelated work.

## v1.0 acceptance map

The release checklist tracks the 80 requested acceptance points by product area: core assets, Canvas, Director/Skills, Production Studio, Providers, Audio/Timeline/Export, Continuity, runtime reliability and security/release material.
