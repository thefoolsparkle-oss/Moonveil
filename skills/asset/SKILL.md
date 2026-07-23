---
name: extract_script_assets
description: Extract reviewable character, scene, and prop candidates from a script version.
version: 1.0.0
domain: asset
inputs: [project_id, script_version_id]
outputs: [asset_candidates]
allowed_tools: [extract_script_candidates]
required_capabilities: []
confirmation_policy: never
estimated_cost_policy: none
quality_checks: [project_isolation, duplicate_prevention]
fallbacks: [manual_review]
---
