import hashlib
import importlib.util
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from procureiq.bootstrap import provision
from procureiq.config import Settings
from procureiq.database import make_engine
from procureiq.main import create_app
from procureiq.records import AccessKey
from sqlalchemy.orm import Session

spec = importlib.util.spec_from_file_location("fixtures", Path("scripts/generate_fixtures.py"))
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)


@pytest.fixture
def app_client(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'db.sqlite'}"
    monkeypatch.setenv("PROCUREIQ_DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    engine = make_engine(url)
    token = provision(engine, "First workspace")
    other = provision(engine, "Other workspace")
    with TestClient(
        create_app(Settings(database_url=url, storage_root=tmp_path / "blobs"))
    ) as client:
        yield (
            client,
            {"Authorization": f"Bearer {token}"},
            {"Authorization": f"Bearer {other}"},
            engine,
        )
    engine.dispose()


def upload(client, headers, kind, qty, price=500, identifier=None):
    response = client.post(
        "/api/v1/documents",
        headers=headers,
        files={
            "file": (
                "test.pdf",
                fixtures.pdf_bytes(kind, identifier or kind, "PO-1", qty, price),
                "application/pdf",
            )
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_full_workflow_and_workspace_isolation(app_client):
    client, headers, other, _ = app_client
    po = upload(client, headers, "purchase_order", 100, identifier="PO-1")
    invoice = upload(client, headers, "invoice", 100)
    receipt = upload(client, headers, "receipt", 95)
    assert invoice["extracted"]["lines"][0]["quantity"] == "100"
    assert invoice["pages"][0]["blocks"][0]["bbox"]
    ids = [d["id"] for d in (po, invoice, receipt)]
    case = client.post("/api/v1/cases", headers=headers, json={"document_ids": ids}).json()
    assert case["result"]["status"] == "REVIEW_REQUIRED"
    assert case["result"]["comparisons"][0]["unsupported_amount"] == "2500.00"
    assert case["result"]["comparisons"][0]["unmatched_units"] == "5"
    assert case["result"]["comparisons"][0]["evidence"]
    for suffix in ("", "/original"):
        assert (
            client.get(f"/api/v1/documents/{invoice['id']}{suffix}", headers=other).status_code
            == 404
        )
    assert (
        client.post("/api/v1/cases", headers=other, json={"document_ids": ids}).status_code == 404
    )
    assert client.get("/api/v1/documents", headers=other).json() == []
    assert client.get(f"/api/v1/cases/{case['id']}/report", headers=other).status_code == 404
    recommendation = client.post(f"/api/v1/cases/{case['id']}/investigate", headers=headers).json()[
        "investigation"
    ]
    assert recommendation["requires_human_review"] and not recommendation["llm_used"]
    assert (
        client.post(
            f"/api/v1/cases/{case['id']}/review",
            headers=headers,
            json={"action": "request_evidence", "note": "Request remaining receipt."},
        ).status_code
        == 200
    )
    report = client.get(f"/api/v1/cases/{case['id']}/report", headers=headers).json()
    assert report["review_state"] == "request_evidence" and not report["financial_approval"]
    assert len(client.get("/api/v1/audit", headers=headers).json()) == 6
    assert client.delete(f"/api/v1/documents/{invoice['id']}", headers=headers).status_code == 409


def test_auth_invalid_duplicate_and_roles(app_client):
    client, headers, _, engine = app_client
    assert client.get("/api/v1/documents").status_code == 401
    assert (
        client.get("/api/v1/documents", headers={"Authorization": "Bearer invalid"}).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/documents", headers=headers, files={"file": ("x.pdf", b"<html>unsafe</html>")}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/documents", headers=headers, files={"file": ("x.pdf", b"%PDF-broken")}
        ).status_code
        == 422
    )
    upload(client, headers, "invoice", 100)
    response = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("test.pdf", fixtures.pdf_bytes("invoice", "invoice", "PO-1", 100, 500))},
    )
    # PDF metadata may vary, exact bytes are checked separately.
    if response.status_code == 201:
        raw = client.get(
            f"/api/v1/documents/{response.json()['id']}/original", headers=headers
        ).content
        assert (
            client.post(
                "/api/v1/documents", headers=headers, files={"file": ("copy.pdf", raw)}
            ).status_code
            == 409
        )
    token = headers["Authorization"].split()[1]
    with Session(engine) as db:
        db.get(AccessKey, hashlib.sha256(token.encode()).hexdigest()).role = "auditor"
        db.commit()
    assert (
        client.post(
            "/api/v1/documents", headers=headers, files={"file": ("x.pdf", b"x")}
        ).status_code
        == 403
    )


def test_correction_preserves_history_and_recalculates(app_client):
    client, headers, other, _ = app_client
    po = upload(client, headers, "purchase_order", 100, identifier="PO-1")
    invoice = upload(client, headers, "invoice", 100)
    receipt = upload(client, headers, "receipt", 95)
    case = client.post(
        "/api/v1/cases",
        headers=headers,
        json={"document_ids": [po["id"], invoice["id"], receipt["id"]]},
    ).json()
    correction = receipt["extracted"]
    correction["lines"][0]["quantity"] = "100"
    correction["lines"][0]["evidence"] = [999, 999]
    body = {"extracted": correction, "note": "Receipt count corrected after verification."}
    assert (
        client.post(
            f"/api/v1/documents/{receipt['id']}/correct", headers=other, json=body
        ).status_code
        == 404
    )
    updated = client.post(
        f"/api/v1/documents/{receipt['id']}/correct", headers=headers, json=body
    ).json()
    assert updated["extracted"]["lines"][0]["evidence"] != [999, 999]
    stored = client.get("/api/v1/cases", headers=headers).json()[0]
    assert stored["review_state"] == "stale_requires_recalculation"
    assert stored["result"]["comparisons"][0]["unsupported_amount"] == "2500.00"
    recalculated = client.post(f"/api/v1/cases/{case['id']}/recalculate", headers=headers).json()
    assert recalculated["result"]["status"] == "MATCHED"
    events = client.get("/api/v1/audit", headers=headers).json()
    correction_event = next(e for e in events if e["action"] == "document.corrected")
    assert correction_event["detail"]["before"]["lines"][0]["quantity"] == "95"
    assert correction_event["detail"]["after"]["lines"][0]["quantity"] == "100"


@pytest.mark.parametrize("name", list(fixtures.SCENARIOS))
def test_generated_scenarios(app_client, tmp_path, name):
    client, headers, _, _ = app_client
    manifest = fixtures.generate(tmp_path / "fixtures")
    ids = []
    for path in sorted((tmp_path / "fixtures" / name).glob("*.pdf")):
        response = client.post(
            "/api/v1/documents", headers=headers, files={"file": (path.name, path.read_bytes())}
        )
        assert response.status_code == 201, response.text
        ids.append(response.json()["id"])
    case = client.post("/api/v1/cases", headers=headers, json={"document_ids": ids}).json()
    expected = next(x for x in manifest if x["scenario"] == name)
    assert case["result"]["status"] == expected["expected_status"]
    if expected["unsupported_amount"] is not None:
        assert (
            case["result"]["comparisons"][0]["unsupported_amount"] == expected["unsupported_amount"]
        )
