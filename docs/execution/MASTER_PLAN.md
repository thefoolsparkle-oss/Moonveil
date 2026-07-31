# Moonveil v1.0 master plan

Moonveil is a local-first, single-user, web-first AI audiovisual production platform. Its Canvas, Production Studio and Timeline share one domain core, asset/version system, task system and provider gateway.

| Phase | Outcome | Completion signal |
| --- | --- | --- |
| 1–2.5 | Audited foundation, durable domain, fake generation | Complete |
| 3A | Secure configurable provider foundation | Complete; live verification remains external |
| 3B | Creative Canvas MVP and Context Protocol | Complete |
| 4 | Director Agent and governed Skills | Complete |
| 5 | Production Studio, scripts, prompts and shots | Complete |
| 6 | Provider expansion and capability router | Complete with offline/mock verification |
| 7 | Audio, timeline and FFmpeg export | Complete locally; H.264 Timeline export verified |
| 8 | Continuity and quality reports | Complete |
| 9 | Product polish, backup and deployment | Local implementation complete; Docker runtime test external |
| 10 | Full E2E hardening and v1.0 release | Offline E2E complete; live/deployment gates external |

## Delivery rules

- Do not access or reuse code from unrelated projects.
- Preserve completed foundation contracts unless a migration/ADR justifies a compatible change.
- Normal verification is offline and cost-free; live providers need an explicit flag, credential and cost ceiling.
- Every implemented scope has tests, docs and a state-file update.
- External credentials, domains and paid activity never block unrelated work.
