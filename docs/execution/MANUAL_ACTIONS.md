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

- **Current configuration:** The local Gyan Full FFmpeg 8.1.2 build provides `libx264` and is resolved by `scripts/start_local_server.ps1` without altering the system PATH.
- **User action:** Start the server through that script, or set both `MOONVEIL_FFMPEG_PATH` and `MOONVEIL_FFPROBE_PATH` for a custom runtime.
- **Verification complete:** A valid local source clip was exported through `ExportRunner` on 2026-07-23; the persisted output was verified as H.264 with ffprobe.
