from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.application.services import JobRunner, seed_catalog
from app.infrastructure.database import Base
import app.infrastructure.models  # noqa: F401 - registers SQLAlchemy metadata
from app.infrastructure.storage import LocalStorageAdapter


@pytest.fixture()
def session_factory(tmp_path):
    """A per-test file database; never the developer database."""
    engine = create_engine(
        f"sqlite:///{tmp_path / 'moonveil-test.db'}",
        connect_args={"check_same_thread": False, "timeout": 10},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        seed_catalog(session)
    yield factory
    engine.dispose()


@pytest.fixture()
def storage(tmp_path):
    return LocalStorageAdapter(tmp_path / "media")


@pytest.fixture()
def runner(session_factory, storage):
    return JobRunner(session_factory, storage)
