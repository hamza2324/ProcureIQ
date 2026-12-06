"""Persistent single-process CPU extraction queue with bounded retries."""

import threading
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from procureiq.extraction import extract
from procureiq.operations import Resource
from procureiq.records import AuditEvent, Case, Document
from procureiq.storage import LocalStorage


class Worker:
    def __init__(self, engine, settings):
        self.engine = engine
        self.settings = settings
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self.run, name="procureiq-extraction", daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join(timeout=5)

    def tick(self):
        with Session(self.engine) as db:
            job = db.scalar(
                select(Resource)
                .where(Resource.kind == "job", Resource.payload["status"].as_string() == "queued")
                .order_by(Resource.created_at)
                .limit(1)
            )
            if not job:
                return False
            before = dict(job.payload)
            job.payload = {**before, "status": "running", "attempts": before.get("attempts", 0) + 1}
            db.commit()
            try:
                doc = db.get(Document, before["document_id"])
                if doc is None or doc.workspace_id != job.workspace_id:
                    raise ValueError("Missing job document")
                _, pages, fields = extract(
                    LocalStorage(self.settings.storage_root).get(doc.sha256),
                    ocr_enabled=self.settings.ocr_enabled,
                )
                old = doc.extracted
                doc.pages = pages
                doc.extracted = fields
                doc.status = "review_required" if fields["warnings"] else "extracted"
                for case in db.scalars(select(Case).where(Case.workspace_id == doc.workspace_id)):
                    if doc.id in case.document_ids:
                        case.review_state = "stale_requires_recalculation"
                        case.investigation = {}
                db.add(
                    AuditEvent(
                        workspace_id=job.workspace_id,
                        actor="CPU worker",
                        action="document.reprocessed",
                        detail={"document_id": doc.id, "before": old, "after": fields},
                    )
                )
                job.payload = {
                    **job.payload,
                    "status": "succeeded",
                    "finished_at": datetime.now(UTC).isoformat(),
                }
            except Exception as exc:  # noqa: BLE001 -- bounded worker must record parser/model failures
                # Do not persist parser exception strings, which may include source text.
                db.rollback()
                job = db.get(Resource, job.id)
                job.payload = {**job.payload, "status": "failed", "error_type": type(exc).__name__}
            db.commit()
        return True

    def run(self):
        # Recover a task interrupted by a previous shutdown. One application process only.
        try:
            with Session(self.engine) as db:
                for job in db.scalars(
                    select(Resource).where(
                        Resource.kind == "job", Resource.payload["status"].as_string() == "running"
                    )
                ):
                    job.payload = {
                        **job.payload,
                        "status": "queued" if job.payload.get("attempts", 0) < 3 else "failed",
                    }
                db.commit()
        except SQLAlchemyError:
            pass
        while not self.stop_event.is_set():
            try:
                worked = self.tick()
            except SQLAlchemyError:
                worked = False
            if not worked:
                self.stop_event.wait(0.5)
