# ProcureIQ

Every document understood. Every discrepancy explained.

**Agentic Multimodal Document Intelligence & Procurement Reconciliation Engine**

**Development status: backend foundation only.** This repository is the beginning
of a procurement reconciliation platform, not a finished document AI product.
There is no upload API, OCR, AI inference, reconciliation, login, or frontend yet.
No financial approval or payment operation is available.

## Run locally

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/). From the repository root
in PowerShell:

```powershell
uv sync --locked --python 3.12
New-Item -ItemType Directory -Force data
uv run alembic upgrade head
uv run uvicorn procureiq.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs. Liveness is `/api/v1/health/live`;
readiness is `/api/v1/health/ready`. Readiness returns 503 before migrations.
The server binds to loopback intentionally: authentication is not implemented.
No credentials, model downloads, paid APIs, or Docker are needed.

Optional environment variables are listed in `.env.example`. The SQLite parent
directory must exist. Relative paths resolve from the current working directory.

## Verify

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest --cov=procureiq --cov-report=term-missing
uv build
```

Current verified results: 9 tests passed; 97% backend statement coverage on Windows
with Python 3.12.10. This is foundation coverage, not platform acceptance coverage.
There are zero procurement dataset records and no measured AI benchmark results.

## Implemented

- FastAPI health, migration-aware readiness, and explicit capability reporting.
- Pydantic environment configuration and request correlation headers.
- SQLAlchemy workspace schema and reversible Alembic migration.
- Local SHA-256 content-addressed storage with immutable writes and integrity checks.
- Locked Python dependencies, tests, formatting checks, and CI configuration.

The storage adapter is internal; it does not validate document formats or enforce
workspace access. Do not expose it directly to users.

## Engineering documentation

- [Progress and exact next tasks](docs/development/IMPLEMENTATION_PROGRESS.md)
- [Architecture decisions and dependency strategy](docs/architecture/ADR-001-foundation.md)
- [Threat model and security boundary](docs/security/THREAT_MODEL.md)
- [Verification and acceptance status](docs/development/VERIFICATION.md)
- [Current handoff](docs/portfolio/FINAL_HANDOFF.md)

Original code: MIT. Third-party dependencies retain their own licenses; see
[third-party notes](docs/development/THIRD_PARTY.md). No model weights or external
datasets are redistributed. A full dependency license audit is still pending.
