import pytest

from app.infrastructure.database import database_backend


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("sqlite:///data/moonveil.db", "sqlite"),
        ("postgresql+psycopg://moonveil:secret@localhost/moonveil", "postgresql"),
        ("mysql+pymysql://moonveil:secret@localhost/moonveil?charset=utf8mb4", "mysql"),
    ],
)
def test_database_backend_accepts_documented_runtime_urls(url, expected):
    assert database_backend(url) == expected


def test_database_backend_rejects_unreviewed_dialects():
    with pytest.raises(ValueError, match="SQLite, PostgreSQL, or MySQL"):
        database_backend("oracle://moonveil:secret@localhost/moonveil")
