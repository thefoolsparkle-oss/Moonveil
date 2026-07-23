# Database and runtime modes

SQLite remains the default local database. Server runtimes can use either `MOONVEIL_DATABASE_URL=postgresql+psycopg://moonveil:...@localhost:5432/moonveil` or `MOONVEIL_DATABASE_URL=mysql+pymysql://moonveil:...@localhost:3306/moonveil?charset=utf8mb4`. Install the included database driver, run `alembic upgrade head`, then start the API. The Compose file provides opt-in `postgres` and `mysql` profiles (`docker compose --profile mysql up -d mysql`).

The migration is tested against SQLite and is authored for PostgreSQL and MySQL 8 compatibility. MySQL does not have partial indexes, so the application remains responsible for switching a Character's default look atomically. PostgreSQL remains the recommended production mode for concurrent workers; MySQL 8 is supported for deployments that already operate it, and SQLite is suitable for local single-process verification.
