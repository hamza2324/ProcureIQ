# ProcureIQ

**Every document understood. Every discrepancy explained.**

An evidence-first procurement reconciliation application. Upload a purchase order,
invoice and goods received note; inspect extracted source blocks; compare ordered,
received and billed quantities; investigate exceptions; record a human review; and
export the persisted case as JSON.

**Status: verified native-PDF vertical slice, not the complete planned platform.**
Extraction currently uses deterministic rules for labeled forms and pipe-separated
line rows. OCR, Docling, arbitrary layout extraction and live LLMs are not implemented.
LangGraph investigation is explicitly deterministic offline execution.

## Local development (Windows PowerShell)

Requires Python 3.12, uv, Node 24 and npm. Docker is unnecessary.

```powershell
uv sync --locked --python 3.12
New-Item -ItemType Directory -Force data
uv run alembic upgrade head
uv run python -m procureiq.bootstrap --name 'Local demo' --output data/local-access.txt
uv run uvicorn procureiq.main:app --host 127.0.0.1 --port 8001
```

In a second terminal:

```powershell
npm.cmd ci --prefix apps/web
npm.cmd run dev --prefix apps/web -- --host 127.0.0.1 --port 5173
```

Open http://127.0.0.1:5173/ProcureIQ/#/app. Paste the key from
`data/local-access.txt` into the local workspace form. This is a private local
secret file, not a shared demo password; do not commit or share it. The provisioning
command creates a new workspace and refuses to overwrite an existing key file.
Alternatively run `powershell -ExecutionPolicy Bypass -File scripts/dev.ps1`.
That helper starts a hidden backend process and runs the frontend in the terminal.
Stop the backend process separately when finished.

The Vite development proxy forwards `/api` to port 8001. Optional frontend/backend
settings are documented in the two `.env.example` files. Use explicit CORS origins
for direct backend URLs. FastAPI OpenAPI: http://127.0.0.1:8001/docs.

Upload the three PDFs in `datasets/synthetic/partial_delivery`. Select them in the
inbox, reconcile, then open Reconciliation. The result is **5 unmatched units and
PKR 2,500.00** unsupported by receipt evidence. Click a document to inspect its
original PDF; click extracted fields or source blocks to highlight evidence.

## Verified functionality

- PDF/PNG/JPEG signature checks, 10 MiB file limit, 30-page PDF limit, image limits.
- SHA-256 duplicate-file rejection, atomic blob publication, read integrity checks.
- Native PDF text and real bounding boxes; unknown/scanned documents require review.
- Workspace-scoped bearer access keys, server-side role checks and private downloads.
- Persistent extraction, cases, review actions, corrections, previous values and audit.
- Decimal SKU matching, partial invoices, multiple receipts, missing documents,
  supplier/reference/currency conflicts, price/quantity/total checks, duplicate invoice
  identifiers within selected records. Ambiguities enter review.
- Offline LangGraph evidence gathering, recommendation validation and review routing.
- Actual AgentGuard Python assessment integration with controlled-defect checks.
- React/TypeScript inbox, PDF.js evidence viewer, reconciliation, review, audit and reports.

A case marked MATCHED does not authorize payment. Corrections mark related cases
stale; recalculate before further investigation or review. Source PDF bytes remain
unchanged; audit records retain original and corrected fields. Reviewer assertions
must not be confused with values observed in highlighted source blocks.

## Public demonstration

Use **Explore recorded synthetic case** on the landing page. The static build reads
published output from `scripts/publish_demo.py`, including original synthetic PDFs.
It performs no live extraction, backend calls, OCR or LLM inference. Mutating actions
are disabled. It is not an ERP or a production financial service.

GitHub Pages deployment status and URL are recorded in
[verification](docs/development/VERIFICATION.md); do not infer deployment from this README.

## Actual engineering results

- 27 backend tests passed; 92% backend statement coverage on Python 3.12.
- 3 Chromium browser tests passed: real upload-to-report workflow, mobile landing,
  and static recorded demo with API requests blocked.
- Python package and TypeScript/Vite production builds passed.
- 18 native PDF fixtures and 18 scanned PNG counterparts; 6 development scenarios.
- 6/6 scenario statuses and 5/5 applicable financial differences matched expectations.
- AgentGuard: 8/8 baseline observations passed; 8/8 controlled defects detected.
- npm production audit: zero reported vulnerabilities at verification time.

These are small known-layout development fixtures, not held-out extraction accuracy,
production reliability, fraud detection performance or measured business savings.
See [measured results](benchmarks/development-results.json).

## Reproduce checks

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest --cov=procureiq --cov-report=term-missing
uv build
npm.cmd run build --prefix apps/web
uv run python scripts/evaluate.py
```

Browser checks require the documented services, a fresh provisioned workspace key
in `data/browser-access.txt`, and Chromium:

```powershell
npx.cmd --prefix apps/web playwright install chromium
Set-Location apps/web
npx.cmd playwright test tests/workflow.spec.ts --workers=1 --reporter=line
```

AgentGuard: clone `hamza2324/agentguard` into the ignored `data/agentguard-ref`, check
out commit `00fcf407e16689756770ae023878808f449460b9`, then run:
`uv run python integrations/agentguard/evaluate.py --checkout data/agentguard-ref`.
CI checks out that exact revision. Observations are imported evidence, not an LLM judge.

## Architecture and limitations

FastAPI modular monolith -> SQLAlchemy/SQLite metadata -> content-addressed local
blobs -> PyMuPDF evidence extraction -> deterministic reconciliation -> bounded
LangGraph offline investigation -> human review -> JSON report. No microservices,
Redis, vector database or cloud provider is required.

Synchronous document parsing is bounded but not sandboxed; files must remain local
synthetic test data. Access keys have no expiry or web-based user administration.
Pages and extraction are JSON within document rows, not separate normalized tables.
Audit history is application-maintained, not cryptographically tamper-proof.
Background workers, OCR, provider adapters, fuzzy assignment, configurable policies,
quotation comparison, held-out evaluation, PostgreSQL, retention GC, CSV/PDF exports,
Vitest and type-checking of Python remain outstanding. Do not expose this development
backend publicly. Docker files exist; container execution is **unverified**.

## Documentation and screenshots

- [Feature tracker](docs/development/IMPLEMENTATION_PROGRESS.md)
- [Verification evidence](docs/development/VERIFICATION.md)
- [Architecture](docs/architecture/WORKFLOWS.md)
- [Security boundary](docs/security/THREAT_MODEL.md)
- [Learning and source walkthrough](docs/portfolio/PERSONAL_LEARNING_GUIDE.md)
- [Handoff](docs/portfolio/FINAL_HANDOFF.md)

![Actual reconciliation workspace](docs/screenshots/reconciliation.png)

## License

Current combined application: **AGPL-3.0-only**, reflecting PyMuPDF's AGPL/commercial
licensing. Earlier MIT foundation commits retain their original notices. Copyright
2026 Hamza Jadoon. Third-party components retain their licenses; see
[license notes](docs/development/THIRD_PARTY.md). No paid or proprietary model weights
or external procurement datasets are distributed.
