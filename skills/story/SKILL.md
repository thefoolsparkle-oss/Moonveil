---
name: create_story_outline
description: Create a structured outline proposal from user text without calling a paid provider.
version: 1.0.0
domain: story
inputs: [project_id, source_text]
outputs: [outline_plan]
allowed_tools: [create_agent_plan]
required_capabilities: []
confirmation_policy: never
estimated_cost_policy: none
quality_checks: [project_isolation]
fallbacks: []
---

The initial local implementation records a reviewable plan and does not infer hidden project data.
