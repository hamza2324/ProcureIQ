# ADR 001: CPU-first modular foundation

Date: 2026-12-06. Status: accepted for the foundation; revisit as workflows mature.

## Context and environment

The initial workspace was empty. Available: Python 3.12.10, Node 24.20.0,
npm 11.19.0, Git 2.56.0, GitHub CLI authenticated as hamza2324, uv,
Intel i7-8665U with 8 logical processors, approximately 15.2 GiB RAM,
Intel UHD Graphics 620. Docker is not installed. No GPU acceleration was tested.
Python 3.11 and 3.15 are also present; this project explicitly pins 3.12.

## Decisions

Use a modular monolith. FastAPI provides typed HTTP contracts and generated
OpenAPI. Pydantic Settings provides environment-based configuration. SQLAlchemy
2.0 provides a database boundary and Alembic provides explicit migrations.
SQLite is the only verified database; PostgreSQL remains the intended full-stack
target, requiring a driver, deployment configuration, and integration tests.

Use an internal storage Protocol and content-addressed filesystem implementation.
Original filenames never become paths. Reads verify SHA-256 integrity. The adapter
is not yet crash-safe or a secure multi-tenant document service. Authorization,
streaming size limits, recovery, and object metadata belong to later ingestion work.

Keep schema changes out of application startup. Readiness checks database access
and the migration tables; it does not yet compare the current revision with head.

Use Python 3.12 for broad document-library compatibility. Heavy OCR/layout models
are not installed until adapters, license checks, and CPU smoke tests justify them.
No Urdu capability is claimed. No provider or model capability is assumed.

## Dependency strategy

Root pyproject.toml owns the Python workspace. uv.lock pins the actual dependency
resolution and .python-version pins the interpreter. CI uses `uv sync --locked`.
Direct requirements constrain major versions; SQLAlchemy remains on 2.0.
Run tests before updating the lock. No frontend dependency tree is present yet.

Official sources consulted before installation:

- https://fastapi.tiangolo.com/deployment/versions/
- https://docs.sqlalchemy.org/en/20/core/constraints.html
- https://vite.dev/guide/

The installed versions and complete transitive dependencies are in uv.lock.
The environment resolved current compatible packages; compatibility evidence is
the executed Python 3.12 tests, not an assumption from package version numbers.

## Planned boundaries

Ingestion -> evidence-bearing extraction -> normalization -> deterministic Decimal
reconciliation -> bounded investigation -> human review -> export.
LLMs will not calculate financial totals or authorize payments. Extraction
confidence will be separate from business validity. Document text will be untrusted
data, never executable policy or privileged instructions.

LangGraph, PaddleOCR, Docling, Redis, MinIO, pgvector, live providers, and telemetry
are not installed. Their selection requires a demonstrated workflow need.
No empty modules were created to imply implementation.
