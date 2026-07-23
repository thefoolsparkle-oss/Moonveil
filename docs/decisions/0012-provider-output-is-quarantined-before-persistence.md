# 0012 — Provider output is downloaded and probed before persistence

Signed provider URLs are transient transport details. Moonveil rejects unsafe hosts and validates bytes locally, with `ffprobe` mandatory for video, before creating asset versions.
