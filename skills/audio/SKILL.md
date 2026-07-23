---
name: generate_narration
description: Propose a text-to-speech generation request through the governed job service.
version: 1.0.0
domain: audio
inputs: [project_id, text]
outputs: [generation_job]
allowed_tools: [create_generation_job]
required_capabilities: [tts]
confirmation_policy: required_when_costed
estimated_cost_policy: required
quality_checks: [project_isolation, model_capability]
fallbacks: [fake_provider]
---
