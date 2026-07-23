# Fake Provider

`FakeProvider` is server-side and makes no network requests. It implements the
same `validate_request`, `estimate_cost`, `submit`, `get_status`, `cancel`, and
`normalize_result` port required for a real adapter.

Seed data creates `fake-provider`, `fake-image-v1` (`text_to_image`) and
`fake-video-v1` (`image_to_video`). Image requests require a prompt and
supported ratio; video requests additionally require a start-frame version and
a 1–30 second duration. The provider writes deterministic local placeholder
bytes, then the runner records an output `Asset`, immutable `AssetVersion`,
`GenerationResult`, `CostRecord`, and lineage relations. Image references use
`generated_from`; image-to-video uses both `start_frame` and `generated_from`.
