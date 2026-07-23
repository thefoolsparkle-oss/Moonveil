# License audit

This is an engineering screening record, not legal advice. The current
repository contains **no imported third-party source**. A source may move from
“candidate” to “approved” only with a file-level review at the exact revision
being imported, dependency-license review, and an update to
`THIRD_PARTY_NOTICES.md`.

| Repository | License evidence | Risk | Default decision |
| --- | --- | --- | --- |
| LumenX | root `LICENSE`: MIT | low, retain copyright/license | candidate for narrow reuse |
| Jellyfish | root `LICENSE`: Apache-2.0 | low-medium, preserve NOTICE if present; review dependencies | candidate for narrow reuse |
| TwitCanva | root `LICENSE`: Apache-2.0 | low-medium, review package dependencies | candidate for narrow reuse |
| SPITE | root `LICENSE`: GNU AGPL-3.0 | high copyleft/network-use obligations | no code import; reimplement from ideas |
| OpenCanvas | root `LICENSE`: MIT | low, Electron/provider dependencies still need review | candidate for narrow reuse |
| Vibe-Workflow | root `LICENSE`: MIT | low license, but requested reusable package absent | no current import |
| Toonflow | root `LICENSE`: Apache-2.0 **and** README lines 677–700 state additional commercial-distribution licensing terms | high conflict/ambiguity and brand/commercial restriction | do not import pending written clarification |
| PenShot | root `LICENSE`: MIT | low, but model/client dependencies must be reviewed | candidate for narrow reuse |
| Open Generative AI | root `LICENSE`: MIT | low code license; security architecture is unacceptable | no provider/client import |
| Generative Media Skills | root `LICENSE`: MIT | low text/script license; tightly coupled to MuAPI | adapt only provider-neutral pieces |
| LTX Desktop | root `LICENSE.txt`: Apache-2.0 | low-medium dependency review | candidate for narrow reuse |
| OpenReel Video | root `LICENSE`: MIT | low code license; broad dependency surface | candidate for narrow reuse |
| OpenCut | root `LICENSE`: MIT | low license, no usable implementation at audited revision | reject as source |
| Vibeframe | root `LICENSE`: MIT | low | candidate for narrow reuse |
| BigBanana | `LICENSE`: BigBanana Community License 1.0; expressly non-commercial/not OSI-approved | high | no code import |
| OpenVideo | inaccessible | unknown | no use |

## Mandatory import ledger

Every future reuse must add the following fields to `docs/research/source-map.md`
and `THIRD_PARTY_NOTICES.md`: repository URL, immutable revision, original
path, license, adoption mode, date, change description, copyright/NOTICE text,
and dependency review result.
