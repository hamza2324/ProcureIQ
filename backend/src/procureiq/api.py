import hashlib
import io
from decimal import Decimal
from pathlib import Path, PurePath
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from procureiq.extraction import MAX_BYTES, Extracted, extract
from procureiq.investigation import investigate
from procureiq.operations import Resource, operations_router, policy_findings
from procureiq.providers import TextProvider
from procureiq.reconciliation import reconcile
from procureiq.records import AccessKey, AuditEvent, Case, Document
from procureiq.storage import LocalStorage


class CaseInput(BaseModel):
    document_ids: list[str] = Field(min_length=1, max_length=30)


class ReviewInput(BaseModel):
    action: Literal["confirm", "reject", "escalate", "request_evidence"]
    note: str = Field(min_length=1, max_length=2000)


class CorrectionInput(BaseModel):
    extracted: Extracted
    note: str = Field(min_length=1, max_length=2000)


def router(engine, settings, desktop):
    api = APIRouter(prefix="/api/v1")
    bearer = HTTPBearer(auto_error=False)
    storage = LocalStorage(settings.storage_root)

    def session():
        with Session(engine) as db:
            yield db

    def access(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
        db=Depends(session),
    ):
        if credentials is None:
            local = desktop.resolve(request)
            if local:
                return local
            raise HTTPException(401, "Access key required")
        key = db.get(AccessKey, hashlib.sha256(credentials.credentials.encode()).hexdigest())
        if not key:
            raise HTTPException(401, "Invalid access key")
        return key

    def require(key, roles):
        if key.role not in roles:
            raise HTTPException(403, "Role cannot perform this action")

    def owned(db, model, identifier, key):
        obj = db.scalar(
            select(model).where(model.id == identifier, model.workspace_id == key.workspace_id)
        )
        if obj is None:
            raise HTTPException(404, "Record not found")
        return obj

    def audit(db, key, action, detail):
        db.add(
            AuditEvent(workspace_id=key.workspace_id, actor=key.name, action=action, detail=detail)
        )

    def doc_json(doc):
        return {
            "id": doc.id,
            "filename": doc.filename,
            "sha256": doc.sha256,
            "status": doc.status,
            "media_type": doc.media_type,
            "extracted": doc.extracted,
            "pages": doc.pages,
        }

    def case_json(case):
        return {
            "id": case.id,
            "document_ids": case.document_ids,
            "result": case.result,
            "review_state": case.review_state,
            "investigation": case.investigation,
        }

    @api.get("/me")
    def me(key=Depends(access)):
        return {"name": key.name, "role": key.role, "workspace_id": key.workspace_id}

    @api.get("/documents")
    def documents(key=Depends(access), db=Depends(session)):
        return [
            doc_json(d)
            for d in db.scalars(
                select(Document)
                .where(Document.workspace_id == key.workspace_id)
                .order_by(Document.created_at.desc())
                .limit(200)
            )
        ]

    @api.post("/documents", status_code=201)
    def upload(file: UploadFile = File(...), key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "analyst"})
        content = file.file.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise HTTPException(413, "File exceeds 10 MiB")
        digest = hashlib.sha256(content).hexdigest()
        if db.scalar(
            select(Document).where(
                Document.workspace_id == key.workspace_id, Document.sha256 == digest
            )
        ):
            raise HTTPException(409, "Exact duplicate file in this workspace")
        try:
            media, pages, extracted = extract(content, ocr_enabled=settings.ocr_enabled)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        storage.put(content)
        filename = PurePath((file.filename or "document").replace("\\", "/")).name[:200]
        doc = Document(
            workspace_id=key.workspace_id,
            filename=filename,
            sha256=digest,
            media_type=media,
            pages=pages,
            extracted=extracted,
            status="review_required" if extracted["warnings"] else "extracted",
        )
        db.add(doc)
        try:
            db.flush()
            audit(db, key, "document.uploaded", {"document_id": doc.id, "sha256": digest})
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Duplicate upload") from exc
        return doc_json(doc)

    @api.get("/documents/{identifier}")
    def document(identifier: str, key=Depends(access), db=Depends(session)):
        return doc_json(owned(db, Document, identifier, key))

    @api.post("/samples/partial-delivery")
    def sample(key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "analyst"})
        root = Path(__file__).resolve().parents[3] / "datasets/synthetic/partial_delivery"
        records = []
        for path in sorted(root.glob("*.pdf")):
            content = path.read_bytes()
            digest = hashlib.sha256(content).hexdigest()
            existing = db.scalar(
                select(Document).where(
                    Document.workspace_id == key.workspace_id, Document.sha256 == digest
                )
            )
            records.append(
                doc_json(existing)
                if existing
                else upload(UploadFile(filename=path.name, file=io.BytesIO(content)), key, db)
            )
        if len(records) != 3:
            raise HTTPException(503, "Sample documents are not available")
        return records

    @api.get("/documents/{identifier}/original")
    def original(identifier: str, key=Depends(access), db=Depends(session)):
        doc = owned(db, Document, identifier, key)
        return Response(
            storage.get(doc.sha256),
            media_type=doc.media_type,
            headers={"Content-Disposition": "inline", "Cache-Control": "no-store"},
        )

    @api.post("/documents/{identifier}/correct")
    def correct(identifier: str, body: CorrectionInput, key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "reviewer"})
        doc = owned(db, Document, identifier, key)
        before = doc.extracted
        after = body.extracted.model_dump(mode="json")
        # Evidence pointers always describe the original source, never reviewer assertions.
        after["field_evidence"] = before["field_evidence"]
        if len(after["lines"]) != len(before["lines"]):
            raise HTTPException(422, "This correction form preserves existing line count")
        for index, line in enumerate(after["lines"]):
            line["evidence"] = before["lines"][index]["evidence"]
        after["manual_revision"] = True
        doc.extracted = after
        doc.status = "manually_corrected"
        audit(
            db,
            key,
            "document.corrected",
            {"document_id": identifier, "note": body.note, "before": before, "after": after},
        )
        for case in db.scalars(select(Case).where(Case.workspace_id == key.workspace_id)):
            if identifier in case.document_ids:
                case.review_state = "stale_requires_recalculation"
                case.investigation = {}
        db.commit()
        return doc_json(doc)

    @api.delete("/documents/{identifier}", status_code=204)
    def delete(identifier: str, key=Depends(access), db=Depends(session)):
        require(key, {"administrator"})
        doc = owned(db, Document, identifier, key)
        cases = db.scalars(select(Case).where(Case.workspace_id == key.workspace_id))
        if any(identifier in case.document_ids for case in cases):
            raise HTTPException(409, "Document is referenced by a case")
        db.delete(doc)
        audit(db, key, "document.deleted", {"document_id": identifier})
        db.commit()
        # Content blobs are retained for integrity/audit; retention GC is separate.
        return Response(status_code=204)

    @api.get("/cases")
    def cases(key=Depends(access), db=Depends(session)):
        return [
            case_json(c)
            for c in db.scalars(
                select(Case).where(Case.workspace_id == key.workspace_id).limit(200)
            )
        ]

    @api.post("/cases", status_code=201)
    def create_case(body: CaseInput, key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "analyst"})
        if len(set(body.document_ids)) != len(body.document_ids):
            raise HTTPException(422, "Repeated document selection")
        docs = [owned(db, Document, i, key) for i in body.document_ids]
        policy = db.scalar(
            select(Resource)
            .where(Resource.workspace_id == key.workspace_id, Resource.kind == "policy")
            .order_by(Resource.created_at.desc())
            .limit(1)
        )
        case = Case(
            workspace_id=key.workspace_id,
            document_ids=body.document_ids,
            result=policy_findings(
                reconcile(
                    docs,
                    price_tolerance=Decimal(policy.payload["price_tolerance"])
                    if policy
                    else Decimal("0.01"),
                ),
                docs,
                policy,
            ),
        )
        db.add(case)
        db.flush()
        audit(db, key, "case.reconciled", {"case_id": case.id, "status": case.result["status"]})
        db.commit()
        return case_json(case)

    @api.post("/cases/{identifier}/investigate")
    def investigation(
        identifier: str, live: bool = False, key=Depends(access), db=Depends(session)
    ):
        require(key, {"administrator", "analyst", "reviewer"})
        case = owned(db, Case, identifier, key)
        if case.review_state == "stale_requires_recalculation":
            raise HTTPException(409, "Recalculate this case after document corrections")
        if live:
            if not settings.live_ai_enabled:
                raise HTTPException(409, "Live inference is disabled by the operator")
            try:
                case.investigation = TextProvider(
                    settings.provider_url,
                    settings.provider_model,
                    settings.provider_api_key,
                    enabled=True,
                ).recommend(case.result)
            except (ValueError, KeyError, httpx.HTTPError) as exc:
                raise HTTPException(
                    502, "Provider returned an invalid or ungrounded recommendation"
                ) from exc
        else:
            snapshot = [
                {"id": d.id, "extracted": d.extracted, "pages": d.pages}
                for d in [owned(db, Document, i, key) for i in case.document_ids]
            ]
            policy_id = case.result.get("policy_version")
            policy = owned(db, Resource, policy_id, key).payload if policy_id else None
            case.investigation = investigate(case.result, snapshot, [policy] if policy else [])
        audit(
            db, key, "case.investigated", {"case_id": case.id, "mode": case.investigation["mode"]}
        )
        db.commit()
        return case_json(case)

    @api.post("/cases/{identifier}/recalculate")
    def recalculate(identifier: str, key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "reviewer", "analyst"})
        case = owned(db, Case, identifier, key)
        previous = case.result
        docs = [owned(db, Document, i, key) for i in case.document_ids]
        policy = db.scalar(
            select(Resource)
            .where(Resource.workspace_id == key.workspace_id, Resource.kind == "policy")
            .order_by(Resource.created_at.desc())
            .limit(1)
        )
        case.result = policy_findings(
            reconcile(
                docs,
                price_tolerance=Decimal(policy.payload["price_tolerance"])
                if policy
                else Decimal("0.01"),
            ),
            docs,
            policy,
        )
        case.review_state = "pending"
        case.investigation = {}
        audit(
            db,
            key,
            "case.recalculated",
            {"case_id": identifier, "before": previous, "after": case.result},
        )
        db.commit()
        return case_json(case)

    @api.post("/cases/{identifier}/review")
    def review(identifier: str, body: ReviewInput, key=Depends(access), db=Depends(session)):
        require(key, {"administrator", "reviewer"})
        case = owned(db, Case, identifier, key)
        if case.review_state == "stale_requires_recalculation":
            raise HTTPException(409, "Recalculate this case after document corrections")
        case.review_state = body.action
        audit(db, key, "case.reviewed", {"case_id": case.id, **body.model_dump()})
        db.commit()
        return case_json(case)

    @api.get("/cases/{identifier}/report")
    def report(identifier: str, key=Depends(access), db=Depends(session)):
        import json

        case = owned(db, Case, identifier, key)
        return Response(
            json.dumps(
                {"schema_version": "1", "financial_approval": False, **case_json(case)}, indent=2
            ),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="case-{case.id}.json"'},
        )

    @api.get("/audit")
    def events(key=Depends(access), db=Depends(session)):
        return [
            {
                "id": e.id,
                "actor": e.actor,
                "action": e.action,
                "detail": e.detail,
                "created_at": e.created_at.isoformat(),
            }
            for e in db.scalars(
                select(AuditEvent)
                .where(AuditEvent.workspace_id == key.workspace_id)
                .order_by(AuditEvent.created_at.desc())
                .limit(200)
            )
        ]

    api.include_router(operations_router(engine, access, require, owned))
    return api
