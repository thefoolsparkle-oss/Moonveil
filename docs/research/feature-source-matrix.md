# Feature-source matrix

`Implemented` means source code was inspected, not merely described in a
README. Adoption values are intentionally restricted to the four allowed
values. “Direct” does not authorize an import by itself: a future change still
needs a file-level license and dependency review.

| Feature | Candidate project(s) | Implemented | Evidence paths | Completeness | Extractable | Dependencies | License | Adoption |
| -- | -- | --: | -- | --: | --: | -- | -- | -- |
| Domain model: project/chapter/entity/shot | Jellyfish; LumenX | yes | `jellyfish/backend/app/api/v1/routes/studio/{projects,chapters}.py`; `lumenx/src/apps/comic_gen/models.py` | high | partial | FastAPI/ORM; LumenX app state | Apache-2.0; MIT | adapt-and-reuse |
| Asset consistency and shot links | Jellyfish; LumenX | yes | `jellyfish/.../shot_character_links.py`; `lumenx/.../pipeline.py` | high | partial | service/ORM | Apache-2.0; MIT | adapt-and-reuse |
| Script parsing and shot duration | PenShot; Jellyfish | yes | `penshot/src/penshot/neopen/{planner,agent,tools}`; Jellyfish script task services | medium-high | partial | Python LLM stack | MIT; Apache-2.0 | adapt-and-reuse |
| Production workflow | LumenX | yes | `lumenx/src/apps/comic_gen/pipeline.py`, `frontend/src/components/modules/*` | high | low | monolithic Python/React app | MIT | reference-and-reimplement |
| Free canvas | TwitCanva; SPITE; OpenCanvas | yes | `twitcanva/src/components/canvas/*`; `spite/components/canvas/*`; `opencanvas/src/components/workflow-editor/index.tsx` | high | partial | React Flow / Electron | Apache-2.0; AGPL-3.0; MIT | adapt-and-reuse |
| Canvas semantic scene/shot model | SPITE; Toonflow | yes | `spite/components/canvas/scene-timeline.tsx`; `toonflow/src/routes/production/{getFlowData,saveFlowData}.ts` | medium | low | product-specific stores | AGPL-3.0; restricted terms | reference-and-reimplement |
| Canvas-aware agent | TwitCanva; Toonflow | yes | `twitcanva/server/agent/{graph,tools}`; `toonflow/src/agents/*` | medium | low | LangGraph / app-specific agents | Apache-2.0; restricted terms | reference-and-reimplement |
| Workflow import/export | OpenCanvas; TwitCanva | yes | `opencanvas/.../{import-dialog,export-dialog}.tsx`; `twitcanva/src/hooks/useWorkflow.ts` | medium | partial | Electron / app API | MIT; Apache-2.0 | adapt-and-reuse |
| Node registry | OpenCanvas | yes | `opencanvas/.../node-library.tsx`, `nodes/models/*` | medium | partial | React/Electron | MIT | adapt-and-reuse |
| Model catalog | LumenX; Open Generative AI | yes | `lumenx/config/model_catalog/{schema,families}`; `open-generative-ai/packages/studio/src/models.js` | high; medium | high; partial | YAML/schema; MuAPI forms | MIT; MIT | adapt-and-reuse |
| Provider adapter | LumenX; Jellyfish | yes | `lumenx/src/models/{base,factory,*}.py`; `jellyfish/backend/app/core/contracts/provider.py` | medium | partial | provider SDKs | MIT; Apache-2.0 | reference-and-reimplement |
| Image/video/audio/lip-sync studio UI | Open Generative AI; LumenX | yes | `open-generative-ai/src/components/*Studio.js`; LumenX playground/modules | medium | low | browser MuAPI client / app state | MIT; MIT | reference-and-reimplement |
| Prompt templates/history | LumenX; Jellyfish; PenShot | yes | LumenX playground prompt components; Jellyfish prompt routes; PenShot prompt manager | medium | partial | service/store | MIT; Apache-2.0; MIT | adapt-and-reuse |
| Durable async job and cancellation | Jellyfish; PenShot | yes | `jellyfish/.../core/task_manager/*`; `penshot/.../task/*` | high; medium | high; partial | DB/worker | Apache-2.0; MIT | adapt-and-reuse |
| Job recovery/cost guardrails | SPITE; LumenX | partial | `spite/components/canvas/jobs-panel.tsx`, `lib/fal-cost.ts`; LumenX task recovery | medium | low | fal.ai / app state | AGPL-3.0; MIT | reference-and-reimplement |
| TTS and composition | LumenX | yes | `lumenx/src/audio/tts.py`; `src/apps/comic_gen/{audio,export}.py` | medium | partial | model SDK/FFmpeg | MIT | adapt-and-reuse |
| Skill structure and media scripts | Generative Media Skills; Toonflow | yes | `generative-media-skills/{core,library}/**/SKILL.md`; `toonflow/data/skills/*` | medium | high; partial | MuAPI scripts / product config | MIT; restrictive terms | adapt-and-reuse |
| Continuity checking | PenShot; LumenX | yes | `penshot/tests/test_continuity_guardian.py`, continuity modules; LumenX consistency UI | medium | partial | LLM / app state | MIT; MIT | adapt-and-reuse |
| Timeline UI and drag | LTX Desktop; OpenReel; Vibeframe | yes | `ltx-desktop/frontend/views/editor/*`; `openreel-video/apps/web/src/components/editor/timeline/*`; `vibeframe/apps/web/components/timeline/*` | high | partial | React/core stores | Apache-2.0; MIT; MIT | adapt-and-reuse |
| Timeline domain types/store | Vibeframe; OpenReel | yes | `vibeframe/packages/core/src/timeline/{types,store}.ts`; `openreel-video/packages/core/src/{types,timeline}` | medium-high | high; partial | TypeScript core | MIT; MIT | adapt-and-reuse |
| FFmpeg export/progress | LumenX; OpenReel; Vibeframe | yes | `lumenx/.../export.py`; `openreel-video/packages/core/src/export/*`; `vibeframe/packages/cli/src/commands/_shared/ffmpeg-gate.ts` | medium-high | partial | FFmpeg/worker | MIT | adapt-and-reuse |
| OpenCut timeline | OpenCut | no | only route/UI scaffold inspected | low | n/a | Bun/Rust/web scaffold | MIT | reject |
| OpenVideo timeline | OpenVideo | unverified | clone failed: repo not found/inaccessible | unknown | unknown | unknown | unknown | reject |
| BigBanana product flow | BigBanana | reference only | `bigbanana/LICENSE` establishes source-available/non-commercial status | unknown | no | unknown | proprietary-style | reference-and-reimplement |
