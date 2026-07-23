# Media validation

Remote output URLs must use HTTPS and resolve only to globally routable addresses. Redirects, loopback/private/link-local targets, unsupported content types and over-limit streams are rejected. Download URLs are never saved in the database.

Images pass signature validation before storage. Videos additionally require `ffprobe` and a real video stream with valid duration; the probe result supplies stored dimensions and duration. `/ready` reports `media_probe: unavailable` when `ffprobe` is absent, and real video persistence then fails closed.
