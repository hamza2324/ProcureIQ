"""300 fictional document artifacts with held-out layout families and stored truth."""

import json
import random
from pathlib import Path

import pymupdf


def generate():
    root = Path("datasets/corpus")
    root.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2324)
    cases = []
    for index in range(50):
        split = "development" if index < 30 else "validation" if index < 40 else "test"
        family = {"development": "ledger", "validation": "compact", "test": "wide"}[split]
        folder = root / split / f"case-{index:03d}"
        folder.mkdir(parents=True, exist_ok=True)
        scenario = ["matched", "partial", "price", "overbilling", "duplicate", "missing_receipt"][
            index % 6
        ]
        # Balance missing/duplicate fixture counts: eight cases of each => 150 PDFs.
        ordered = rng.choice([40, 60, 80, 100, 120])
        price = rng.choice([125, 250, 500, 750])
        received = ordered - 5 if scenario == "partial" else ordered
        billed = ordered + 5 if scenario == "overbilling" else ordered
        invoice_price = price + 25 if scenario == "price" else price
        po = f"PO-C{index:03d}"
        supplier = f"Fictional Supplier {index % 7 + 1} Ltd"
        records = [
            ("purchase_order", po, ordered, price),
            ("invoice", f"INV-C{index:03d}", billed, invoice_price),
        ]
        if scenario != "missing_receipt":
            records.append(("receipt", f"GRN-C{index:03d}", received, price))
        if scenario == "duplicate":
            records.append(("invoice", f"INV-C{index:03d}", billed, invoice_price))
        truths = []
        for number, (kind, identifier, quantity, unit_price) in enumerate(records):
            title = {
                "purchase_order": "PURCHASE ORDER",
                "invoice": "SUPPLIER INVOICE",
                "receipt": "GOODS RECEIVED NOTE",
            }[kind]
            font = {"ledger": "helv", "compact": "cour", "wide": "tiro"}[family]
            size = {"ledger": 12, "compact": 10, "wide": 13}[family]
            x = {"ledger": 45, "compact": 90, "wide": 35}[family]
            y = {"ledger": 65, "compact": 85, "wide": 45}[family]
            rows = [
                title,
                f"Document ID: {identifier}",
                f"Supplier: {supplier}",
                "Date: 2026-11-21",
                f"PO Reference: {po}",
                "Currency: PKR",
                "",
                "SKU | Description | Quantity | Unit price",
                f"VAL-{index % 5} | Precision valve | {quantity} | {unit_price}",
                "",
                f"Subtotal: {quantity * unit_price}",
                "Tax: 0",
                "Discount: 0",
                f"Total: {quantity * unit_price}",
                "SYNTHETIC - NO PAYMENT VALIDITY",
            ]
            pdf = pymupdf.open()
            page = pdf.new_page()
            for row in rows:
                page.insert_text((x, y), row, fontname=font, fontsize=size)
                y += 25
            if number == 3:
                page.insert_text((45, 740), "Duplicate copy for review")
            path = folder / f"{number}-{kind}.pdf"
            pdf.save(path)
            page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(str(path.with_suffix(".png")))
            pdf.close()
            truths.append(
                {
                    "path": str(path.relative_to(root)).replace("\\", "/"),
                    "kind": kind,
                    "identifier": identifier,
                    "supplier": supplier,
                    "currency": "PKR",
                    "quantity": str(quantity),
                    "unit_price": str(unit_price),
                    "total": str(quantity * unit_price),
                }
            )
        unsupported = (
            None
            if scenario == "missing_receipt"
            else str((ordered if scenario == "duplicate" else max(0, billed - received)) * price)
            + ".00"
        )
        cases.append(
            {
                "id": f"case-{index:03d}",
                "split": split,
                "layout_family": family,
                "scenario": scenario,
                "documents": truths,
                "expected_status": "MATCHED" if scenario == "matched" else "REVIEW_REQUIRED",
                "unsupported_amount": unsupported,
            }
        )
    (root / "ground_truth.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
    print(
        f"Generated {sum(len(c['documents']) for c in cases)} native PDFs and equal scanned PNGs, three disjoint layout families."
    )


if __name__ == "__main__":
    generate()
