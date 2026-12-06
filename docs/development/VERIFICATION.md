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
