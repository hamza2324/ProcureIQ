# Personal learning guide

ProcureIQ helps an analyst compare what a company ordered, received and was billed.
The implemented example orders 100 valves at PKR 500, records 95 received, and bills
100. It reports five unsupported units and PKR 2,500, asks for evidence, and leaves
the business decision to a person. A discrepancy is not proof of fraud.

## Walk through the actual code

1. `scripts/generate_fixtures.py` writes fictional source PDFs and scan counterparts.
2. `bootstrap.py` creates a workspace and stores a hash of a random access key.
3. React's login form validates the key shape with Zod and checks `/me` with the API.
4. `apps/web/src/api.ts` attaches the bearer key. The inbox submits real multipart files.
5. `api.py:upload` checks the role, bounded bytes, workspace duplicate hash and format.
6. `extraction.py:extract` reads native PDF blocks and their actual page coordinates.
   It recognizes explicit labels and pipe-separated lines. It does not understand
   arbitrary invoice layouts. A scan produces an OCR-required warning, not invented text.
7. `storage.py` atomically publishes the original bytes. `records.py` stores document
   fields/pages as JSON. The API commits the record and audit event together.
8. The inbox displays those persisted fields. Viewer fetches authorized original
   bytes, renders them through PDF.js, and draws the selected block's bounding box.
9. Selecting the three records calls `api.py:create_case`; ownership is checked again.
10. `reconciliation.py:reconcile` verifies document roles, references, suppliers,
    currency, SKU association and Decimal arithmetic. It stores structured findings.
11. `investigation.py:investigate` runs a real LangGraph with offline rules. It gathers
    source document IDs, recommends review, validates evidence and routes findings.
    It does not call an LLM, execute agent tools or pause a durable workflow.
12. `api.py:review` records a permitted human decision and note in an audit transaction.
13. A reviewer correction retains before/after values and original evidence. It marks
    linked cases stale. Recalculation creates a fresh result and preserves the prior one.
14. `/cases/{id}/report` exports the stored case; the browser downloads actual JSON.
15. AgentGuard imports observed recommendation state and tests injected defects using
    its real external Python assessment interface at a pinned Git revision.

Read and run `backend/tests/test_workflow.py` before modifying this path. Then run
the Playwright test against fresh local services. Do not replace real results with
hardcoded UI numbers just to make the demonstration pass.

## Technologies you can currently defend

Each row gives the definition, reason, real source/example, alternative and limit.
The interview questions below explain how to defend their use.

| Technology | Definition and reason | Actual source and example | Alternative | Important limit |
|---|---|---|---|---|
| Python | Typed application language; broad document ecosystem | extraction.py reads PDF blocks | Java/Kotlin | Parsing is synchronous and not isolated |
| FastAPI | Typed HTTP framework; generated OpenAPI and dependencies | api.py checks access before upload | Django REST | Does not supply authentication by itself |
| Pydantic | Runtime data validation | Extracted/Line reject invalid structured values | attrs + manual checks | Schema validity does not prove document truth |
| Pydantic Settings | Environment configuration loader | config.py; prefixed DB/storage/CORS options | python-decouple | Relative paths depend on working directory |
| SQLAlchemy | Database access/ORM | records.py Document; api.py workspace-filtered selects | Django ORM | JSON document references lack database FKs |
| Alembic | Versioned schema migrations | 0002_procurement.py adds four tables | Flyway | Only SQLite has been executed |
| SQLite/SQL | Embedded relational storage; zero-service local operation | database.py; workspace query | PostgreSQL | Concurrent writes and multi-host scale need more work |
| Decimal | Exact decimal arithmetic | 5 * Decimal('500') = 2500 | integer minor units | Rounding/currency policy must remain explicit |
| PyMuPDF | Native PDF parser; text plus coordinates | extraction.py page.get_text('blocks') | pypdf | AGPL/commercial license; no verified OCR here |
| Pillow | Image validation/format metadata | verify uploaded PNG/JPEG size and integrity | OpenCV | Dimension checks do not sandbox image parsing |
| LangGraph | Directed state graph with typed state | investigation.py conditional review routing | plain functions | Current graph is deterministic and not checkpointed |
| React | Component-based interface | App.tsx inbox, cases and evidence | Vue/Svelte | Large component needs future splitting |
| TypeScript | Static checks for frontend contracts | api.ts Doc/Case; Vite build checks types | JavaScript + runtime schema | Types do not validate a malicious API response |
| React Router | Browser navigation state | HashRouter supports static Pages deep links | TanStack Router | Hash URLs are less suitable for marketing SEO |
| TanStack Query | Server-state loading/cache invalidation | documents/cases/audit query hooks | SWR | Query cache must clear when changing workspace keys |
| React Hook Form/Zod | Form state plus input validation | workspace access-key form | Formik/Yup | Login shape validation is not authentication |
| Vite/Node/npm | Frontend dev server and bundler | vite.config.ts API proxy and subpath | webpack/pnpm | Production static output cannot run Python |
| PDF.js | Browser PDF canvas rendering | Viewer draws original page and source highlight | browser embedded PDF viewer | PDF worker adds a large download |
| Lucide | Consistent SVG icon components | inbox/reconciliation navigation | hand-authored SVG | Icons need accessible text labels |
| CSS | Browser layout/style rules | App.css grid, palette and mobile breakpoint | Tailwind | Full accessibility/keyboard audit is outstanding |
| uv | Reproducible Python environment and lock management | uv.lock; uv sync --locked | pip-tools/Poetry | A lockfile is not a vulnerability assessment |
| Pytest/coverage | Automated Python regression checks | workflow/boundary tests | unittest | Coverage percentage is not functional completeness |
| Ruff | Python lint and format tooling | CI lint/format checks | Flake8/Black | Lint does not prove business logic |
| Playwright | Automated real browser interactions | workflow.spec.ts uploads three actual PDFs | Cypress | Chromium-only checks do not establish all-browser support |
| AgentGuard | Behavioral assessment of structured observations | integrations/agentguard/evaluate.py | custom assertions | Imported evidence checks IDs, not semantic truth |
| GitHub Actions/Pages | CI execution and static hosting | workflows/ci.yml and pages.yml | GitLab CI/static hosting | Pages has no Python runtime |

Docker is authored but unverified. OCR, Docling, OpenCV processing, live multimodal
models, Redis, MinIO and PostgreSQL are not completed skills from this project.

## Thirty source-grounded interview questions

1. **Why build ProcureIQ?** Procurement discrepancies require comparing records and
   evidence, not merely summarizing an invoice. The core is `reconciliation.py`.
2. **Why separate extraction from reconciliation?** `extraction.py` records observations;
   `reconciliation.py` verifies business consistency independently. A readable invoice can be wrong.
3. **Why Decimal?** Binary float cannot exactly represent many decimal fractions.
   The required discrepancy uses exact quantities/prices and explicit HALF_UP rounding.
4. **What does unsupported amount mean?** `max(0, billed-received) * PO price`. It is
   not an asserted loss or fraud amount and does not include separate price variance.
5. **How does a partial invoice work?** Multiple receipt quantities are summed. A
   90-unit invoice against 95 received can match even if the 100-unit order is not complete.
6. **How are multiple receipts handled?** Reconciliation groups normalized SKUs and
   sums receipt quantities. `test_multiple_receipts_and_partial_invoice` exercises this.
7. **Why avoid fuzzy supplier merging now?** Name similarity cannot establish legal
   identity. Current normalized equality flags conflicts rather than merging records.
8. **What happens to ambiguous SKUs?** More than one matching PO line or no PO line
   creates AMBIGUOUS_LINE. The system refuses to force an assignment.
9. **What matching remains missing?** Assignment optimization, alias/tax-ID resolution,
   fuzzy descriptions and one-to-many SKU remapping. Do not claim they are implemented.
10. **What happens with different currencies?** Monetary comparisons stop and require
    review. No exchange rate is guessed; only explicit two-decimal currencies are supported.
11. **How is PDF text obtained?** PyMuPDF returns native blocks, page sizes and bounding
    boxes. Rules operate on text while preserving source block references.
12. **Does native extraction mean OCR?** No. Image-only PDFs/PNGs produce OCR-required
    warnings. Current scan assets are fixtures for future OCR, not recognized documents.
13. **How is a field highlighted?** `field_evidence` stores zero-based page/block indexes.
    PDF.js renders the page, and Viewer scales the actual source bbox into canvas pixels.
14. **Can evidence be fabricated by corrections?** The correction endpoint restores the
    original evidence indexes and source bytes. Manual changes are labeled and audited.
15. **What does Pydantic guarantee?** Values follow the typed schema and numeric constraints.
    It does not prove that a supplier is legitimate or that OCR read the document correctly.
16. **How are uploads constrained?** Signature, bounded reads, PDF page/encryption checks,
    image verification and dimension limits. `extract` never executes document scripts.
17. **What upload threats remain?** Parser resource exhaustion, multipart spooling and
    malicious-input sandboxing. The current local-only boundary is documented explicitly.
18. **Why content addressing?** SHA-256 gives a stable integrity key and exact duplicate
    detection. It does not establish business-level duplicate invoice identity.
19. **How is a blob write atomic?** Write/fsync a temporary file, atomically publish a
    hard link, then remove the temporary name. Concurrent writers verify the existing blob.
20. **How is workspace isolation enforced?** Private route queries filter by the key's
    workspace ID. Tests try another workspace's document, source download and case report.
21. **Why hash access keys?** Only the operator sees the random bearer secret. A DB read
    alone does not reveal the token; key expiry/administration is still missing.
22. **What is the role boundary?** Analysts ingest/reconcile, reviewers correct/review,
    administrators manage all current actions, auditors read. `require` enforces this server-side.
23. **Why migrations?** Alembic makes schema evolution reviewable and reversible.
    Readiness checks the required revision rather than silently creating tables at startup.
24. **What exactly is agentic here?** A typed multi-node LangGraph with conditional review
    routing. Its current recommendation is offline deterministic rules, not LLM reasoning.
25. **What tools can the graph call?** None currently. It receives an authorized case
    result and cannot reach the filesystem, terminal, arbitrary database or network.
26. **How is prompt injection handled now?** Source text is only data for strict rules;
    it cannot become graph instructions. This is not proof of future LLM injection resistance.
27. **How does correction affect a case?** It becomes stale, loses its old investigation,
    and must be recalculated. Prior extraction/results remain in audit records.
28. **What did AgentGuard establish?** Its real assess SDK passed eight observed baseline
    cases and detected eight intentionally corrupted candidates. It did not certify production safety.
29. **What do the benchmarks establish?** Six known-layout development scenarios produce
    expected statuses and applicable amounts. There is no held-out extraction F1 or scan accuracy.
30. **How does the public demo work?** Static React reads recorded synthetic JSON/PDFs.
    Playwright blocks backend requests and verifies the recorded case still displays correctly.
    GitHub Pages cannot execute the FastAPI server or OCR workers.

## How to change the project safely

For a new extraction rule, add a realistic independent PDF fixture, retain source
coordinates and test unknown/malformed cases. For a financial rule, test exact
Decimal amounts, partial records, ambiguous references and multiple receipts.
For a new private route, add role checks and a cross-workspace denial test. For a
review transition, record the prior state and audit event within one transaction.
For a frontend change, run the TypeScript build and the affected browser workflow.

Before adding a live model, define provider capabilities, safe authorized tools,
timeouts, call/token budgets, redaction, grounded structured outputs and independent
evaluation. A model must never calculate authoritative financial totals or approve payment.
