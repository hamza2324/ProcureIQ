"""Read actual held-out documents; compare extraction and financial results to saved truth."""

import argparse
import json
from decimal import Decimal
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

from procureiq.extraction import extract
from procureiq.reconciliation import reconcile


def evaluate(scans=False):
    root = Path("datasets/corpus")
    truth = json.loads((root / "ground_truth.json").read_text(encoding="utf-8"))
    splits = {}
    for split in ["development", "validation", "test"]:
        measured = {
            "documents": 0,
            "classification_correct": 0,
            "exact_fields_correct": 0,
            "exact_fields_total": 0,
            "scenario_status_correct": 0,
            "amount_correct": 0,
            "amount_applicable": 0,
            "case_count": 0,
            "errors": [],
        }
        started = perf_counter()
        for case in (c for c in truth if c["split"] == split):
            docs = []
            for expected in case["documents"]:
                path = root / expected["path"]
                path = path.with_suffix(".png") if scans else path
                _, _, fields = extract(path.read_bytes(), ocr_enabled=scans)
                docs.append(SimpleNamespace(id=path.name, extracted=fields))
                measured["documents"] += 1
                measured["classification_correct"] += fields["kind"] == expected["kind"]
                for name in ["identifier", "supplier", "currency", "total"]:
                    measured["exact_fields_total"] += 1
                    actual = fields.get(name)
                    correct = (
                        actual == expected[name]
                        if name != "total"
                        else actual is not None and Decimal(actual) == Decimal(expected[name])
                    )
                    measured["exact_fields_correct"] += correct
                if fields["kind"] != expected["kind"]:
                    measured["errors"].append(
                        {
                            "document": str(path),
                            "issue": "classification",
                            "observed": fields["kind"],
                        }
                    )
            result = reconcile(docs)
            measured["case_count"] += 1
            measured["scenario_status_correct"] += result["status"] == case["expected_status"]
            if case["unsupported_amount"] is not None:
                measured["amount_applicable"] += 1
                measured["amount_correct"] += (
                    bool(result["comparisons"])
                    and result["comparisons"][0]["unsupported_amount"] == case["unsupported_amount"]
                )
        measured["elapsed_seconds"] = perf_counter() - started
        splits[split] = measured
        print(
            split,
            measured["documents"],
            "documents;",
            measured["scenario_status_correct"],
            "/",
            measured["case_count"],
            "statuses",
            flush=True,
        )
    output = {
        "method": "rapidocr_onnx" if scans else "native_pdf",
        "scope": "synthetic single-line forms; layout families held out by split; no real-world accuracy claim",
        "splits": splits,
    }
    target = Path("benchmarks/ocr-results.json" if scans else "benchmarks/corpus-results.json")
    target.write_text(json.dumps(output, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scans", action="store_true")
    args = parser.parse_args()
    evaluate(args.scans)
