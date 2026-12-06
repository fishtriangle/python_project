import sys
from pathlib import Path

import pytest

# Добавляем корень сервиса в sys.path, чтобы работал импорт `app`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.database as database  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Изолированная SQLite-БД во временной директории для каждого теста."""
    db_dir = tmp_path / "data"
    db_dir.mkdir()
    monkeypatch.setattr(database, "DB_DIR", str(db_dir))
    monkeypatch.setattr(database, "DB_PATH", str(db_dir / "shorturl.db"))
    database.init_db()
    yield


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c:
        yield c
