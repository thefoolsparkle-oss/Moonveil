---
name: generate_video
description: Propose a capability-first video generation request from selected image context.
version: 1.0.0
domain: video
inputs: [project_id, prompt, start_frame_asset_version_id]
outputs: [generation_job]
allowed_tools: [create_generation_job]
required_capabilities: [image_to_video]
confirmation_policy: required_when_costed
estimated_cost_policy: required
quality_checks: [project_isolation, model_capability]
fallbacks: [fake_provider]
---
