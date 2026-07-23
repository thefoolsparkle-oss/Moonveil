from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import sessionmaker

from app.application.services import seed_catalog
from app.infrastructure.models import ModelDefinition, ProviderDefinition


def test_empty_database_upgrade_is_idempotent_and_reversible(tmp_path, monkeypatch):
    database_url = f"sqlite:///{tmp_path / 'fresh.db'}"
    monkeypatch.setenv("MOONVEIL_DATABASE_URL", database_url)
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    engine = create_engine(database_url)
    assert {"projects", "generation_jobs", "asset_versions", "cost_records"}.issubset(inspect(engine).get_table_names())
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    factory = sessionmaker(bind=engine)
    with factory() as session:
        seed_catalog(session); seed_catalog(session)
        assert len(session.scalars(select(ProviderDefinition)).all()) == 1
        assert len(session.scalars(select(ModelDefinition)).all()) == 3
    engine.dispose()
