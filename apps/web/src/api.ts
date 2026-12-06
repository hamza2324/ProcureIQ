const base = import.meta.env.VITE_API_URL || "/api/v1";
export type Doc = {
  id: string;
  filename: string;
  status: string;
  media_type: string;
  pages: {
    width: number;
    height: number;
    blocks: { bbox: number[]; text: string }[];
  }[];
  extracted: {
    kind: string;
    identifier: string | null;
    supplier: string | null;
    currency: string | null;
    lines: {
      sku: string;
      description: string;
      quantity: string;
      unit_price: string;
      evidence: number[];
    }[];
    warnings: string[];
    field_evidence: Record<string, number[]>;
    [key: string]: unknown;
  };
};
export type Case = {
  id: string;
  review_state: string;
  investigation: { summary?: string };
  result: {
    status: string;
    currency: string;
    comparisons: {
      sku: string;
      ordered: string;
      received: string;
      billed: string;
      unmatched_units: string;
      unsupported_amount: string;
    }[];
    findings: { code: string; message: string; document_ids: string[] }[];
  };
};
export async function api<T>(
  path: string,
  key: string,
  options: RequestInit = {},
): Promise<T> {
  if (key === "recorded-demo") {
    if (options.method && options.method !== "GET")
      throw Error(
        "Recorded demonstration is read-only; no live backend is connected.",
      );
    const data = await fetch(
      import.meta.env.BASE_URL + "demo/recorded.json",
    ).then((r) => r.json());
    if (path === "/documents") return data.documents as T;
    if (path === "/cases") return data.cases as T;
    if (path === "/audit") return [] as T;
    if (path === "/me")
      return { name: "Recorded synthetic demonstration", role: "auditor" } as T;
    throw Error("Unavailable in recorded demonstration");
  }
  const r = await fetch(base + path, {
    ...options,
    credentials: "include",
    headers: {
      ...(key === "desktop" ? {} : { Authorization: `Bearer ${key}` }),
      ...(options.body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
    },
  });
  if (!r.ok) {
    const b = await r.json().catch(() => ({}));
    throw Error(
      typeof b.detail === "string" ? b.detail : `Request failed (${r.status})`,
    );
  }
  return r.json();
}
export async function blob(path: string, key: string) {
  if (key === "recorded-demo") {
    if (path.startsWith("/documents/"))
      return fetch(
        import.meta.env.BASE_URL + "demo/" + path.split("/")[2] + ".pdf",
      ).then((r) => r.blob());
    const data = await fetch(
      import.meta.env.BASE_URL + "demo/recorded.json",
    ).then((r) => r.json());
    return new Blob(
      [
        JSON.stringify(
          {
            ...data.cases[0],
            financial_approval: false,
            mode: "recorded_fixture",
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    );
  }
  const r = await fetch(base + path, {
    credentials: "include",
    headers: key === "desktop" ? {} : { Authorization: `Bearer ${key}` },
  });
  if (!r.ok) throw Error(`Download failed (${r.status})`);
  return r.blob();
}
