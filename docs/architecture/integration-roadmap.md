# Integration roadmap

## Phase 0 — completed: evidence and design

- Isolated shallow clones; no candidate source copied into product code.
- Feature, license and source maps completed.
- Option C selected: unified core plus independently deployable work areas.

## Phase 1 — platform spine

Build the clean-room domain schema and migrations for Project, Episode,
WorldBible, Character/Look, Scene, Prop, Shot, Asset/Version, Prompt/Version,
GenerationJob/Result and CostRecord. Add object storage, auth, audit logging,
and the catalog/provider port. Exit criteria: a server-side image provider can
create a durable job, recover after restart, and create immutable provenance.

## Phase 2 — Production Studio vertical slice

Implement a single project → script → asset extraction → editable shots →
single keyframe → image-to-video flow. Add Director Agent read-only planning,
explicit confirmation, and one Storyboard/Image/Video Skill per path. Exit
criteria: a selected output is traceable to its script, prompt, model and
references without overwriting history.

## Phase 3 — Creative Canvas

Add a React Flow-compatible canvas projection with the specified node and edge
semantics, drag/drop, selection, groups, alignment, viewport, undo/redo,
autosave and snapshot history. Canvas actions call domain APIs; importing a
workflow creates/references durable records rather than replacing them. Exit
criteria: a canvas image can be selected for the Director and promoted into a
shot without data duplication.

## Phase 4 — continuity, audio and batching

Add Character/Scene/Prop context assembly, continuity reports, voice/audio,
batch jobs, project cost caps, retry/backoff and provider cancellation.
Continuity produces recommendations only until the user applies them. Exit
criteria: recovery, batch confirmation, cost enforcement and result comparison
are demonstrable.

## Phase 5 — minimal timeline and export

Implement video/audio/subtitle tracks, ordered clips, trim in/out, simple
fades, preview, undo/redo, autosave, FFmpeg export and progress. Keep advanced
NLE features out of v1. Exit criteria: selected shot versions export as a
project video with a durable `ExportJob`.

## Deferred

Desktop packaging, local inference, every model family, multi-user realtime
editing, full NLE parity, complex agent autonomy and automatic destructive
changes are deliberately deferred. Each needs a separate design/acceptance
decision rather than being smuggled into the initial platform.
