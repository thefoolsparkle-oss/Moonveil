---
name: check_character_identity
description: Propose a continuity review over selected character and shot context.
version: 1.0.0
domain: continuity
inputs: [project_id, canvas_context]
outputs: [continuity_report]
allowed_tools: [create_continuity_report]
required_capabilities: []
confirmation_policy: never
estimated_cost_policy: none
quality_checks: [project_isolation, no_auto_overwrite]
fallbacks: [manual_review]
---

Reports are advisory and never replace a selected asset version.
