import hashlib

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from procureiq.config import Settings
from procureiq.database import make_engine
from procureiq.main import create_app
from procureiq.storage import LocalStorage
from sqlalchemy import inspect


def test_health_and_unmigrated_readiness(tmp_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'test.db'}")
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/live")
        assert response.status_code == 200
        assert response.headers["X-Request-ID"]
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert client.get("/api/v1/health/ready").status_code == 503
        assert client.get("/api/v1/capabilities").json()["financial_approval"] is False


def test_migration_roundtrip_and_readiness(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    monkeypatch.setenv("PROCUREIQ_DATABASE_URL", url)
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    with TestClient(create_app(Settings(database_url=url))) as client:
        assert client.get("/api/v1/health/ready").status_code == 200
    command.downgrade(config, "base")
    engine = make_engine(url)
    assert "workspaces" not in inspect(engine).get_table_names()
    engine.dispose()


def test_storage_immutable_and_integrity(tmp_path):
    storage = LocalStorage(tmp_path)
    key = storage.put(b"synthetic document")
    assert key == hashlib.sha256(b"synthetic document").hexdigest()
    assert storage.put(b"synthetic document") == key
    assert storage.get(key) == b"synthetic document"
    (tmp_path / key[:2] / key).write_bytes(b"tampered")
    with pytest.raises(OSError, match="integrity"):
        storage.get(key)
    with pytest.raises(OSError, match="integrity"):
        storage.put(b"synthetic document")


@pytest.mark.parametrize("key", ["../secret", "/etc/passwd", "A" * 64, "a" * 63, ""])
def test_storage_rejects_unsafe_keys(tmp_path, key):
    with pytest.raises(ValueError):
        LocalStorage(tmp_path).get(key)


def test_sqlite_foreign_keys_enabled(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'fk.db'}")
    with engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    engine.dispose()
