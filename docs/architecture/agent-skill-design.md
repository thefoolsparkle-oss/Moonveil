# Director Agent and Skill design

## One user-facing agent

The UI exposes only **Director Agent**. Internally it may run planner,
executor and reviewer stages, but the user sees one conversation, one concise
plan, one confirmation point, and a trace of results written back to the
appropriate project/shot/canvas location.

## Execution loop

1. Resolve project, current screen, selected canvas nodes/edges and references
   such as “this image” or “previous shot”.
2. Retrieve canonical entity, continuity and selected-version context.
3. Select a Skill by metadata and validate its required capability.
4. Present a short plan and cost estimate. Require confirmation for a batch,
   irreversible action, or estimate above the user/project threshold.
5. Create durable jobs through tools; never call a provider from the client.
6. Review outputs against the Skill checks, then attach new versions without
   replacing any selected version automatically.

## Eight top-level Skill domains

| Domain | Examples | Output |
| --- | --- | --- |
| Story | generation, adaptation, episode split, rewrite | Script/Chapter revisions |
| Asset | extract characters/scenes/props, looks/world bible | canonical entities/relations |
| Storyboard | script-to-shots, camera/action/duration | shots and shot plan |
| Image | T2I, I2I, multi-reference, edit, keyframe | image asset versions |
| Video | T2V, I2V, references, start/end, extend/edit | video asset versions |
| Audio | dialogue, narration, sound/music, lip sync | audio/video asset versions |
| Continuity | score, issue detection, repair proposal | report; no automatic overwrite |
| Editing | tracks, clips, captions, preview, export | timeline/export job |

## Skill package contract

```yaml
name: storyboard.script-to-shots
description: Transform an approved script span into editable shots.
version: 0.1.0
domain: Storyboard
inputs: [chapter_id, style_context]
outputs: [shot_ids]
allowed_tools: [read_project, create_shots]
required_capabilities: [text_reasoning]
confirmation_policy: estimate_then_confirm_if_batch
estimated_cost_policy: none
quality_checks: [duration_bounds, entity_reference_integrity]
fallbacks: [ask_for_missing_context]
```

Packages live under `skills/{story,asset,storyboard,image,video,audio,continuity,editing}/`.
The Director chooses by metadata; model brands and long conditional chains are
not encoded in React components. Imported MIT skill text/scripts from the audit
remain provider-neutral and are attributed before use.
