# ProcureIQ current handoff

Date: 2026-12-06. Overall platform: PARTIAL. Native-PDF upload-to-report vertical
slice: IMPLEMENTED AND VERIFIED. This supersedes the earlier foundation-only handoff.

## Delivered application

A local React/TypeScript application connects to FastAPI and SQLite. An operator
provisions a workspace access key, then an analyst uploads real synthetic procurement
PDFs. The application validates them, extracts native text/coordinates and typed
fields, preserves original blobs, reconciles the documents, displays evidence-backed
financial differences, runs an offline LangGraph investigation, records a human
review and downloads a persisted JSON report. Corrections retain earlier values,
mark affected cases stale and support explicit recalculation.

The mandatory example is verified: 100 ordered at PKR 500, 95 received and 100 billed
produces five unmatched units and PKR 2,500.00 unsupported by receipt evidence.
This is a potential discrepancy, not an asserted loss or fraud determination.

## Source map

- `backend/src/procureiq/config.py`, `database.py`, `main.py`: settings, SQLAlchemy
  engine, application factory, readiness revision/CORS and request headers.
- `records.py`: hashed access keys, workspace-scoped documents, cases and audit.
- `api.py`: authentication/role boundaries; ingestion, evidence download, correction,
  reconciliation, investigation, review, recalculation and JSON reporting routes.
- `storage.py`: SHA-256 verified blobs with temporary-write/fsync/atomic hard-link publication.
- `extraction.py`: Pydantic contracts, native PDF block extraction, known-form rules.
- `reconciliation.py`: deterministic identity/reference/SKU and financial checks.
- `investigation.py`: typed offline LangGraph and conditional human-review routing.
- `bootstrap.py`: explicit local operator workspace/key provisioning.
- `backend/migrations/versions/0002_procurement.py`: reversible procurement schema.
- `apps/web/src/App.tsx`, `api.ts`, `App.css`: connected UI, typed client and design system.
- `scripts/generate_fixtures.py`, `evaluate.py`, `publish_demo.py`: genuine artifacts,
  development measurements and recorded demo generation.
- `integrations/agentguard/evaluate.py`: actual external assessment SDK integration.
- `.github/workflows/ci.yml`, `pages.yml`: backend/AgentGuard/browser checks and static deployment.
- `infrastructure/Dockerfile`, `docker-compose.yml`: future container profile, unverified.

## Algorithms and persistence

Text extraction uses real PyMuPDF page block coordinates. Rules parse explicit labels
and pipe-separated rows; missing values stay missing. PNG/JPEG and image-only PDFs
are accepted as sources but require OCR/manual review. No scan text is invented.

Supplier names and SKUs use normalized exact equality. Invoice/receipt PO references
must equal the selected PO identifier. Multiple receipts and partial invoices are
summed per SKU. Ambiguous PO assignments, mismatched identities/currencies, arithmetic
errors, missing records and selected duplicate invoice identifiers produce findings.
Amounts use Decimal; unsupported quantity is max(0, billed - received), multiplied
by PO unit price and rounded HALF_UP to two decimals. PKR, USD, EUR and GBP are
supported; no currency conversion exists. Fuzzy/global line assignment is absent.

SQLite stores workspaces, access-key digests/roles, document JSON/pages, cases with
selected document IDs/results, and audit events. Original blobs live on disk under
SHA-256 keys. Page/extraction/evidence JSON is not separately normalized. Important
review/correction/result transitions commit audit events within the same transaction.
Source bytes and evidence pointers stay immutable. There is no background job table,
cryptographic audit chain or optimistic reviewer conflict detection.

The LangGraph has gather_evidence, recommend, validate and conditional human_review
nodes with recursion limit eight. It is deterministic offline execution, not an LLM.
There is no general tool registry, durable checkpoint, provider adapter or payment tool.

## Actual verification

- 27 Pytest tests passed, 92% statement coverage on Python 3.12.
- Three Chromium tests passed: actual PDF upload/evidence/reconciliation/investigation/
  review/report/audit, mobile landing, and static demo with backend requests blocked.
- Ruff lint/format, Python source/wheel build and TypeScript/Vite build passed.
- Dataset: 18 native PDFs plus 18 scanned PNG counterparts, six development scenarios,
  one supplier and one layout. No held-out extraction accuracy claim.
- Six expected case statuses and five applicable financial amount comparisons passed.
  Development runtime is recorded in `benchmarks/development-results.json`; it is not
  an OCR/HTTP/load benchmark.
- Real AgentGuard commit `00fcf407e16689756770ae023878808f449460b9`: eight observed
  baseline cases passed and eight controlled defects were detected. Results are
  imported-evidence assertions, not semantic judging or production certification.
- npm production audit reported zero vulnerabilities at verification time. Full
  Python dependency vulnerability/SBOM assessment remains outstanding.

Actual screenshots are under `docs/screenshots`: operations, evidence, reconciliation,
mobile and public-demo. They are real browser captures, not mockups.

## GitHub and deployment

Repository: https://github.com/hamza2324/ProcureIQ . Branch: main.
Implementation commits: f6fa3da (backend/fixtures/evaluation), cb65bc5 (connected UI),
3c64e5e (CI/Pages/container profile/license), 414ddb7 (CI cache fix),
d484a6d (explicit price rounding). Documentation follows; use
`git log -1 --oneline` for current HEAD without a self-referential hash.

Verified public URL: https://hamza2324.github.io/ProcureIQ/ . Pages run 47629322948
passed. An actual Chromium visit returned HTTP 200, opened the recorded partial-
delivery case showing PKR 2500.00, and reported no page errors. Public source contains
only synthetic JSON/PDFs and no private backend keys. It is read-only recorded output,
not live OCR, extraction, backend processing, AI inference or browser-local calculation.
Full Application checks run 47629816369 passed after resolving a cache-lock cleanup failure; detailed evidence is in VERIFICATION.md. No release tag.

## Local execution

Use README's two-terminal Windows setup. Backend port 8001; Vite port 5173. Run
migrations before provisioning. A key is generated into an ignored local file and
entered in the UI. No shared credentials, paid APIs, model downloads or Docker are
needed. Keys remain in browser memory. Never commit `data` or `.env`.

## Security and limitations

Private route queries are workspace-filtered; role and cross-workspace tests pass.
This remains local development with synthetic files: parser sandboxing, ingress
resource controls, token expiry/rotation/user management, tenant storage encryption,
retention GC, distributed workers, backup/recovery and production deployment hardening
are unfinished. The current public static demo is safe to publish because it contains
fictional fixtures and no running private backend.

Current combined application uses AGPL-3.0-only because of PyMuPDF. Earlier MIT
foundation notices are retained separately. Third-party license inventories and
release review limits are in docs/development/THIRD_PARTY.md. Docker is unavailable;
container files have not been executed. Vite reports a large PDF.js bundle warning.

Still required: genuine OCR, Docling/layout tables, multimodal/live provider adapters,
more comprehensive LangGraph authorized tools/checkpoints/timeouts, independent
held-out datasets, fuzzy matching and aliases, configurable policies, supplier/RFQ
workflows, persistent jobs, normalized evidence tables, PostgreSQL, CSV/PDF/ERP
exports, Python static typing, frontend unit tests and full accessibility testing.

## Accurate portfolio wording

Built a procurement reconciliation application with native PDF source evidence,
Decimal-based three-way matching, workspace-scoped API access and audited human
review/corrections. Verified 27 backend tests and three Chromium workflows; integrated
AgentGuard to detect eight controlled behavioral regressions. Live LLM/OCR capabilities
remain future work. Do not claim enterprise adoption, real savings or general accuracy.

Next implementation: bounded persistent processing jobs and a CPU OCR adapter tested
on independently held-out layouts, followed by stronger identity and parsing isolation.
