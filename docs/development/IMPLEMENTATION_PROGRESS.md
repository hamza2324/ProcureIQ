# Implementation progress - 2026-12-06

Overall: PARTIAL. The mandatory native-PDF upload-to-report vertical slice is
IMPLEMENTED AND VERIFIED. The original complete platform remains unfinished.

| Requirement | Status | Source / evidence | Remaining limits |
|---|---|---|---|
| Foundation preservation | IMPLEMENTED AND VERIFIED | Original nine tests still pass | None for existing contracts |
| Atomic storage | IMPLEMENTED AND VERIFIED | storage.py; concurrent-write/tamper tests | Trusted local root; hard-link support; no retention GC |
| Readiness revision check | IMPLEMENTED AND VERIFIED | main.py requires revision 0002 | Required revision is code-pinned |
| HTTPX warning | IMPLEMENTED AND VERIFIED | httpx2 installed; tests have no old deprecation | Track upstream changes |
| React frontend and typed API | IMPLEMENTED AND VERIFIED | apps/web/src; 3 Playwright tests | PDF chunk is large; component split pending |
| Branding/responsive UI | PARTIAL | Actual desktop/mobile screenshots | Full keyboard/accessibility audit not done |
| Local startup | IMPLEMENTED AND VERIFIED | Ports 8001 and 5173; real HTTP/browser tests | PowerShell convenience helper not independently smoke-tested |
| Authentication/RBAC | PARTIAL | AccessKey, router access/require; auth failure tests | No key expiry, rotation UI, user accounts or SSO |
| Workspace isolation | IMPLEMENTED AND VERIFIED | Scoped document/case/audit queries; cross-workspace tests | Local filesystem/service owner remains trusted |
| Secure ingestion | PARTIAL | Signature, byte/page/image limits; API tests | No parsing sandbox, ingress rate limit, multipart request cap or malware scanner |
| Persistent documents/evidence | IMPLEMENTED AND VERIFIED | Document JSON extraction and page blocks | Not separate page/evidence tables |
| Processing jobs | NOT IMPLEMENTED | Synchronous extraction only | Need persistent queued jobs, retries and recovery |
| Native PDF extraction | IMPLEMENTED AND VERIFIED | extraction.py; actual PDF tests | Known labeled forms and pipe-separated rows only |
| PNG/JPEG scans | PARTIAL | Validation/persistence; OCR-required status | No recognized scan text |
| PaddleOCR/Docling/OpenCV | NOT IMPLEMENTED | No adapter or models installed | Must evaluate CPU/model compatibility and licenses |
| Classification/structured fields | PARTIAL | Pydantic schemas and rules | No arbitrary-layout or multilingual accuracy claim |
| Deterministic reconciliation | PARTIAL | reconciliation.py; 6 scenarios and boundary tests | Exact normalized SKU; no fuzzy/global assignment, split SKU resolution or credits |
| Supplier resolution | PARTIAL | Normalized-name equality | No tax-ID/alias/fuzzy resolution |
| Duplicate detection | PARTIAL | Workspace hash rejection; selected invoice identifiers | No global near-duplicate search or measured PR/F1 |
| Policies/anomalies/quotation | NOT IMPLEMENTED | Arithmetic rules only | No configurable policy engine, RFQ or ranking |
| LangGraph | PARTIAL | Typed graph, conditional route, recursion budget | Deterministic offline only; no tool registry, live inference, timeout/checkpoint system |
| Live provider/multimodal | NOT IMPLEMENTED | Explicitly disabled | No paid calls made |
| Human review | PARTIAL | Confirm/reject/escalate/request evidence; notes/audit | No assignments or concurrent-review conflict control |
| Correction/recalculation | IMPLEMENTED AND VERIFIED | API history/evidence regression test; connected UI | Existing line count retained; correction UI lacks browser-specific test |
| JSON reports | IMPLEMENTED AND VERIFIED | Authenticated persisted case download; browser test | CSV/PDF/ERP schemas not implemented |
| Synthetic dataset | PARTIAL | 18 PDF + 18 PNG; 6 development scenarios | One layout, one supplier, no held-out split or 300-document corpus |
| Evaluation | PARTIAL | benchmarks/development-results.json | No general extraction accuracy or confidence calibration |
| AgentGuard | IMPLEMENTED AND VERIFIED | Real assess() at pinned commit; 8/8 defects detected | Imported observations, no semantic judge, no stochastic evaluation |
| Security tests | PARTIAL | Auth/isolation, malformed input, prompt text, atomic writes | Full threat/performance/penetration assessment outstanding |
| Python/TS builds | IMPLEMENTED AND VERIFIED | uv build; npm run build | Python static type checker and Vitest pending |
| PostgreSQL/Redis/MinIO | NOT IMPLEMENTED | SQLite verified | Do not advertise untested adapters |
| Docker | ENVIRONMENT BLOCKED | Dockerfile/Compose authored | Docker executable unavailable; no container test |
| GitHub/CI/Pages | IMPLEMENTED AND VERIFIED | Public URL HTTP 200; Pages run 47629322948; full CI run 47629816369 passed | No finished-platform release; deployment is read-only recorded evidence |
| Portfolio docs | PARTIAL | Learning guide, handoff, source screenshots | Full original diagram/interview/marketing deliverables still require expansion |

## Test and benchmark evidence

27 backend tests, 92% statement coverage. 3 Playwright Chromium tests passed.
AgentGuard baseline 8/8; all 8 controlled candidate defects detected. Development
fixtures: 6/6 case classifications and 5/5 applicable amount differences passed.
Measured extraction/reconciliation runtime is in benchmarks/development-results.json;
it excludes HTTP, disk ingestion, OCR and model inference. It is not a load benchmark.

## Fixes and observed failures

A concurrent-write test found a Windows path-resolution race; creating and resolving
the shard directory before atomic publication fixed it. A PowerShell text encoding
conversion damaged UI separators; UTF-8 writes and a browser recheck fixed it.
The expanded tests and frontend builds now pass. A large Vite bundle warning remains.

## Next implementation step

Add bounded persistent processing jobs and a verified CPU OCR adapter, then evaluate
native/scanned mixed inputs on independently held-out layouts. Follow with stronger
identity (expiry/rotation/user membership), sandboxed parsing, configurable policies,
fuzzy matching with ambiguity review, genuine authorized agent tools and provider
capability checks. Do not rewrite the working vertical slice. Docker is optional.
The Sites skill is now available and was read; its prior absence is not a blocker.

Latest code test count: 27 backend tests, 92% statements. CI cache-lock cleanup failure fixed and replacement run verified successful. See VERIFICATION.md.
