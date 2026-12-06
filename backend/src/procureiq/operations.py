"""Workspace suppliers, immutable policy versions, quote comparison and export."""

import csv
import io
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pymupdf
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import JSON, DateTime, ForeignKey, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from procureiq.database import Base
from procureiq.records import AuditEvent, Case, Document


class Resource(Base):
    __tablename__ = "resources"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    kind: Mapped[str] = mapped_column(String(30))
    payload: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class SupplierInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    tax_id: str = Field(min_length=1, max_length=80)
    aliases: list[str] = Field(default_factory=list, max_length=30)


class PolicyInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    max_invoice_amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    allowed_currencies: list[str] = Field(min_length=1, max_length=10)
    price_tolerance: Decimal = Field(ge=0, le=10000, max_digits=12, decimal_places=2)
    approved_suppliers: list[str] = Field(default_factory=list, max_length=100)


class QuoteInput(BaseModel):
    document_ids: list[str] = Field(min_length=2, max_length=20)


def policy_findings(result, docs, resource):
    if resource is None:
        return result
    policy = resource.payload
    result["policy_version"] = resource.id
    for doc in docs:
        fields = doc.extracted
        if fields.get("kind") != "invoice":
            continue
        reasons = []
        if fields.get("currency") not in policy["allowed_currencies"]:
            reasons.append("Currency is not allowed by the active policy")
        if fields.get("total") is not None and Decimal(fields["total"]) > Decimal(
            policy["max_invoice_amount"]
        ):
            reasons.append("Invoice exceeds policy review threshold")
        if (
            policy["approved_suppliers"]
            and fields.get("supplier") not in policy["approved_suppliers"]
        ):
            reasons.append("Supplier is not on the approved list")
        for reason in reasons:
            result["findings"].append(
                {
                    "code": "POLICY_REVIEW",
                    "message": reason,
                    "document_ids": [doc.id],
                    "amount": None,
                    "policy_version": resource.id,
                }
            )
    if result["findings"]:
        result["status"] = "REVIEW_REQUIRED"
    return result


def operations_router(engine, access, require, owned):
    api = APIRouter()

    def session():
        with Session(engine) as db:
            yield db

    def save(db, key, kind, payload):
        resource = Resource(workspace_id=key.workspace_id, kind=kind, payload=payload)
        db.add(resource)
        db.flush()
        db.add(
            AuditEvent(
                workspace_id=key.workspace_id,
                actor=key.name,
                action=f"{kind}.created",
                detail={"resource_id": resource.id, "payload": payload},
            )
        )
        db.commit()
        return {"id": resource.id, **payload}

    def listing(db, key, kind):
        return [
            {"id": r.id, **r.payload}
            for r in db.scalars(
                select(Resource)
                .where(Resource.workspace_id == key.workspace_id, Resource.kind == kind)
                .order_by(Resource.created_at.desc())
                .limit(200)
            )
        ]

    @api.get("/suppliers")
    def suppliers(key=Depends(access), db=Depends(session)):
        return listing(db, key, "supplier")

    @api.post("/suppliers", status_code=201)
    def supplier(body: SupplierInput, key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "analyst"})
        if any(s["tax_id"] == body.tax_id for s in listing(db, key, "supplier")):
            raise HTTPException(409, "Tax identifier already registered")
        return save(db, key, "supplier", body.model_dump())

    @api.get("/policies")
    def policies(key=Depends(access), db=Depends(session)):
        return listing(db, key, "policy")

    @api.get("/evaluation")
    def evaluation(key=Depends(access)):
        root = Path(__file__).resolve().parents[3] / "benchmarks"
        result = {}
        for filename in [
            "development-results.json",
            "agentguard-controlled-defects.json",
            "ocr-results.json",
            "corpus-results.json",
        ]:
            path = root / filename
            if path.is_file():
                value = json.loads(path.read_text(encoding="utf-8"))
                if filename.startswith("agentguard"):
                    value = {
                        k: value[k]
                        for k in [
                            "mode",
                            "baseline",
                            "candidate",
                            "regressions",
                            "gate_failed",
                            "limitations",
                        ]
                    }
                result[filename] = value
        return result

    @api.get("/jobs")
    def jobs(key=Depends(access), db=Depends(session)):
        return listing(db, key, "job")

    @api.post("/documents/{identifier}/reprocess", status_code=202)
    def reprocess(identifier: str, key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "analyst"})
        owned(db, Document, identifier, key)
        existing = listing(db, key, "job")
        if any(
            j["document_id"] == identifier and j["status"] in {"queued", "running"}
            for j in existing
        ):
            raise HTTPException(409, "Processing is already queued")
        return save(db, key, "job", {"document_id": identifier, "status": "queued", "attempts": 0})

    @api.post("/jobs/{identifier}/retry", status_code=202)
    def retry(identifier: str, key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "analyst"})
        job = owned(db, Resource, identifier, key)
        if (
            job.kind != "job"
            or job.payload["status"] != "failed"
            or job.payload.get("attempts", 0) >= 3
        ):
            raise HTTPException(409, "Job is not eligible for retry")
        job.payload = {**job.payload, "status": "queued"}
        db.commit()
        return {"id": job.id, **job.payload}

    @api.post("/policies", status_code=201)
    def policy(body: PolicyInput, key=Depends(access), db=Depends(session)):
        require(key, {"administrator"})
        if any(c not in {"PKR", "USD", "EUR", "GBP"} for c in body.allowed_currencies):
            raise HTTPException(422, "Unsupported currency")
        return save(db, key, "policy", body.model_dump(mode="json"))

    @api.post("/quotations/compare")
    def compare(body: QuoteInput, key=Depends(access), db=Depends(session)):
        docs = [owned(db, Document, i, key) for i in body.document_ids]
        if len(set(body.document_ids)) != len(body.document_ids):
            raise HTTPException(422, "Select distinct quotations")
        if any(d.extracted["kind"] != "quotation" for d in docs):
            raise HTTPException(422, "Only supplier quotations can be compared")
        currencies = {d.extracted.get("currency") for d in docs}
        skus = [{l["sku"]: l["quantity"] for l in d.extracted["lines"]} for d in docs]
        if (
            len(currencies) != 1
            or None in currencies
            or any(s != skus[0] for s in skus)
            or not skus[0]
        ):
            raise HTTPException(422, "Quotes must have identical currency, SKUs and quantities")
        rows = []
        for doc in docs:
            if doc.extracted.get("total") is None:
                raise HTTPException(422, "A quoted total is required")
            computed = sum(
                (Decimal(l["quantity"]) * Decimal(l["unit_price"]) for l in doc.extracted["lines"]),
                Decimal(0),
            )
            rows.append(
                {
                    "document_id": doc.id,
                    "supplier": doc.extracted.get("supplier"),
                    "quoted_total": doc.extracted["total"],
                    "line_subtotal": str(computed),
                    "currency": doc.extracted["currency"],
                }
            )
        rows.sort(key=lambda r: Decimal(r["quoted_total"]))
        result = {
            "ranked_by": "quoted_total_ascending",
            "rows": rows,
            "automatic_award": False,
            "requires_human_review": True,
            "limitations": "Price-only comparison; delivery, warranty and terms require separate review.",
        }
        return save(db, key, "quotation_comparison", result)

    @api.get("/cases/{identifier}/export/{format}")
    def export(identifier: str, format: str, key=Depends(access), db=Depends(session)):
        case = owned(db, Case, identifier, key)
        if case.review_state == "stale_requires_recalculation":
            raise HTTPException(409, "Recalculate before export")
        if format == "csv":
            stream = io.StringIO()
            writer = csv.writer(stream)
            writer.writerow(
                [
                    "case_id",
                    "status",
                    "currency",
                    "sku",
                    "ordered",
                    "received",
                    "billed",
                    "unmatched_units",
                    "unsupported_amount",
                ]
            )
            for row in case.result["comparisons"]:
                values = [
                    case.id,
                    case.result["status"],
                    case.result.get("currency"),
                    row["sku"],
                    row["ordered"],
                    row["received"],
                    row["billed"],
                    row["unmatched_units"],
                    row["unsupported_amount"],
                ]
                writer.writerow(
                    [
                        ("'" + v if v.startswith(("=", "+", "-", "@", "\t", "\r")) else v)
                        if isinstance(v, str)
                        else v
                        for v in values
                    ]
                )
            return Response(
                stream.getvalue(),
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{case.id}.csv"'},
            )
        if format == "pdf":
            pdf = pymupdf.open()
            page = pdf.new_page()
            text = (
                f"ProcureIQ reconciliation report\nCase: {case.id}\nStatus: {case.result['status']}\nReview: {case.review_state}\n\nNo financial approval is granted.\n\n"
                + json.dumps(case.result, indent=2)
            )
            # Paginate all findings instead of silently clipping long reports.
            lines = text.splitlines()
            for start in range(0, len(lines), 52):
                if start:
                    page = pdf.new_page()
                page.insert_textbox(
                    pymupdf.Rect(35, 35, 560, 800),
                    "\n".join(lines[start : start + 52]),
                    fontsize=9,
                    fontname="cour",
                )
            content = pdf.tobytes()
            pdf.close()
            return Response(
                content,
                media_type="application/pdf",
                headers={"Content-Disposition": f'attachment; filename="{case.id}.pdf"'},
            )
        raise HTTPException(422, "Supported formats: csv, pdf")

    return api
