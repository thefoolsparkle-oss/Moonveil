# Phase 3A closure

On 2026-07-22 Moonveil installed the user-scope LGPL FFmpeg package through WinGet and exercised `MediaProbe` against a locally generated 64×48 one-second MP4 fixture. The probe confirmed container, video stream, duration, dimensions and codec metadata. No network media or provider request was used.

The installed build does not contain `libx264`; this does not weaken safe provider-output probing, but it prevents claiming H.264 export verification. PostgreSQL remains configured in `docker-compose.yml` and documented; its runtime smoke test is deferred because Docker is not present. Ark live execution remains explicitly disabled pending a credential and a bounded approval.
