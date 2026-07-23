# ADR 0002: Asset versions are append-only

**Decision:** An upload, edit or generation creates a new `AssetVersion`.

**Reason:** source files and generation provenance cannot be safely audited if
an existing version is overwritten. The unique version number enforces this.
