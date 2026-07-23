# Repository audit

**Audit date:** 2026-07-19  
**Method:** each available candidate was shallow-cloned into the ignored local
directory `.audit-sources/`; implementation claims below are supported by
source files and, where present, tests. README claims alone were not treated as
evidence. No candidate code was imported into this repository.

## Verified implementation findings

| Candidate | Evidence inspected | What is genuinely implemented | Audit decision |
| --- | --- | --- | --- |
| `alibaba/lumenx` | `src/apps/comic_gen/pipeline.py`, `export.py`, `src/apps/playground/service.py`, `src/models/*`, `src/audio/tts.py`, `frontend/src/components/modules/*`, `config/model_catalog/*` | Script-to-storyboard pipeline, asset generation, async video tasks, provider implementations, TTS, FFmpeg-oriented export, a separate playground, and a catalog schema are all present. `ComicGenPipeline` is a very large application service rather than an extractable domain package. | Best production-flow reference; reuse only small, independently reviewed catalog/schema pieces. |
| `Forget-C/Jellyfish` | `backend/app/core/task_manager/{manager,stores,types}.py`, `backend/app/services/worker/*`, `backend/app/api/v1/routes/studio/*`, `backend/app/core/contracts/provider.py`, SQL migrations, backend tests, generated OpenAPI client | Projects, chapters, entities, shot readiness, provider/model records, database-backed task status and cancellation are implemented. Tests cover registry, execution, task API responses and shot links. | Best domain/task-system reference; selectively adapt, not a base application. |
| `SankaiAI/TwitCanva-Video-Workflow` | `src/components/canvas/{CanvasNode,ConnectionsLayer,NodeConnectors,SelectionBoundingBox}.tsx`, `src/hooks/useWorkflow.ts`, `server/agent/{index,graph/chatGraph,tools}.js` | Custom canvas nodes/connectors, selection UI, workflow save/load, and a canvas-aware agent path are present. | Strong canvas-interaction reference; extract no whole app. |
| `Valiera00/SPITE` | `components/canvas/canvas-workspace.tsx`, `nodes/*`, `jobs-panel.tsx`, `hooks/use-canvas-auto-save.ts`, `lib/fal-cost.ts` | React Flow canvas, Scene/Shot nodes, autosave, undo/redo, jobs panel and estimated fal.ai cost tables are implemented. | Design reference only because repository license is AGPL-3.0. |
| `opencanvasai/OpenCanvas` | `src/components/workflow-editor/{index,node-library,import-dialog,export-dialog}.tsx`, `nodes/*`, Electron entry/config | Electron workflow editor, node registry/library, import/export dialogs, and autosave through `window.electron.saveWorkflow()` are implemented. | Good MIT reference for isolated workflow-editor concepts; adaptation required because it is Electron-specific. |
| `SamurAIGPT/Vibe-Workflow` | `server/app/routers/workflow_router.py`, `server/app/utils/workflow_helper.py` | A server-side workflow endpoint/helper exists. The requested `packages/workflow-builder/.../NodeFlow.jsx` path is absent in the audited revision. | Do not select as an importable standalone builder; README/path claim is unverified. |
| `HBAI-Ltd/Toonflow-app` | `src/agents/*`, `src/utils/agent/{memory,embedding,skillsTools}.ts`, `src/routes/production/*`, `src/routes/setting/skillManagement/*`, `data/skills/*` | Multiple agents, persisted-memory helpers, provider vendor data, skills, storyboard and video routes exist. | Architecture inspiration only; additional commercial-distribution terms in README prohibit a default reuse decision. |
| `neopen/story-shot-agent` (PenShot) | `src/penshot/neopen/{planner,agent,knowledge,task,prompts,api,mcp_server}.py`, tests for parser, segmenter, continuity, planner, lifecycle | Script parsing, duration estimation, prompt conversion, continuity support, task lifecycle, REST/MCP examples and tests are present. Some provider clients deliberately raise `NotImplementedError`. | Best script-to-shot service reference; adapt tested library-level concepts. |
| `Anil-matcha/Open-Generative-AI` | `packages/studio/src/models.js`, `src/lib/muapi.js`, `src/components/{ImageStudio,VideoStudio,LipSyncStudio}.js` | Model registry and image/video/lip-sync UI and polling client exist. The client reads keys from `window`/`localStorage` and calls MuAPI from the browser. | Reuse neither client nor key flow; only reference catalog/form ideas. |
| `SamurAIGPT/Generative-Media-Skills` | `core/{media,edit,platform}/SKILL.md`, shell scripts, `library/{workflow,visual,motion}/**/SKILL.md` | A substantial Skill library, tool scripts and workflow prompts are present; scripts are MuAPI-specific. | MIT text/templates may be adapted only after provider-neutral review. |
| `Lightricks/LTX-Desktop` | `frontend/views/editor/VideoEditorTimeline*.tsx`, `useTimelineDrag.ts`, `useTimelineXmlExport.ts`, `usePlaybackEngine.ts` | Timeline controls, dragging, playback and timeline export hooks exist. | Best UI reference for first timeline; adapt narrowly. |
| `Augani/openreel-video` | `packages/core/src/{timeline,export,types}`, `apps/web/src/{stores/timeline-store,components/editor/timeline}`, tests | Multi-track clips, editor UI, export engine/worker and extensive tests exist. | Technically strong but too broad; adapt or reimplement a thin subset only. |
| `opencut-app/opencut` | `apps/web/src/routes/index.tsx`, `apps/api/src/index.ts`, `apps/desktop/src/main.rs` | The audited revision contains application scaffolding/UI primitives but no substantive timeline/editor implementation. | Reject as a timeline source at this revision. |
| `openvideodev/openvideo` | GitHub shallow clone attempt | Repository returned “not found / inaccessible”; no code could be examined. | Reject pending a valid, accessible repository URL. |
| `vericontext/vibeframe` | `packages/core/src/timeline/{types,store}.ts`, `packages/core/src/export/*`, `apps/web/components/timeline/*`, CLI FFmpeg gate | Timeline types/store, clips/tracks UI and CLI export integration are present. | Small, focused MIT reference for timeline data and FFmpeg gating. |
| `shuyu-labs/BigBanana-AI-Director` | `LICENSE` | The repository’s own license identifies it as source-available, non-commercial, not OSI-approved. | Product-flow reference only; no code import. |

## Negative findings that affect the target

- A canvas cannot be the system of record: existing canvas implementations
  serialize nodes and edges, whereas formal characters, scenes, shots and
  generation provenance need durable domain records.
- Browser-held provider keys in Open Generative AI violate the target security
  requirement. Provider calls must be server-side.
- LumenX’s orchestration is useful evidence, but its monolithic pipeline and
  local persistence shape make it unsuitable as a platform foundation.
- Jellyfish task persistence is a better starting point conceptually, but the
  target requires a richer job state machine, idempotency, retries and cost
  controls.
- No audited source authorizes importing code from SPITE or BigBanana under the
  target’s intended commercial/closed-source flexibility.
