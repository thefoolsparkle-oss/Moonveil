---
name: script_to_shots
description: Compile an approved script version into editable Shot drafts.
version: 1.0.0
domain: storyboard
inputs: [project_id, script_version_id]
outputs: [shot_ids]
allowed_tools: [compile_script_shots]
required_capabilities: []
confirmation_policy: never
estimated_cost_policy: none
quality_checks: [project_isolation, sequence_integrity]
fallbacks: [manual_review]
---
