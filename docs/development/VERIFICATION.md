# Verification record — 2026-12-06

Executed locally on Windows, Python 3.12.10, from repository root:

| Command / check | Actual result |
|---|---|
| `uv sync --python 3.12` | PASS; isolated .venv, locked resolution |
| `uv run ruff check .` | PASS |
| `uv run ruff format --check .` | PASS; 16 Python files checked including virtualenv tooling discovered by formatter |
| `uv run pytest --cov=procureiq --cov-report=term-missing` | PASS; 9 tests, 97% statements |
| `uv build` | PASS; wheel and source distribution built |
| `uv run alembic upgrade head` | PASS; local SQLite database migrated |
| `uv run uvicorn procureiq.main:app --host 127.0.0.1 --port 8000` | PASS; actual HTTP server started |
| HTTP GET `/api/v1/health/live` | PASS; `{"status":"ok","service":"procureiq"}` |
| HTTP GET `/api/v1/health/ready` | PASS; `{"status":"ready"}` |
| Storage invalid paths / integrity / immutable collision | PASS; unit tests |
| Migration upgrade, repeat upgrade, downgrade | PASS; isolated test database |
| PostgreSQL / Docker | NOT VERIFIED; Docker unavailable, PostgreSQL not configured |
| Procurement acceptance scenario steps 2–21 | NOT VERIFIED; workflows not implemented |
| OCR / layout / live AI / LangGraph / AgentGuard | NOT VERIFIED; not implemented |
| Authentication / tenant isolation | NOT VERIFIED; not implemented |
| Frontend / browser / accessibility / Pages | NOT VERIFIED; frontend not implemented |

Coverage: 96 statements, 3 missed. Uncovered branches are DB connection failure and
resolved storage path escaping its root. Coverage does not establish full security.
Starlette emits an upstream HTTPX TestClient deprecation warning; tests pass.

Publication preflight: regex scan found no common GitHub/OpenAI token or private-key
signatures in source, docs, lockfile, or CI. This is a limited scan, not a guarantee.
No original uploaded procurement files or datasets exist. `data`, `.env`, `.venv`,
coverage and build outputs are excluded by .gitignore. Build outputs are under
60 KB each. No pre-existing Git history existed. License declarations for all 34
installed packages were inventoried in dependency-licenses.json; dependencies use
permissive licenses plus certifi's MPL-2.0. Dependencies are referenced, not vendored.
No model or dataset license issues apply because none are included. Comprehensive
vulnerability scanning and release license review remain pending.

## Remote publication verification

Repository created and pushed: https://github.com/hamza2324/ProcureIQ.
Foundation CI run 47625944674 passed on Ubuntu: locked install, Ruff lint/format,
nine tests with coverage gate, and package build. Verified using
`gh run watch 47625944674 --repo hamza2324/ProcureIQ --exit-status` (exit 0).
Run: https://github.com/hamza2324/ProcureIQ/actions/runs/47625944674.
GitHub reports a Node 20 deprecation annotation for checkout@v4/setup-uv@v6;
the runner used Node 24 successfully. Upgrade these actions in future maintenance.
No release or Pages deployment exists. Three initial logical commits were pushed;
this verification note follows as a documentation-only commit.

## Continuation checkpoint - 2026-12-06

The historical foundation results above are superseded by this expanded suite:

| Executed command / acceptance | Actual result |
|---|---|
| `uv run pytest -q --cov=procureiq --cov-report=term-missing --cov-report=xml` | PASS: 26 tests, 92% backend statement coverage |
| `uv run ruff check .` | PASS |
| `uv run ruff format --check .` | PASS |
| `uv build` | PASS: source distribution and wheel |
| `npm.cmd run build --prefix apps/web` | PASS: TypeScript and Vite; large PDF.js bundle warning |
| `npx.cmd playwright test tests/workflow.spec.ts --workers=1 --reporter=line` from apps/web | PASS: 3 Chromium tests |
| Start backend/frontend and actual browser upload | PASS: real multipart PDFs, extraction, persisted records |
| Required 100 ordered / 95 received / 100 billed case | PASS: 5 unmatched, PKR 2500.00, evidence references |
| Evidence/source inspection | PASS: actual PDF.js rendering and extracted field highlight |
| Offline LangGraph, review, report and audit UI | PASS in browser |
| Correction, history preservation, stale-case invalidation and recalculation | PASS in API regression test; UI connected, correction UI-specific browser test not yet added |
| Cross-workspace documents/originals/case/report | PASS: unowned references return 404 |
| Missing/invalid bearer key and auditor upload | PASS: 401 and 403 respectively |
| Invalid/malformed uploads, PDF page limit, image review path | PASS in API/unit tests |
| Concurrent blob writes and tamper detection | PASS; Windows resolution race found and fixed |
| `uv run python scripts/evaluate.py` | PASS: 6/6 known-layout status checks; 5/5 applicable numerical comparisons |
| `uv run python integrations/agentguard/evaluate.py --checkout data/agentguard-ref` | PASS: real SDK, 8/8 baseline, 8/8 controlled defects detected |
| `npm.cmd audit --prefix apps/web --omit=dev` | PASS: zero reported vulnerabilities at verification time |
| Public static demo, no API requests | PASS: browser test with API requests blocked |
| Pages workflow run 47629322948 | PASS |
| Actual deployed URL browser visit | HTTP 200, recorded PKR 2500.00 visible, no page errors |
| OCR/Docling/live LLM/general multimodal | NOT IMPLEMENTED |
| Docker/PostgreSQL/container execution | NOT VERIFIED |
| Python static type check, Vitest, full accessibility audit | NOT VERIFIED |

Verified public URL: https://hamza2324.github.io/ProcureIQ/ . Actual screenshot:
`docs/screenshots/public-demo.png`. The demo is explicitly recorded synthetic output,
not live extraction or inference. AgentGuard is pinned to
00fcf407e16689756770ae023878808f449460b9. Structured reports are in benchmarks/.

The pipeline now stores 18 native PDF and 18 scanned PNG fixtures across six
scenarios. Scans have no evaluated OCR text. No held-out split, confidence calibration,
semantic evidence scoring or production reliability results exist.

Publication inventory: source secret-pattern scan found no common GitHub/OpenAI key
or private-key signatures. Private keys/data/logs are ignored. npm and Python license
inventories are recorded. PyMuPDF AGPL/commercial licensing led to AGPL-3.0-only for
the combined application; no final release is created. Complete Python vulnerability
and distribution compliance audits remain outstanding.


### Final local suite and CI repair

After adding explicit HALF_UP price-variance rounding regression coverage, the
local suite passed **27 tests at 92% statement coverage**. This supersedes the
26-test count earlier in this checkpoint. No application tests failed remotely.

Expanded CI run 47629322892 failed in the setup-uv cache-pruning post-job step:
`uv cache prune --ci` timed out after 300 seconds waiting for the cache lock held
by the long-running uv server process. All lint, tests, builds, AgentGuard and
browser steps had passed. CI caching was disabled in 414ddb7; the replacement
Application checks run 47629816369 completed successfully. The CI server now
launches through .venv/bin/python directly to avoid holding a uv runtime lock.

Successful replacement: https://github.com/hamza2324/ProcureIQ/actions/runs/47629816369
Pages deployment: https://github.com/hamza2324/ProcureIQ/actions/runs/47629322948
The final documentation-only revision and direct server launch adjustment trigger
normal new runs; do not confuse their pending state with a failed application test.
