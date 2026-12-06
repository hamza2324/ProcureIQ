# Foundation security boundary

This is a local development API with unauthenticated health and capability routes.
Bind only to 127.0.0.1. There are no document, workspace mutation, financial, or
provider endpoints. Workspace schema existence does not imply tenant isolation.

The internal storage key is a lowercase 64-character SHA-256 digest. Paths are
resolved and constrained to the configured root; original filenames are unused.
Stored bytes are integrity checked on read. Exclusive creation avoids normal
overwrites. The root must be owned by the service account; concurrent hostile
filesystem mutation and symlink races are outside this boundary. Writes are not
yet atomic under process crashes, and blobs have no workspace ownership records.

Do not ingest real supplier documents yet. No upload validation, parser isolation,
retention controls, encryption layer, authentication, RBAC, rate limiting, audit
chain, workspace access enforcement, or secret manager is implemented.

`.env`, local databases, documents, virtualenvs, and test/build outputs are ignored.
No passwords or tokens are required. No external AI calls are made. Request IDs are
server-generated and cannot be injected by callers. Database errors produce generic
readiness failures rather than connection strings in HTTP responses.

Before ingestion: validate signatures, bounded streaming uploads, image dimensions,
PDF page counts, decompression budgets, safe spreadsheet parsing, authorization,
workspace-scoped uniqueness, and document provenance. Treat extracted instructions
as untrusted. Before public service deployment: enforce authentication, workspace
isolation, transport security, structured safe logs, and backup/recovery tests.
