---
name: generate_image
description: Propose a capability-first image generation request from validated Moonveil context.
version: 1.0.0
domain: image
inputs: [project_id, prompt, selected_asset_versions]
outputs: [generation_job]
allowed_tools: [create_generation_job]
required_capabilities: [text_to_image]
confirmation_policy: required_when_costed
estimated_cost_policy: required
quality_checks: [project_isolation, model_capability]
fallbacks: [fake_provider]
---

This skill is declarative. The Director invokes only application tools; it never reads secrets or writes provider state directly.
