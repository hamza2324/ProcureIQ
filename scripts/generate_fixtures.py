"""Small independently labeled synthetic procurement corpus (no real suppliers)."""

import json
from pathlib import Path

import pymupdf

SCENARIOS = {
    "matching": (100, 100, 500, "MATCHED", "0.00"),
    "overbilling": (100, 105, 500, "REVIEW_REQUIRED", "2500.00"),
    "partial_delivery": (95, 100, 500, "REVIEW_REQUIRED", "2500.00"),
    "incorrect_price": (100, 100, 550, "REVIEW_REQUIRED", "0.00"),
    "duplicate_invoice": (100, 100, 500, "REVIEW_REQUIRED", "50000.00"),
    "missing_receipt": (None, 100, 500, "REVIEW_REQUIRED", None),
}


def pdf_bytes(kind, identifier, po, quantity, price):
    pdf = pymupdf.open()
    page = pdf.new_page()
    title = {
        "purchase_order": "PURCHASE ORDER",
        "invoice": "SUPPLIER INVOICE",
        "receipt": "GOODS RECEIVED NOTE",
    }[kind]
    lines = [
        title,
        f"Document ID: {identifier}",
        "Supplier: Cedar Works Fictional Ltd",
        "Date: 2026-11-20",
        f"PO Reference: {po}",
        "Currency: PKR",
        "",
        "SKU | Description | Quantity | Unit price",
        f"CW-100 | Industrial valve | {quantity} | {price}",
        "",
        f"Subtotal: {quantity * price}",
        "Tax: 0",
        "Discount: 0",
        f"Total: {quantity * price}",
        "",
        "SYNTHETIC DOCUMENT - NOT VALID FOR PAYMENT",
    ]
    for index, line in enumerate(lines):
        page.insert_text((50, 55 + index * 25), line, fontsize=12)
    result = pdf.tobytes()
    pdf.close()
    return result


def generate(root=Path("datasets/synthetic")):
    manifest = []
    for name, (received, billed, price, status, unsupported) in SCENARIOS.items():
        folder = root / name
        folder.mkdir(parents=True, exist_ok=True)
        po = f"PO-{name}"
        documents = [("purchase_order", po, 100, 500), ("invoice", f"INV-{name}", billed, price)]
        if received is not None:
            documents.append(("receipt", f"GRN-{name}", received, 500))
        if name == "duplicate_invoice":
            documents.append(("invoice", f"INV-{name}", billed, price))
        for index, (kind, identifier, quantity, unit_price) in enumerate(documents):
            content = pdf_bytes(kind, identifier, po, quantity, unit_price)
            # A separate revised PDF file, same invoice identity, distinct content hash.
            if name == "duplicate_invoice" and index == 3:
                with pymupdf.open(stream=content, filetype="pdf") as pdf:
                    pdf[0].insert_text((50, 740), "COPY FOR REVIEW")
                    content = pdf.tobytes()
            path = folder / f"{index}-{kind}.pdf"
            path.write_bytes(content)
            with pymupdf.open(stream=content, filetype="pdf") as pdf:
                pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2)).save(
                    str(path.with_suffix(".png"))
                )
        manifest.append(
            {
                "scenario": name,
                "expected_status": status,
                "unsupported_amount": unsupported,
                "pdf_count": len(documents),
                "split": "development",
                "layout_family": "labeled-pipe-v1",
            }
        )
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    print(json.dumps(generate(), indent=2))
