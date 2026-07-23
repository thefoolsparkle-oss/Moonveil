# Source map

## Audit snapshot

All paths are relative to the ignored local shallow-clone directory
`.audit-sources/` captured on 2026-07-19. They are evidence locations, not
imports. The target has no external source mapping yet.

## Audited revisions

| Local audit name | Shallow-clone HEAD |
| --- | --- |
| bigbanana | `4a61f6c91964819ed2d4e46911c399811c5545d7` |
| generative-media-skills | `90cd35da52c80c9acc7463c29f51d9f5cd0107af` |
| jellyfish | `a9678194ddf2d9be3ccbe78d4287d87d5089e123` |
| ltx-desktop | `827b9d8402280d0d0ef4b116f0bf66b6425286ab` |
| lumenx | `743683387384fb1d9fff72038933e7249d416076` |
| opencanvas | `5d21e266000c8aaab117cb5a4e3c94cd475344f9` |
| opencut | `5e0696bc9b921dcbaf2f42bdf3e96891a30c1e9e` |
| open-generative-ai | `92e82c249749d17fee6ae272415ea0ed8c99115a` |
| openreel-video | `5711925046478cb77b04a976b755a9b2bcfc7dbe` |
| penshot | `6b3112966ec2dd4eb63099a9c47ac1fe30a8e8d1` |
| spite | `2afdb0f151f323d78148b316254aabe608868580` |
| toonflow | `bc61ec7a1b5df31293b286981a5f4ad4635464ee` |
| twitcanva | `9705b26411710d688d68e0ae93169961c13ce90a` |
| vibeframe | `7da2085c760986f11375adf19ac92807504d58c9` |
| vibe-workflow | `4fed75125da0c9bb9d94ad18f0b7746ed6531a9f` |

| Candidate | Primary evidence | Intended knowledge/use boundary | License conclusion |
| --- | --- | --- | --- |
| LumenX | `lumenx/src/apps/comic_gen/pipeline.py`; `lumenx/config/model_catalog/schema/model-catalog.schema.json` | production workflow, catalog schema, providers, audio/export | MIT; narrow reviewed reuse only |
| Jellyfish | `jellyfish/backend/app/core/task_manager/*`; `backend/app/api/v1/routes/studio/*` | domain/task API patterns | Apache-2.0; adapt modules |
| TwitCanva | `twitcanva/src/components/canvas/*`; `server/agent/*` | canvas semantics/agent interaction | Apache-2.0; adapt/reimplement |
| SPITE | `spite/components/canvas/*`; `hooks/use-canvas-auto-save.ts` | canvas/job/cost product ideas | AGPL; reimplement only |
| OpenCanvas | `opencanvas/src/components/workflow-editor/{index,node-library,import-dialog,export-dialog}.tsx` | standalone node-editor patterns | MIT; adapt after decoupling Electron |
| Vibe-Workflow | `vibe-workflow/server/app/{routers,utils}/*` | inspect only; expected package absent | MIT; no selected reuse |
| Toonflow | `toonflow/src/{agents,utils/agent,routes/production,routes/setting}`; `README.md:677-700` | agent/memory/skills product ideas | terms ambiguous/restrictive; reimplement only |
| PenShot | `penshot/src/penshot/neopen/{planner,task,knowledge,agent,prompts}` | script/shot/continuity service patterns | MIT; adapt tested library concepts |
| Open Generative AI | `open-generative-ai/packages/studio/src/models.js`; `src/lib/muapi.js` | model metadata/form ideas only | MIT; reject browser client |
| Generative Media Skills | `generative-media-skills/core/*/SKILL.md`; `library/**/SKILL.md` | provider-neutral prompt/template inspiration | MIT; adapt, remove MuAPI coupling |
| LTX Desktop | `ltx-desktop/frontend/views/editor/{VideoEditorTimeline*,useTimelineDrag,useTimelineXmlExport}.ts*` | timeline UX/drag/export ideas | Apache-2.0; adapt |
| OpenReel Video | `openreel-video/packages/core/src/{timeline,export}`; `apps/web/src/components/editor/timeline/*` | timeline core, export tests | MIT; adapt a small subset |
| OpenCut | `opencut/apps/web/src/routes/index.tsx` | no editor code found | MIT; reject current revision |
| OpenVideo | unavailable | none | unknown; reject |
| Vibeframe | `vibeframe/packages/core/src/{timeline,export}`; `apps/web/components/timeline/*` | compact timeline types and FFmpeg gate | MIT; adapt |
| BigBanana | `bigbanana/LICENSE` | product taxonomy/reference only | non-commercial source-available; reimplement only |

## Source-map rule

The initial target will use clean-room implementations for the cross-cutting
core. If a future change copies or modifies a permissively licensed file, add a
file-level entry here before merge, then reproduce the required notice.
