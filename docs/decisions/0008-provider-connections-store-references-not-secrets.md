# 0008 — Provider connections store references, not secrets

Provider configuration is database data, while credentials live behind `SecretStore`. This prevents database exports, API reads and schema snapshots from becoming credential stores.
