"""Development-fixture measurements, never a held-out accuracy claim."""

import json
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

from procureiq.extraction import extract
from procureiq.reconciliation import reconcile


def evaluate():
    root = Path("datasets/synthetic")
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    rows = []
    started = perf_counter()
    for expected in manifest:
        documents = []
        for path in sorted((root / expected["scenario"]).glob("*.pdf")):
            _, _, fields = extract(path.read_bytes())
            documents.append(SimpleNamespace(id=path.name, extracted=fields))
        result = reconcile(documents)
        rows.append(
            {
                "scenario": expected["scenario"],
                "documents": len(documents),
                "status_correct": result["status"] == expected["expected_status"],
                "unsupported_amount_correct": expected["unsupported_amount"] is None
                or result["comparisons"][0]["unsupported_amount"] == expected["unsupported_amount"],
            }
        )
    output = {
        "scope": "development fixtures; one known layout family; no held-out claims",
        "native_pdf_count": 18,
        "scanned_png_count": 18,
        "scenario_count": 6,
        "status_checks_passed": sum(r["status_correct"] for r in rows),
        "amount_checks_passed": sum(r["unsupported_amount_correct"] for r in rows),
        "amount_checks_note": "Includes one not-applicable missing-document case; five numerical comparisons.",
        "elapsed_seconds": perf_counter() - started,
        "results": rows,
    }
    Path("benchmarks/development-results.json").write_text(
        json.dumps(output, indent=2), encoding="utf-8"
    )
    assert all(r["status_correct"] and r["unsupported_amount_correct"] for r in rows)
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    evaluate()
