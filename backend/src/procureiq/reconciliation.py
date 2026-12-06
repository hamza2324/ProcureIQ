"""Deterministic conservative three-way comparison; no payment approval."""

import re
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from procureiq.matching import propose_lines


def normalize(value):
    return re.sub(r"[^a-z0-9]", "", (value or "").lower())


def reconcile(documents, tolerance=Decimal("0.01"), price_tolerance=None):
    findings, comparisons = [], []
    groups = defaultdict(list)
    for doc in documents:
        groups[doc.extracted["kind"]].append(doc)

    def finding(code, message, ids, amount=None):
        findings.append(
            {
                "code": code,
                "message": message,
                "document_ids": ids,
                "amount": str(amount) if amount is not None else None,
            }
        )

    ids = [d.id for d in documents]
    if any(not groups[k] for k in ("purchase_order", "invoice", "receipt")):
        finding("MISSING_DOCUMENT", "Purchase order, invoice and receipt are required.", ids)
    if len(groups["purchase_order"]) != 1:
        finding("AMBIGUOUS_PO", "Exactly one purchase order is supported per case.", ids)
    if findings:
        return {
            "status": "REVIEW_REQUIRED",
            "findings": findings,
            "comparisons": [],
            "currency": None,
        }
    po = groups["purchase_order"][0]
    currency = po.extracted.get("currency")
    coherent = True
    if currency not in {"PKR", "USD", "EUR", "GBP"}:
        finding(
            "UNSUPPORTED_CURRENCY",
            "Only explicitly configured two-decimal currencies are supported.",
            ids,
        )
        coherent = False
    for doc in documents:
        x = doc.extracted
        if not x.get("identifier"):
            finding("MISSING_IDENTIFIER", "Document identifier is required.", [doc.id])
        if not x.get("supplier") or normalize(x["supplier"]) != normalize(
            po.extracted.get("supplier")
        ):
            finding(
                "SUPPLIER_MISMATCH",
                "Supplier identity requires review; no automatic merge.",
                [po.id, doc.id],
            )
            coherent = False
        if not currency or x.get("currency") != currency:
            finding(
                "CURRENCY_MISMATCH",
                "Do not compare amounts in different or unknown currencies.",
                [po.id, doc.id],
            )
            coherent = False
        if not x.get("po_reference") or x["po_reference"] != po.extracted.get("identifier"):
            finding(
                "REFERENCE_MISMATCH", "PO reference must match the selected order.", [po.id, doc.id]
            )
            coherent = False
        if x.get("warnings") or not x.get("lines"):
            finding("EXTRACTION_UNCERTAIN", "Extraction warnings require manual review.", [doc.id])
        if x.get("kind") in ("invoice", "purchase_order"):
            subtotal = sum(
                (Decimal(l["quantity"]) * Decimal(l["unit_price"]) for l in x["lines"]), Decimal(0)
            )
            if x.get("subtotal") is None or abs(subtotal - Decimal(x["subtotal"])) > tolerance:
                finding(
                    "SUBTOTAL_MISMATCH", "Line arithmetic differs from stated subtotal.", [doc.id]
                )
            if any(x.get(k) is None for k in ("total", "tax", "discount")):
                finding("MISSING_TOTAL", "Total, tax and discount must be explicit.", [doc.id])
            elif (
                abs(subtotal + Decimal(x["tax"]) - Decimal(x["discount"]) - Decimal(x["total"]))
                > tolerance
            ):
                finding(
                    "TOTAL_MISMATCH",
                    "Subtotal plus tax minus discount differs from total.",
                    [doc.id],
                )
    seen = set()
    for invoice in groups["invoice"]:
        key = (normalize(invoice.extracted.get("supplier")), invoice.extracted.get("identifier"))
        if key in seen:
            finding(
                "DUPLICATE_INVOICE",
                "Repeated supplier/invoice identifier; review duplicate candidate.",
                [invoice.id],
            )
        seen.add(key)
    if coherent:
        rows = defaultdict(lambda: defaultdict(list))
        for doc in documents:
            for line in doc.extracted["lines"]:
                rows[normalize(line["sku"])][doc.extracted["kind"]].append((doc, line))
        for kinds in rows.values():
            order = kinds["purchase_order"]
            if len(order) != 1:
                finding(
                    "AMBIGUOUS_LINE",
                    "SKU missing from order or repeated; no forced assignment.",
                    ids,
                )
                continue
            ordered = Decimal(order[0][1]["quantity"])
            price = Decimal(order[0][1]["unit_price"])
            received = sum((Decimal(l["quantity"]) for _, l in kinds["receipt"]), Decimal(0))
            billed = sum((Decimal(l["quantity"]) for _, l in kinds["invoice"]), Decimal(0))
            unsupported = max(Decimal(0), billed - received)
            evidence = [
                {"document_id": d.id, "page_block": l["evidence"]}
                for group in kinds.values()
                for d, l in group
            ]
            comparisons.append(
                {
                    "sku": order[0][1]["sku"],
                    "ordered": str(ordered),
                    "received": str(received),
                    "billed": str(billed),
                    "unit_price": str(price),
                    "unmatched_units": str(unsupported),
                    "unsupported_amount": str(
                        (unsupported * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    ),
                    "evidence": evidence,
                }
            )
            if unsupported:
                finding(
                    "UNRECEIVED_QUANTITY",
                    f"{unsupported} invoiced units lack receipt evidence.",
                    ids,
                    (unsupported * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                )
            if billed > ordered or received > ordered:
                finding(
                    "ORDER_QUANTITY_EXCEEDED", "Billed or received quantity exceeds order.", ids
                )
            for doc, line in kinds["invoice"]:
                difference = Decimal(line["unit_price"]) - price
                if abs(difference) > (
                    price_tolerance if price_tolerance is not None else tolerance
                ):
                    finding(
                        "PRICE_VARIANCE",
                        "Invoice unit price differs from order.",
                        [po.id, doc.id],
                        (difference * Decimal(line["quantity"])).quantize(
                            Decimal("0.01"), rounding=ROUND_HALF_UP
                        ),
                    )
    return {
        "status": "REVIEW_REQUIRED" if findings else "MATCHED",
        "currency": currency,
        "findings": findings,
        "comparisons": comparisons,
        "tolerance": str(tolerance),
        "rounding": "ROUND_HALF_UP; 2 decimals; only currencies with 2 minor digits supported",
        "matching_candidates": [
            {
                "document_id": doc.id,
                "proposals": propose_lines(po.extracted["lines"], doc.extracted["lines"]),
            }
            for doc in documents
            if doc.extracted["kind"] != "purchase_order"
            and any(
                normalize(l["sku"]) not in {normalize(p["sku"]) for p in po.extracted["lines"]}
                for l in doc.extracted["lines"]
            )
        ],
    }
