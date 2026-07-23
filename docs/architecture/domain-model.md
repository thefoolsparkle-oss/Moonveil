# Domain model

## Boundary

The database is the source of truth. A canvas is a projection that stores
layout, grouping and semantic visual links; it never owns the only copy of a
character, scene, shot, asset, or generated result.

## Aggregate map

```text
Project
 ├─ Season → Episode → Chapter → Script/Dialogue → Shot
 ├─ WorldBible
 ├─ Character → CharacterLook
 ├─ Scene / Prop
 ├─ Asset → AssetVersion ─┐
 ├─ PromptTemplate → PromptVersion ─┤
 ├─ Workflow / CanvasDocument        ├─ GenerationJob → GenerationResult
 └─ Timeline → TimelineTrack → Clip ┘                 └─ CostRecord
```

`AssetRelation` is a typed relation between durable entities/assets. It carries
one of: `identity_reference`, `costume_reference`, `scene_reference`,
`prop_reference`, `style_reference`, `composition_reference`, `pose_reference`,
`motion_reference`, `start_frame`, `end_frame`, `audio_reference`,
`generated_from`, or `selected_version`.

## Required records

| Aggregate | Responsibilities / invariants |
| --- | --- |
| Project, Season, Episode, Chapter | Project containment and ordered narrative structure. An Episode owns shots; a Chapter may span shots. |
| WorldBible, Character, CharacterLook, Scene, Prop | Canonical creative facts. A `CharacterLook` is versioned and may be locked. No canvas deletion may delete a canonical entity. |
| Shot, Dialogue | A shot records narrative intent, camera, duration plan, continuity context and selected result IDs. Dialogue belongs to a shot and may bind a voice. |
| Asset, AssetVersion | Immutable media/version lineage. `AssetVersion.parent_version_id` establishes derivation. A new result creates a new version; it never overwrites the selected one. |
| PromptTemplate, PromptVersion | Template and immutable rendered/edited prompt history. Generation jobs point to exact prompt versions. |
| Workflow, CanvasDocument | Workflow has executable graph semantics; `CanvasDocument` has visual projection (positions, viewport, groups and semantic edge metadata). Both refer to durable IDs. |
| GenerationJob, GenerationResult | Durable provider work and its normalized outputs. Result records all inputs and provenance. |
| AgentRun, AgentStep, ToolCall | Auditable Director Agent plan, tools, confirmations and output writes. |
| CostRecord | Estimate at submission and actual/normalized amount after provider completion. |
| Timeline, TimelineTrack, TimelineClip, ExportJob | Non-destructive editorial arrangement and durable export state. Clips reference selected `AssetVersion`s. |

## Generation provenance contract

Every `GenerationResult` must persist: project ID, optional shot ID, character
and look IDs, scene/prop IDs, input reference asset-version IDs, prompt/version,
model catalog ID, provider, normalized parameters, seed, estimated and actual
cost, parent result/version, downstream-result links, and timestamps. A result
cannot be updated in place after it succeeds; selection is represented by a
separate pointer (`Shot.selected_*_version_id`, `Asset.selected_version_id`).

## Job state machine

```text
draft → queued → submitting → submitted → running → succeeded
                 │             │            ├→ failed
                 │             │            └→ cancelled
                 │             └→ recovering → running | failed | expired
                 └→ cancelled
```

Transitions are persisted transactionally with idempotency keys. Provider task
IDs, attempts, request/response snapshots, retry schedule, error class and
cancel request must be retained. The worker reconciles non-terminal jobs after
restart; UI refresh is never recovery logic.
