# 0011 — Real generation requires expiring cost confirmation

The API obtains a price snapshot first and issues a short-lived signed confirmation token. Submission validates the same request fingerprint; unknown pricing is preserved as unknown rather than silently zero.
