import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, blob } from "./api";
import type { Doc, Case } from "./api";

type Supplier = { id: string; name: string; tax_id: string; aliases: string[] };
type Policy = {
  id: string;
  name: string;
  max_invoice_amount: string;
  allowed_currencies: string[];
  price_tolerance: string;
  approved_suppliers: string[];
};
export default function Operations({
  kind,
  access,
}: {
  kind: string;
  access: string;
}) {
  const cache = useQueryClient();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [comparison, setComparison] = useState<
    { supplier: string; quoted_total: string; currency: string }[]
  >([]);
  const q = useQuery({
    queryKey: [kind],
    refetchInterval: kind === "jobs" ? 1000 : false,
    queryFn: () =>
      api<unknown>(
        kind === "quotations"
          ? "/documents"
          : kind === "reports"
            ? "/cases"
            : kind === "evaluation"
              ? "/evaluation"
              : `/${kind}`,
        access,
      ),
  });
  async function save(path: string, payload: unknown) {
    setBusy(true);
    setError("");
    try {
      const result = await api(path, access, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      await cache.invalidateQueries();
      setMessage("Saved successfully.");
      return result;
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function download(id: string, format: string) {
    setError("");
    try {
      const file = await blob(`/cases/${id}/export/${format}`, access);
      const url = URL.createObjectURL(file);
      const a = document.createElement("a");
      a.href = url;
      a.download = `case-${id}.${format}`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  if (access === "recorded-demo")
    return (
      <>
        <h1>Local workspace required</h1>
        <p>
          This recorded demonstration contains one published case. Open the
          local application for supplier, policy and quotation workflows.
        </p>
      </>
    );
  return (
    <>
      <p className="eyebrow">PROCUREMENT OPERATIONS</p>
      <h1>
        {kind === "evaluation"
          ? "Evaluation results"
          : kind[0].toUpperCase() + kind.slice(1)}
      </h1>
      {(error || q.error) && (
        <p role="alert" className="error">
          {error || q.error?.message}
        </p>
      )}
      {message && (
        <p role="status" className="success">
          {message}
        </p>
      )}
      {q.isPending && <p>Loading records...</p>}
      {kind === "suppliers" && (
        <>
          <form
            className="case"
            onSubmit={async (e) => {
              e.preventDefault();
              const form = e.currentTarget;
              const data = new FormData(form);
              await save("/suppliers", {
                name: data.get("name"),
                tax_id: data.get("tax_id"),
                aliases: String(data.get("aliases") || "")
                  .split(",")
                  .map((x) => x.trim())
                  .filter(Boolean),
              });
            }}
          >
            <h2>Register supplier</h2>
            <label>
              Supplier name
              <input name="name" required maxLength={120} />
            </label>
            <label>
              Tax / registration identifier
              <input name="tax_id" required maxLength={80} />
            </label>
            <label>
              Known aliases (comma-separated)
              <input name="aliases" />
            </label>
            <p className="muted">
              An alias is a reviewer-maintained identity mapping; similar names
              alone do not establish supplier identity.
            </p>
            <button disabled={busy}>Register supplier</button>
          </form>
          {(q.data as Supplier[] | undefined)?.map((s) => (
            <article className="case" key={s.id}>
              <h2>{s.name}</h2>
              <p>
                Tax ID: <span className="mono">{s.tax_id}</span>
              </p>
              <p>Aliases: {s.aliases.join(", ") || "None"}</p>
            </article>
          ))}
        </>
      )}
      {kind === "policies" && (
        <>
          <p>
            The newest saved version applies to new reconciliations and explicit
            recalculations. Earlier versions and case results remain in audit
            history.
          </p>
          <form
            className="case"
            onSubmit={async (e) => {
              e.preventDefault();
              const d = new FormData(e.currentTarget);
              await save("/policies", {
                name: d.get("name"),
                max_invoice_amount: d.get("limit"),
                price_tolerance: d.get("tolerance"),
                allowed_currencies: String(d.get("currencies"))
                  .split(",")
                  .map((x) => x.trim().toUpperCase()),
                approved_suppliers: String(d.get("suppliers") || "")
                  .split(",")
                  .map((x) => x.trim())
                  .filter(Boolean),
              });
            }}
          >
            <h2>Create policy version</h2>
            <label>
              Policy name
              <input
                name="name"
                required
                defaultValue="Standard procurement review"
              />
            </label>
            <label>
              Invoice review threshold
              <input
                name="limit"
                type="number"
                step="0.01"
                min="0.01"
                defaultValue="100000"
                required
              />
            </label>
            <label>
              Price tolerance
              <input
                name="tolerance"
                type="number"
                step="0.01"
                min="0"
                max="10000"
                defaultValue="0.01"
                required
              />
            </label>
            <label>
              Allowed currencies
              <input name="currencies" defaultValue="PKR, USD" required />
            </label>
            <label>
              Approved supplier names (optional, comma-separated)
              <input name="suppliers" />
            </label>
            <button disabled={busy}>Save policy version</button>
          </form>
          {(q.data as Policy[] | undefined)?.map((p, i) => (
            <article className="case" key={p.id}>
              <span className="badge">
                {i === 0 ? "Current version" : "Previous version"}
              </span>
              <h2>{p.name}</h2>
              <p>
                Review threshold: {p.max_invoice_amount} · Price tolerance:{" "}
                {p.price_tolerance}
              </p>
              <p>Allowed currencies: {p.allowed_currencies.join(", ")}</p>
              <p className="mono">Version {p.id}</p>
            </article>
          ))}
        </>
      )}
      {kind === "quotations" && (
        <>
          <p>
            Compare quoted totals for identical products, quantities and
            currency. Price ranking never awards a contract automatically.
          </p>
          <div className="case">
            {(q.data as Doc[] | undefined)
              ?.filter((d) => d.extracted.kind === "quotation")
              .map((d) => (
                <label className="quote-choice" key={d.id}>
                  <input
                    type="checkbox"
                    checked={selected.includes(d.id)}
                    onChange={(e) =>
                      setSelected(
                        e.target.checked
                          ? [...selected, d.id]
                          : selected.filter((id) => id !== d.id),
                      )
                    }
                  />
                  {d.extracted.identifier} — {d.extracted.supplier}
                </label>
              ))}
            <button
              disabled={busy || selected.length < 2}
              onClick={async () => {
                const result = (await save("/quotations/compare", {
                  document_ids: selected,
                })) as { rows: typeof comparison } | undefined;
                if (result) setComparison(result.rows);
              }}
            >
              Compare selected quotations
            </button>
          </div>
          {comparison.map((row, i) => (
            <article className="case" key={i}>
              <h2>{row.supplier}</h2>
              <p>
                {row.currency} {row.quoted_total}
              </p>
              <span className="badge">
                Price rank {i + 1} · human selection required
              </span>
            </article>
          ))}
        </>
      )}
      {kind === "reports" && (
        <>
          <p>
            Reports contain the persisted result and review state. Stale cases
            must be recalculated before export.
          </p>
          {(q.data as Case[] | undefined)?.map((c) => (
            <article className="case" key={c.id}>
              <span className="mono">{c.id}</span>
              <p>
                {c.result.status} · {c.review_state}
              </p>
              <div className="actions">
                <button onClick={() => void download(c.id, "csv")}>
                  Download CSV
                </button>
                <button onClick={() => void download(c.id, "pdf")}>
                  Download PDF
                </button>
              </div>
            </article>
          ))}
        </>
      )}
      {kind === "jobs" && (
        <>
          <p>
            Persistent CPU queue. Failed jobs can be retried up to three
            attempts. Use Reprocess in the inbox to queue work.
          </p>
          {(
            q.data as
              | {
                  id: string;
                  document_id: string;
                  status: string;
                  attempts: number;
                  error_type?: string;
                }[]
              | undefined
          )?.map((j) => (
            <article className="case" key={j.id}>
              <span className="badge">{j.status}</span>
              <p className="mono">{j.document_id}</p>
              <p>
                Attempts: {j.attempts} {j.error_type || ""}
              </p>
              {j.status === "failed" && j.attempts < 3 && (
                <button onClick={() => void save(`/jobs/${j.id}/retry`, {})}>
                  Retry job
                </button>
              )}
            </article>
          ))}
        </>
      )}
      {kind === "evaluation" && q.data && (
        <>
          <p>
            Measured development-fixture results. These are not held-out
            extraction accuracy or production reliability claims.
          </p>
          <pre className="case">{JSON.stringify(q.data, null, 2)}</pre>
        </>
      )}
    </>
  );
}
