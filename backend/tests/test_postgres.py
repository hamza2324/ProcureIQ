"""Run against an explicitly configured ephemeral PostgreSQL service in CI."""

import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from procureiq.config import Settings
from procureiq.main import create_app


@pytest.mark.skipif(
    not os.getenv("PROCUREIQ_TEST_POSTGRES_URL"), reason="No ephemeral PostgreSQL configured"
)
def test_postgres_migration_scoped_records_and_policy(tmp_path, monkeypatch):
    url = os.environ["PROCUREIQ_TEST_POSTGRES_URL"]
    monkeypatch.setenv("PROCUREIQ_DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(
        create_app(Settings(database_url=url, storage_root=tmp_path / "blobs"))
    ) as client:
        assert client.get("/api/v1/health/ready").status_code == 200
        assert client.post("/api/v1/auth/desktop").status_code == 200
        documents = client.post("/api/v1/samples/partial-delivery").json()
        assert len(documents) == 3
        case = client.post(
            "/api/v1/cases", json={"document_ids": [d["id"] for d in documents]}
        ).json()
        assert case["result"]["comparisons"][0]["unsupported_amount"] == "2500.00"
        assert (
            client.post(
                "/api/v1/policies",
                json={
                    "name": "PG policy",
                    "max_invoice_amount": "1000",
                    "price_tolerance": "0.01",
                    "allowed_currencies": ["PKR"],
                },
            ).status_code
            == 201
        )
        assert client.post(f"/api/v1/cases/{case['id']}/recalculate").json()["result"][
            "policy_version"
        ]
    command.downgrade(Config("alembic.ini"), "base")
