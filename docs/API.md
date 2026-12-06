# API guide

All paths below are prefixed `/api/v1`. Except health/capabilities, send
`Authorization: Bearer <locally provisioned key>`. The key selects the workspace;
clients cannot choose a different workspace ID. OpenAPI is available at `/docs`.

| Method/path | Allowed role | Behavior |
|---|---|---|
| GET /health/live, /health/ready, /capabilities | Public | Liveness, revision-aware readiness and truthful capability flags |
| GET /me | Any authenticated | Current key identity/role/workspace |
| GET /documents | Any authenticated | Latest 200 workspace documents with extraction/pages |
| POST /documents | Administrator, analyst | Multipart field file; validates and synchronously extracts; 201 |
| GET /documents/{id} | Any authenticated | Workspace-owned metadata and evidence |
| GET /documents/{id}/original | Any authenticated | Authorized source bytes, no-store |
| DELETE /documents/{id} | Administrator | 204; rejects case references; retains blob for later GC |
| POST /documents/{id}/correct | Administrator, reviewer | extracted object + note; preserves original evidence and audit before/after |
| GET /cases | Any authenticated | Workspace cases, limit 200 |
| POST /cases | Administrator, analyst | document_ids list (1-30 unique IDs); returns persisted reconciliation |
| POST /cases/{id}/investigate | Administrator, analyst, reviewer | Deterministic offline LangGraph; rejects stale case |
| POST /cases/{id}/recalculate | Administrator, analyst, reviewer | Recompute from current records; preserve prior result in audit |
| POST /cases/{id}/review | Administrator, reviewer | action and note; rejects stale case |
| GET /cases/{id}/report | Any authenticated | JSON attachment, schema version 1, no financial approval |
| GET /audit | Any authenticated | Latest 200 workspace audit events |

Statuses: 401 missing/invalid key; 403 insufficient role; 404 absent/unowned record;
409 duplicate file, referenced deletion or stale transition; 413 byte limit;
422 invalid structured/file input. Signature validation ignores declared MIME type.

Review action values: confirm, reject, escalate, request_evidence. No action triggers
payment. Correction payload uses the Extracted schema in extraction.py. Existing
line count must remain unchanged; evidence pointers come from the stored record,
not the submitted JSON. Sources and before/after history remain available to auditors.
The report is a generic JSON case snapshot, not a validated ERP financial posting.
