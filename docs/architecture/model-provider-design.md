# Model catalog and provider design

## Capability-first catalog

Business views select capabilities, not brands. The initial capability set is:

`text_to_image`, `image_to_image`, `multi_reference_image`, `image_edit`,
`text_to_video`, `image_to_video`, `reference_to_video`,
`start_end_frame_video`, `video_to_video`, `motion_transfer`, `tts`, `music`,
`sound_effect`, `lip_sync`, `upscale`, `frame_interpolation`.

Each catalog entry is versioned and contains:

```yaml
id: provider.model.version
provider: provider-id
display_name: Human name
capabilities: [image_to_video]
input_roles: [start_frame, character_reference, motion_reference]
supported_ratios: ["16:9", "9:16"]
supported_durations: [5, 10]
supported_resolutions: [720p, 1080p]
max_reference_images: 4
supports_seed: true
supports_negative_prompt: true
supports_start_frame: true
supports_end_frame: false
supports_audio: false
estimated_price: { currency: USD, unit: second, amount: 0 }
submit_mode: async
status_mode: polling
cancel_supported: true
```

## Provider port

Every provider implementation conforms to this server-side interface:

```text
validate_request(request)
estimate_cost(request)
submit(request)
get_status(provider_task_id)
cancel(provider_task_id)
normalize_result(provider_response)
```

Providers are tagged `official_api`, `aggregator_api`, `comfyui`,
`local_inference`, or `custom_endpoint`. The adapter produces a normalized job
update, never UI components or raw provider payloads. Credentials are selected
by server policy and never exposed to the browser.

## Policy

- Catalog status controls availability (`experimental`, `enabled`, `disabled`).
- Validation checks capability, input roles, dimensions, duration, references
  and project cost policy before submission.
- Submission stores an immutable normalized request and idempotency key.
- Polling/webhook updates are deduplicated by provider event/request IDs.
- Provider-specific fields are retained in a namespaced snapshot for debugging,
  while downstream services depend only on normalized fields.

Initial integration may start with one image and one video provider, while the
catalog admits Seedream, Seedance, Kling, Veo, Vidu, Wan, GPT Image, Gemini
Image, Hailuo, LTX, Qwen Image and ComfyUI without a business-page redesign.

## Recommendation boundary

`GET /model-recommendations` evaluates enabled catalog entries by capability,
input roles, ratio, duration and connection readiness. It is read-only: its
ordered candidates explain compatibility but never replace the `model_id` that
the user submits to a generation request. The endpoint does not instantiate an
adapter or read a credential.

The initial extra adapters are configuration-only:

- `openai_compatible` requires an HTTPS `image_generation_path` and returns
  only provider URL results for `text_to_image`.
- `comfyui` requires `prompt_submit_path`, `history_path_template`,
  `interrupt_path`, `output_view_path`, and a database-stored
  `workflow_template`. `{{prompt}}`, `{{seed}}`, and configured parameter
  placeholders are rendered before submission; no workflow or model brand is
  hard-coded in the application.

Provider definitions are created explicitly through `POST /providers`; only
the cost-free Fake Provider is seeded into a new local database.
# Phase 3A update

Models now bind optionally to named provider connections. Capability support, provider model/endpoint identifiers, parameter schema and pricing definition remain data. The browser sees only read models; all provider calls and credentials stay server-side.
