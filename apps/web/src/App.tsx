import { useEffect, useRef, useState } from "react";
import { HashRouter, NavLink, Routes, Route, Link } from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import {
  Leaf,
  Files,
  Scale,
  ShieldCheck,
  Upload,
  Download,
} from "lucide-react";
import * as pdfjs from "pdfjs-dist";
import worker from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import "./App.css";
import Operations from "./Operations";

pdfjs.GlobalWorkerOptions.workerSrc = worker;
const cache = new QueryClient();
import { api, blob } from "./api";
import type { Doc, Case } from "./api";
function Viewer({
  doc,
  access,
  corrected,
}: {
  doc: Doc;
  access: string;
  corrected: (d: Doc) => void;
}) {
  const [edit, setEdit] = useState(JSON.stringify(doc.extracted, null, 2));
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [page, setPage] = useState(0);
  const [block, setBlock] = useState<number | null>(null);
  const [image, setImage] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    let url = "";
    let task: ReturnType<typeof pdfjs.getDocument> | undefined;
    blob(`/documents/${doc.id}/original`, access)
      .then(async (b) => {
        if (!active) return;
        if (doc.media_type !== "application/pdf") {
          url = URL.createObjectURL(b);
          setImage(url);
          return;
        }
        task = pdfjs.getDocument({ data: await b.arrayBuffer() });
        const pdf = await task.promise;
        const source = await pdf.getPage(page + 1);
        if (!active || !canvas.current) return;
        const target = canvas.current;
        const viewport = source.getViewport({ scale: 1.1 });
        target.width = viewport.width;
        target.height = viewport.height;
        await source.render({ canvas: target, viewport }).promise;
        if (active && block !== null) {
          const box = doc.pages[page].blocks[block].bbox;
          const ctx = target.getContext("2d")!;
          ctx.fillStyle = "rgba(220,165,35,.3)";
          ctx.fillRect(
            box[0] * 1.1,
            box[1] * 1.1,
            (box[2] - box[0]) * 1.1,
            (box[3] - box[1]) * 1.1,
          );
        }
      })
      .catch((e) => {
        if (active) setError(String(e));
      });
    return () => {
      active = false;
      if (url) URL.revokeObjectURL(url);
      if (task) void task.destroy();
    };
  }, [doc, access, page, block]);
  return (
    <div className="evidence">
      <section>
        <h3>Source document</h3>
        <label>
          Page{" "}
          <select
            value={page}
            onChange={(e) => {
              setPage(Number(e.target.value));
              setBlock(null);
            }}
          >
            {doc.pages.map((_, i) => (
              <option key={i} value={i}>
                {i + 1}
              </option>
            ))}
          </select>
        </label>
        {error && <p role="alert">{error}</p>}
        {image ? (
          <img src={image} alt="Source document" />
        ) : (
          <canvas
            ref={canvas}
            aria-label="Original PDF with source highlight"
          />
        )}
      </section>
      <section>
        <h3>Extracted record</h3>
        <span className="badge">
          {doc.extracted.method === "rapidocr_onnx" ? "CPU OCR" : "Native PDF"}{" "}
          · no LLM
        </span>
        <dl>
          {Object.entries(doc.extracted)
            .filter(
              ([k, v]) =>
                !["lines", "warnings", "field_evidence"].includes(k) &&
                v !== null,
            )
            .map(([k, v]) => (
              <div key={k}>
                <dt>{k.replaceAll("_", " ")}</dt>
                <dd>
                  <button
                    className="text"
                    onClick={() => {
                      const ref = doc.extracted.field_evidence[k];
                      if (ref) {
                        setPage(ref[0]);
                        setBlock(ref[1]);
                      }
                    }}
                  >
                    {String(v)}
                  </button>
                </dd>
              </div>
            ))}
        </dl>
        <h3>Line items</h3>
        {doc.extracted.lines.map((l, i) => (
          <button
            className="source"
            key={i}
            onClick={() => {
              setPage(l.evidence[0]);
              setBlock(l.evidence[1]);
            }}
          >
            {l.sku} · {l.description}
            <br />
            {l.quantity} × {l.unit_price}
          </button>
        ))}
        {doc.extracted.warnings.map((w) => (
          <p className="warning" key={w}>
            {w}
          </p>
        ))}
        {Boolean(doc.extracted.manual_revision) && (
          <p className="warning">
            Reviewer-corrected record. Highlighted evidence shows original
            source values; corrections are recorded in the audit history.
          </p>
        )}
        {access !== "recorded-demo" && (
          <details>
            <summary>
              Correct extracted values (reviewer permission required)
            </summary>
            <label>
              Structured fields
              <textarea
                aria-label="Corrected structured fields"
                value={edit}
                onChange={(e) => setEdit(e.target.value)}
                style={{ minHeight: 300, fontFamily: "monospace" }}
              />
            </label>
            <label>
              Correction reason
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </label>
            <button
              disabled={saving || !reason.trim()}
              onClick={async () => {
                setSaving(true);
                setError("");
                try {
                  const value = JSON.parse(edit);
                  const updated = await api<Doc>(
                    `/documents/${doc.id}/correct`,
                    access,
                    {
                      method: "POST",
                      body: JSON.stringify({ extracted: value, note: reason }),
                    },
                  );
                  corrected(updated);
                } catch (e) {
                  setError((e as Error).message);
                } finally {
                  setSaving(false);
                }
              }}
            >
              Save correction
            </button>
          </details>
        )}
        <h3>Source text</h3>
        {doc.pages[page]?.blocks.map((b, i) => (
          <button
            className={"source " + (block === i ? "highlight" : "")}
            key={i}
            onClick={() => setBlock(i)}
          >
            {b.text}
          </button>
        ))}
      </section>
    </div>
  );
}
function Workspace({ access, logout }: { access: string; logout: () => void }) {
  const client = useQueryClient();
  const docs = useQuery({
    queryKey: ["docs"],
    queryFn: () => api<Doc[]>("/documents", access),
  });
  const cases = useQuery({
    queryKey: ["cases"],
    queryFn: () => api<Case[]>("/cases", access),
  });
  const [selected, setSelected] = useState<string[]>([]);
  const [view, setView] = useState<Doc | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [note, setNote] = useState("");
  const [search, setSearch] = useState("");
  async function act(work: () => Promise<unknown>, success: string) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await work();
      await client.invalidateQueries();
      setMessage(success);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function upload(files: FileList | null) {
    if (!files) return;
    await act(async () => {
      for (const f of Array.from(files)) {
        const body = new FormData();
        body.append("file", f);
        await api("/documents", access, { method: "POST", body });
      }
    }, "Documents uploaded and processed.");
  }
  async function report(c: Case) {
    await act(async () => {
      const b = await blob(`/cases/${c.id}/report`, access);
      const url = URL.createObjectURL(b);
      const a = document.createElement("a");
      a.href = url;
      a.download = `case-${c.id}.json`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }, "Report downloaded.");
  }
  const inbox = (
    <>
      <p className="eyebrow">DOCUMENT OPERATIONS</p>
      <h1>Every line has a source.</h1>
      <p>
        Upload your order, invoice and receipt. Inspect the evidence before
        making a decision.
      </p>
      <label
        className="upload"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          void upload(e.dataTransfer.files);
        }}
      >
        <Upload />
        <strong>
          {busy ? "Processing documents…" : "Drop procurement documents here"}
        </strong>
        <span>PDF, PNG or JPEG · 10 MiB per file · 30 PDF pages</span>
        <input
          aria-label="Upload documents"
          type="file"
          multiple
          accept=".pdf,.png,.jpg,.jpeg"
          disabled={busy || access === "recorded-demo"}
          onChange={(e) => {
            void upload(e.target.files);
            e.target.value = "";
          }}
        />
        <small>Scanned PDFs and images use local CPU OCR when needed.</small>
      </label>
      <button
        disabled={busy || access === "recorded-demo"}
        onClick={() =>
          void act(
            () => api("/samples/partial-delivery", access, { method: "POST" }),
            "Sample purchase order, invoice and receipt loaded.",
          )
        }
      >
        Load sample case
      </button>
      <div className="toolbar">
        <input
          aria-label="Find a document"
          placeholder="Find a document"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button
          disabled={busy || access === "recorded-demo" || !selected.length}
          onClick={() =>
            void act(async () => {
              await api("/cases", access, {
                method: "POST",
                body: JSON.stringify({ document_ids: selected }),
              });
              setSelected([]);
            }, "Reconciliation saved. Open Reconciliation to inspect it.")
          }
        >
          <Scale size={16} />
          Reconcile selected ({selected.length})
        </button>
      </div>
      {docs.isPending ? (
        <p>Loading documents…</p>
      ) : (
        <div className="table">
          <table>
            <thead>
              <tr>
                <th>Select</th>
                <th>Document</th>
                <th>Classification</th>
                <th>Supplier</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {docs.data
                ?.filter((d) =>
                  (d.filename + " " + d.extracted.identifier)
                    .toLowerCase()
                    .includes(search.toLowerCase()),
                )
                .map((d) => (
                  <tr key={d.id}>
                    <td>
                      <input
                        type="checkbox"
                        aria-label={`Select ${d.filename}`}
                        checked={selected.includes(d.id)}
                        onChange={(e) =>
                          setSelected(
                            e.target.checked
                              ? [...selected, d.id]
                              : selected.filter((x) => x !== d.id),
                          )
                        }
                      />
                    </td>
                    <td>
                      <button className="text" onClick={() => setView(d)}>
                        {d.extracted.identifier || d.filename}
                      </button>
                      <small>{d.filename}</small>
                      <button
                        className="text"
                        disabled={busy || access === "recorded-demo"}
                        onClick={() =>
                          void act(
                            () =>
                              api(`/documents/${d.id}/reprocess`, access, {
                                method: "POST",
                              }),
                            "Reprocessing queued. Open Jobs to follow progress.",
                          )
                        }
                      >
                        Reprocess
                      </button>
                    </td>
                    <td>{d.extracted.kind.replaceAll("_", " ")}</td>
                    <td>{d.extracted.supplier || "Not extracted"}</td>
                    <td>
                      <span className="badge">
                        {d.status.replaceAll("_", " ")}
                      </span>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
          {!docs.data?.length && (
            <div className="empty">
              Your inbox is ready. Upload synthetic records to begin.
            </div>
          )}
        </div>
      )}
    </>
  );
  const reconciliation = (
    <>
      <p className="eyebrow">CONTROLLED RECONCILIATION</p>
      <h1>
        Find the difference.
        <br />
        Keep the evidence.
      </h1>
      <p>Deterministic arithmetic. Source references. Human decisions.</p>
      {cases.isPending && <p>Loading cases…</p>}
      {!cases.data?.length && (
        <p className="empty">
          Select documents in the inbox to create your first case.
        </p>
      )}
      {cases.data?.map((c) => (
        <article className="case" key={c.id}>
          <div className="toolbar">
            <div>
              <span
                className={
                  "badge " + (c.result.status === "MATCHED" ? "" : "amber")
                }
              >
                {c.result.status.replaceAll("_", " ")}
              </span>
              <p className="mono">{c.id}</p>
            </div>
            <button disabled={busy} onClick={() => void report(c)}>
              <Download size={16} />
              JSON report
            </button>
          </div>
          <div className="table">
            <table>
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Ordered</th>
                  <th>Received</th>
                  <th>Billed</th>
                  <th>Unmatched units</th>
                  <th>Unsupported amount</th>
                </tr>
              </thead>
              <tbody>
                {c.result.comparisons.map((r) => (
                  <tr key={r.sku}>
                    <td>{r.sku}</td>
                    <td>{r.ordered}</td>
                    <td>{r.received}</td>
                    <td>{r.billed}</td>
                    <td>{r.unmatched_units}</td>
                    <td className="mono">
                      {c.result.currency} {r.unsupported_amount}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {c.result.findings.map((f, i) => (
            <div className="finding" key={i}>
              <strong>{f.code.replaceAll("_", " ")}</strong>
              <p>{f.message}</p>
              {f.document_ids.map((id) => (
                <button
                  className="text"
                  key={id}
                  onClick={() =>
                    setView(docs.data?.find((d) => d.id === id) || null)
                  }
                >
                  Inspect{" "}
                  {docs.data?.find((d) => d.id === id)?.extracted.identifier ||
                    id.slice(0, 8)}
                </button>
              ))}
            </div>
          ))}
          <button
            disabled={busy || access === "recorded-demo"}
            onClick={() =>
              void act(
                () =>
                  api(`/cases/${c.id}/investigate`, access, { method: "POST" }),
                "Investigation saved.",
              )
            }
          >
            Investigate exception
          </button>
          {c.investigation.summary && (
            <div className="investigation">
              <span className="badge">
                LangGraph · deterministic offline · no LLM
              </span>
              <p>{c.investigation.summary}</p>
            </div>
          )}
          <button
            disabled={busy || access === "recorded-demo"}
            onClick={() =>
              void act(
                () =>
                  api(`/cases/${c.id}/recalculate`, access, { method: "POST" }),
                "Case recalculated; previous result retained in audit history.",
              )
            }
          >
            Recalculate case
          </button>
          <details>
            <summary>Human review · {c.review_state}</summary>
            <label>
              Review note
              <textarea
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Explain your decision"
              />
            </label>
            <div className="actions">
              {["confirm", "reject", "escalate", "request_evidence"].map(
                (action) => (
                  <button
                    key={action}
                    disabled={
                      busy || access === "recorded-demo" || !note.trim()
                    }
                    onClick={() =>
                      void act(
                        () =>
                          api(`/cases/${c.id}/review`, access, {
                            method: "POST",
                            body: JSON.stringify({ action, note }),
                          }),
                        "Review recorded; no payment is approved.",
                      )
                    }
                  >
                    {action.replaceAll("_", " ")}
                  </button>
                ),
              )}
            </div>
          </details>
          <p className="muted">
            Findings indicate potential discrepancies, not fraud. No payment is
            approved.
          </p>
        </article>
      ))}
    </>
  );
  return (
    <div className="shell">
      <aside>
        <Link className="brand" to="/">
          <Leaf />
          Procure<span>IQ</span>
        </Link>
        <p className="eyebrow">PROCUREMENT WORKSPACE</p>
        <nav>
          <NavLink end to="/app">
            Overview
          </NavLink>
          <NavLink to="/app/documents">
            <Files size={18} />
            Document inbox
          </NavLink>
          <NavLink to="/app/cases">
            <Scale size={18} />
            Reconciliation
          </NavLink>
          <NavLink to="/app/audit">
            <ShieldCheck size={18} />
            Audit history
          </NavLink>
          {[
            "jobs",
            "suppliers",
            "policies",
            "quotations",
            "reports",
            "evaluation",
          ].map((section) => (
            <NavLink key={section} to={"/app/" + section}>
              {section[0].toUpperCase() + section.slice(1)}
            </NavLink>
          ))}
          <NavLink to="/app/settings">Capabilities & settings</NavLink>
        </nav>
        <button className="lock" onClick={logout}>
          Lock workspace
        </button>
      </aside>
      <main>
        <header>
          <span>Procurement intelligence / Local workspace</span>
          <span className="badge">
            {access === "recorded-demo"
              ? "Recorded synthetic case | no backend"
              : "Local API | no live AI | no payments"}
          </span>
        </header>
        {(error || docs.error || cases.error) && (
          <p role="alert" className="error">
            {error || (docs.error || cases.error)?.message}
          </p>
        )}
        {message && (
          <p role="status" className="success">
            {message}
          </p>
        )}
        <Routes>
          {[
            "jobs",
            "suppliers",
            "policies",
            "quotations",
            "reports",
            "evaluation",
          ].map((section) => (
            <Route
              key={section}
              path={"/app/" + section}
              element={<Operations kind={section} access={access} />}
            />
          ))}
          <Route
            path="/app"
            element={
              <>
                <p className="eyebrow">EVIDENCE BEFORE DECISIONS</p>
                <h1>
                  A clearer view of
                  <br />
                  every procurement.
                </h1>
                <p className="intro">
                  Bring your order, invoice and receipt together. Find
                  discrepancies with deterministic calculations and inspect the
                  source behind each finding.
                </p>
                <div className="metrics">
                  <div>
                    <span>Documents received</span>
                    <strong>{docs.data?.length ?? "—"}</strong>
                  </div>
                  <div>
                    <span>Reconciliation cases</span>
                    <strong>{cases.data?.length ?? "—"}</strong>
                  </div>
                  <div>
                    <span>Cases with findings</span>
                    <strong>
                      {cases.data?.filter((c) => c.result.status !== "MATCHED")
                        .length ?? "—"}
                    </strong>
                  </div>
                </div>
                <article className="overview">
                  <Leaf size={40} />
                  <div>
                    <h2>Start with the source.</h2>
                    <p>
                      Each extracted field links back to its source text.
                      Financial differences use Decimal arithmetic.
                    </p>
                    <Link className="button" to="/app/documents">
                      Open document inbox
                    </Link>
                  </div>
                </article>
                <p className="warning">
                  Native PDFs and scanned images are processed locally.
                  Unrecognized fields and unsupported layouts require review;
                  source values are never invented.
                </p>
              </>
            }
          />
          <Route path="/app/documents" element={inbox} />
          <Route path="/app/cases" element={reconciliation} />
          <Route path="/app/audit" element={<Audit access={access} />} />
          <Route
            path="*"
            element={
              <>
                <h1>Capabilities & boundaries</h1>
                <h2>Implemented</h2>
                <p>
                  Workspace-scoped access keys, native PDF extraction, source
                  coordinates, exact file duplicates, SKU-based reconciliation,
                  multiple receipts, offline LangGraph investigation, review
                  notes and JSON reports.
                </p>
                <h2>Still in development</h2>
                <p>
                  General arbitrary-layout extraction, live multimodal models,
                  production identity management and vendor-specific ERP
                  connectors. CPU OCR, processing jobs, supplier records, policy
                  versions, quotation comparison and reports are available in
                  the navigation.
                </p>
                <p>
                  Desktop sessions use a private HttpOnly cookie and expire
                  automatically. No paid provider is configured. This app does
                  not approve financial transactions.
                </p>
              </>
            }
          />
        </Routes>
      </main>
      {view && (
        <div className="backdrop">
          <div
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-label="Document evidence"
          >
            <div className="toolbar">
              <h2>{view.filename}</h2>
              <button autoFocus onClick={() => setView(null)}>
                Close evidence
              </button>
            </div>
            <Viewer
              key={view.id + view.status}
              doc={view}
              access={access}
              corrected={(d) => {
                setView(d);
                void client.invalidateQueries();
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
function Audit({ access }: { access: string }) {
  const q = useQuery({
    queryKey: ["audit"],
    queryFn: () =>
      api<
        {
          id: string;
          action: string;
          actor: string;
          created_at: string;
          detail: unknown;
        }[]
      >("/audit", access),
  });
  return (
    <>
      <h1>A trace for every action.</h1>
      {q.isPending && <p>Loading audit history…</p>}
      {q.error && <p role="alert">{q.error.message}</p>}
      {q.data?.map((e) => (
        <article className="audit" key={e.id}>
          <strong>{e.action}</strong>
          <p>
            {e.actor} · {new Date(e.created_at).toLocaleString()}
          </p>
          <pre>{JSON.stringify(e.detail, null, 2)}</pre>
        </article>
      ))}
    </>
  );
}
function Application() {
  const [access, setAccess] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api("/me", "desktop")
      .then(() => setAccess("desktop"))
      .catch(() => {});
  }, []);
  async function enter() {
    setBusy(true);
    setError("");
    try {
      await api("/auth/desktop", "desktop", { method: "POST" });
      setAccess("desktop");
      location.hash = "/app";
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return access ? (
    <Workspace
      access={access}
      logout={() => {
        if (access !== "recorded-demo")
          void api("/auth/logout", "desktop", { method: "POST" });
        setAccess("");
        cache.clear();
      }}
    />
  ) : (
    <div className="landing">
      <nav>
        <span className="brand">
          <Leaf />
          ProcureIQ
        </span>
        <a href="https://github.com/hamza2324/ProcureIQ">View source</a>
      </nav>
      <section className="hero">
        <p className="eyebrow">EVIDENCE BEFORE DECISIONS</p>
        <h1>
          Every document understood.
          <br />
          <em>Every discrepancy explained.</em>
        </h1>
        <p>
          Upload procurement documents, compare orders and receipts, investigate
          differences, and record your review.
        </p>
        <div className="login">
          <h2>Your procurement workspace</h2>
          <p>
            No access key, account or password needed on this computer. Your
            documents stay in your local workspace.
          </p>
          <button disabled={busy} onClick={() => void enter()}>
            {busy ? "Opening workspace..." : "Open workspace"}
          </button>
          {error && <p role="alert">{error}</p>}
        </div>
        <button
          onClick={() => {
            setAccess("recorded-demo");
            location.hash = "/app/cases";
          }}
        >
          Explore recorded synthetic case
        </button>
      </section>
    </div>
  );
}
export default function App() {
  return (
    <QueryClientProvider client={cache}>
      <HashRouter>
        <Application />
      </HashRouter>
    </QueryClientProvider>
  );
}
