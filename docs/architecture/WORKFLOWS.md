# Current architecture and workflows

These diagrams describe implemented code. OCR, live LLM tools, background workers,
PostgreSQL and ERP connections are future work and are deliberately absent.

## System and deployment

```mermaid
flowchart LR
  Browser[React + TypeScript] -->|Bearer key; Vite proxy| API[FastAPI modular monolith]
  API --> DB[(SQLite metadata and audit)]
  API --> Blob[Local SHA-256 blob store]
  API --> Extract[PyMuPDF + rule extraction]
  API --> Reconcile[Decimal reconciliation]
  API --> Graph[Offline LangGraph]
  Pages[GitHub Pages static React build] --> Recorded[Published synthetic JSON + PDFs]
```

## Ingestion and evidence provenance

```mermaid
flowchart TD
  Upload[Multipart upload] --> Auth[Workspace and role check]
  Auth --> Bound[10 MiB read limit]
  Bound --> Hash[Workspace SHA-256 duplicate check]
  Hash --> Signature[Validate PDF / PNG / JPEG]
  Signature --> Limits[PDF page / encryption or image dimension checks]
  Limits --> Native{Native PDF text?}
  Native -->|yes| Blocks[Text blocks + page coordinates]
  Native -->|no| Review[OCR-required warning]
  Blocks --> Rules[Classification and labeled-field rules]
  Rules --> Typed[Pydantic structured values]
  Typed --> Persist[Document JSON + atomic source blob + audit]
  Review --> Persist
  Persist --> Viewer[PDF.js original + evidence highlight]
```

## Matching and reconciliation

```mermaid
flowchart TD
  Select[Selected workspace documents] --> Required[Require PO, receipt, invoice]
  Required --> Identity[Normalized supplier equality / exact PO reference / currency]
  Identity --> SKU[Normalize SKU; group lines across documents]
  SKU --> Ambiguous{Exactly one PO line per SKU?}
  Ambiguous -->|no| Finding[Ambiguity finding; no forced assignment]
  Ambiguous -->|yes| Sum[Sum received and billed quantities]
  Sum --> Compute[Decimal price, quantity, subtotal and grand-total checks]
  Compute --> Result[Persist case and source document references]
  Finding --> Result
```

Unsupported quantity = max(0, invoiced quantity - received quantity). Potentially
unsupported amount = unsupported quantity * PO unit price, rounded HALF_UP to two
decimals. Price variance is reported separately to avoid conflating price and quantity.
Supported currencies are explicitly PKR, USD, EUR and GBP. No FX conversion exists.
Partial invoices can match available receipts without asserting the entire PO closed.
Normalized names are exact checks, not verified supplier canonicalization.

## Agent graph and controlled execution

```mermaid
flowchart LR
  START --> Gather[gather_evidence]
  Gather --> Recommend[recommend: deterministic offline rules]
  Recommend --> Validate[validate evidence presence]
  Validate -->|findings| Human[human_review route]
  Validate -->|no findings| END
  Human --> END
```

The graph receives only an already-authorized case result. It has no terminal,
filesystem, arbitrary network or database tools. Recursion limit is eight. It emits
an explicitly offline recommendation with no approval authority. This is not a
live LLM tool-calling system or a durable human-interrupt checkpoint.

## Human review and corrections

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> confirm
  pending --> reject
  pending --> escalate
  pending --> request_evidence
  pending --> stale_requires_recalculation: correct source record
  confirm --> stale_requires_recalculation: correct source record
  stale_requires_recalculation --> pending: explicit recalculation
```

All transitions create audit events in the same database transaction. Previous
extraction/case values are retained in audit JSON. Source bytes and evidence pointers
remain unchanged. No review action approves payment; no case closure/payment ledger
exists. Repeated reviews are allowed and recorded, without optimistic locking.

## Database

```mermaid
erDiagram
  workspaces ||--o{ access_keys : authorizes
  workspaces ||--o{ documents : owns
  workspaces ||--o{ cases : owns
  workspaces ||--o{ audit_events : records
  workspaces { string id PK string name datetime created_at }
  access_keys { string digest PK string workspace_id FK string role string name }
  documents { string id PK string workspace_id FK string sha256 JSON extracted JSON pages }
  cases { string id PK string workspace_id FK JSON document_ids JSON result string review_state JSON investigation }
  audit_events { string id PK string workspace_id FK string actor string action JSON detail }
```

Case document IDs are JSON references checked by application code, not an association
table with foreign keys. Documents referenced by cases cannot be deleted through
the API. Normalization is a future migration. There are no processing-job tables.

## AgentGuard and CI

```mermaid
flowchart LR
  Source[Actual offline graph recommendation] --> Observation[Assessment Observation]
  Observation --> Baseline[Baseline assertions]
  Observation --> Mutate[Eight controlled candidate defects]
  Baseline --> SDK[Real AgentGuard assess SDK]
  Mutate --> SDK
  SDK --> Report[JSON report; assert baseline passes and all regressions detected]
  Push[Git push] --> Lint[Locked install + Ruff + Pytest + build]
  Lint --> SDK
  Lint --> Browser[Chromium real API workflow]
  Push --> StaticBuild[Vite build]
  StaticBuild --> Pages[GitHub Pages artifact deployment]
```
