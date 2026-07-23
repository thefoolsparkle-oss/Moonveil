# Third-party notices

## Current status

As of 2026-07-19 this repository contains no copied, adapted, or linked source
code from the audited repositories. Therefore there are no third-party source
notices to reproduce in this file yet.

The research documents record prospective sources and their licenses. Before
any future import, the implementing change must add an entry here with:

- source repository and immutable revision;
- original file path and license;
- adoption mode and modification date;
- preserved copyright / NOTICE text.

AGPL, source-available, commercial-restriction, and unavailable sources must
not be imported unless their conditions have separately been approved.
# Phase 3A runtime dependencies

- `keyring` is used only through the operating-system credential service; Moonveil does not use its plaintext fallback.
- `httpx` is used for server-side provider and quarantined output HTTP requests.
