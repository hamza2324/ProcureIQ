# ProcureIQ portfolio entry

**ProcureIQ - Evidence-grounded Procurement Reconciliation**

Python, FastAPI, Pydantic, SQLAlchemy, Alembic, SQLite, PyMuPDF, LangGraph,
React, TypeScript, PDF.js, Pytest, Playwright, GitHub Actions.

- Built a document-to-review workflow with native PDF evidence, Decimal three-way
  reconciliation, workspace-scoped access, audited corrections and JSON reporting.
- Verified 27 backend tests at 92% statement coverage and three Chromium workflows;
  integrated AgentGuard to detect all eight deliberately injected regressions.

These counts apply to the current known-layout development slice. Do not interpret
coverage as complete platform acceptance or the controlled-defect result as general
agent accuracy. OCR and live LLM inference are not implemented.

## Thirty-second introduction

ProcureIQ compares purchase orders, invoices and receipts and explains differences
using original source evidence. I built the application path from validated upload
to extraction, deterministic financial checks, offline graph investigation, human
review and reporting. The example finds five billed units without receipt evidence,
worth PKR 2,500. My focus is keeping financial calculations deterministic and claims
honest; broad OCR, live AI and production infrastructure remain future work.

## Five-minute demonstration

1. Open the local app and enter your privately generated workspace key.
2. Upload the three partial_delivery PDFs; show their extracted classification/fields.
3. Open the invoice, click an extracted total and inspect the highlighted source block.
4. Select the three records and reconcile; explain ordered/received/billed quantities.
5. Show the five unmatched units and PKR 2,500 unsupported amount, then inspect evidence.
6. Run the offline LangGraph investigation; explicitly state that no LLM was invoked.
7. Record a request-evidence note, download the JSON case report and open audit history.
8. Explain correction/stale/recalculation behavior and current security/accuracy limits.
9. Open the public recorded demo and explain why Pages cannot run the private backend.
