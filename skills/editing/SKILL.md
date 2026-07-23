---
name: export_timeline
description: Propose a validated non-destructive timeline export.
version: 1.0.0
domain: editing
inputs: [project_id, timeline_id]
outputs: [export_job]
allowed_tools: [create_export_job]
required_capabilities: []
confirmation_policy: never
estimated_cost_policy: none
quality_checks: [project_isolation, export_preflight]
fallbacks: [manual_review]
---
