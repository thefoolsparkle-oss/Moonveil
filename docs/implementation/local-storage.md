# Local storage

`LocalStorageAdapter` implements `put`, `get`, `delete`, `exists` and
`create_signed_or_local_url`. It generates opaque UUID filenames, groups files
by project, calculates SHA-256 checksums, keeps MIME metadata in the database,
and stores only `local://` URIs in `AssetVersion` rows.

Files are served locally at `/media/...` during development. The `data/`
directory is ignored by Git. The adapter is a port boundary for a later S3/R2/
OSS implementation; application services do not use filesystem APIs directly.

Phase 2.5 also validates PNG, JPEG, WebP and MP4 signatures before a media
version is written. Uploads accept only image formats and are limited to
10 MiB. This is a deliberately small spoofing guard, not a full antivirus or
media-decoder security boundary.
