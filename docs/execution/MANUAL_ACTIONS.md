# Manual actions

## Live provider credential and budget

- **Why:** A real Ark request requires an account credential and can incur charges.
- **User action:** Configure a provider connection/secret reference, set `MOONVEIL_ENABLE_REAL_PROVIDERS=true`, `MOONVEIL_RUN_LIVE_PROVIDER_TESTS=true`, a positive `MOONVEIL_LIVE_TEST_MAX_COST`, project ID and model ID.
- **Without it:** Only live Ark verification is blocked; fake generation and all mock-tested provider work continue.
- **Can the project continue?** Yes.

## Server database runtime smoke test

- **Why:** SQLite is the local default, but production concurrency needs a PostgreSQL or MySQL confirmation.
- **User action:** Make Docker available, or supply an approved PostgreSQL/MySQL URL; do not commit its password.
- **Without it:** Server-database integration smoke testing is skipped; SQLite development continues.
- **Can the project continue?** Yes.

## H.264-capable FFmpeg runtime for release export

- **Why:** The installed LGPL FFmpeg supplies `ffprobe` and native MPEG-4 encoding, but its build disables `libx264`.
- **User action:** Before release export validation, install or configure an approved H.264-capable FFmpeg build and set `MOONVEIL_FFPROBE_PATH`/runtime PATH as appropriate.
- **Without it:** Real video probing works, but H.264 export cannot be claimed as verified.
- **Can the project continue?** Yes.
