# Remote media staging

Image-to-video providers sometimes require a public image URL. Moonveil exposes a `RemoteMediaStager` boundary, but ships no uploader. Without an explicitly configured secure stager, image-to-video requests that need remote input fail closed with `remote_media_staging_unavailable`; local disk paths, `file:` URLs and unsigned public sharing are never used.
