from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from procureiq.api import router
from procureiq.config import Settings
from procureiq.database import make_engine


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(app):
        yield
        engine.dispose()

    app = FastAPI(
        title="ProcureIQ",
        version="0.1.0.dev0",
        lifespan=lifespan,
        description="Native-PDF procurement reconciliation, source evidence and controlled human review. Live AI and OCR are not enabled.",
    )
    app.include_router(router(engine, settings))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Request-ID"] = str(uuid4())
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/v1/health/live")
    def live():
        return {"status": "ok", "service": "procureiq"}

    @app.get("/api/v1/health/ready")
    def ready():
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                tables = inspect(connection).get_table_names()
                if not {"workspaces", "alembic_version"}.issubset(tables):
                    return JSONResponse({"status": "not_ready"}, status_code=503)
                if connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalars().all() != ["0002"]:
                    return JSONResponse({"status": "not_ready"}, status_code=503)
        except SQLAlchemyError:
            return JSONResponse({"status": "not_ready"}, status_code=503)
        return {"status": "ready"}

    @app.get("/api/v1/capabilities")
    def capabilities():
        return {
            "stage": "native_pdf_vertical_slice",
            "financial_approval": False,
            "document_processing": True,
            "live_ai": False,
            "authentication": True,
        }

    return app


app = create_app()
