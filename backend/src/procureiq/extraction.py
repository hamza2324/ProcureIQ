"""Bounded native-PDF extraction. Rules support explicit labeled procurement forms.

No inference of absent financial fields. Scans require a separate OCR adapter.
"""

import io
import re
from decimal import Decimal, InvalidOperation

import pymupdf
from PIL import Image
from pydantic import BaseModel, Field

MAX_BYTES = 10 * 1024 * 1024


class Line(BaseModel):
    sku: str
    description: str
    quantity: Decimal = Field(ge=0, max_digits=18, decimal_places=4)
    unit_price: Decimal = Field(ge=0, max_digits=18, decimal_places=4)
    evidence: list[int]


class Extracted(BaseModel):
    kind: str = "unknown"
    identifier: str | None = None
    supplier: str | None = None
    po_reference: str | None = None
    date: str | None = None
    currency: str | None = None
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    discount: Decimal | None = None
    total: Decimal | None = None
    lines: list[Line] = []
    field_evidence: dict[str, list[int]] = {}
    warnings: list[str] = []


def extract(content: bytes, ocr_enabled=False):
    if not content or len(content) > MAX_BYTES:
        raise ValueError("File must be nonempty and at most 10 MiB")
    pages = []
    if content.startswith(b"%PDF-"):
        media = "application/pdf"
        try:
            with pymupdf.open(stream=content, filetype="pdf") as pdf:
                if pdf.is_encrypted or not 1 <= len(pdf) <= 30:
                    raise ValueError("Encrypted PDF or page limit exceeded (30)")
                for page in pdf:
                    blocks = []
                    for block in page.get_text("blocks"):
                        if block[6] == 0:
                            blocks.append({"bbox": list(block[:4]), "text": block[4]})
                    if not blocks and ocr_enabled:
                        from procureiq.ocr import recognize

                        if page.rect.width * page.rect.height * 4 > 20_000_000:
                            raise ValueError("Rendered PDF page exceeds OCR pixel budget")
                        blocks = recognize(
                            page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).tobytes("png"), scale=2
                        )
                    pages.append(
                        {
                            "page": page.number + 1,
                            "width": page.rect.width,
                            "height": page.rect.height,
                            "blocks": blocks,
                        }
                    )
        except (RuntimeError, pymupdf.FileDataError) as exc:
            raise ValueError("Malformed PDF") from exc
    elif content.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        try:
            with Image.open(io.BytesIO(content)) as image:
                if image.width * image.height > 20_000_000 or image.n_frames != 1:
                    raise ValueError("Image exceeds 20 megapixels or has multiple frames")
                image.verify()
                media = "image/png" if image.format == "PNG" else "image/jpeg"
                pages = [{"page": 1, "width": image.width, "height": image.height, "blocks": []}]
            if ocr_enabled:
                from procureiq.ocr import recognize

                pages[0]["blocks"] = recognize(content)
        except (OSError, Image.DecompressionBombError) as exc:
            raise ValueError("Malformed or oversized image") from exc
    else:
        raise ValueError("Supported file signatures: PDF, PNG, JPEG")
    result = Extracted()
    text = "\n".join(b["text"] for p in pages for b in p["blocks"])
    for heading, kind in [
        ("PURCHASE ORDER", "purchase_order"),
        ("GOODS RECEIVED NOTE", "receipt"),
        ("DELIVERY RECEIPT", "receipt"),
        ("SUPPLIER INVOICE", "invoice"),
        ("SUPPLIER QUOTATION", "quotation"),
    ]:
        if re.sub(r"\s+", "", heading) in re.sub(r"\s+", "", text.upper()):
            result.kind = kind
            break
    labels = {
        "Document ID": "identifier",
        "Supplier": "supplier",
        "PO Reference": "po_reference",
        "Currency": "currency",
        "Date": "date",
        "Subtotal": "subtotal",
        "Tax": "tax",
        "Discount": "discount",
        "Total": "total",
    }
    for pi, page in enumerate(pages):
        for bi, block in enumerate(page["blocks"]):
            for row in block["text"].splitlines():
                for label, field in labels.items():
                    label_pattern = r"\s*".join(re.escape(part) for part in label.split())
                    match = re.fullmatch(label_pattern + r":\s*(.+)", row.strip(), re.IGNORECASE)
                    if match:
                        try:
                            value = (
                                Decimal(match[1].replace(",", ""))
                                if field in {"subtotal", "tax", "discount", "total"}
                                else match[1]
                            )
                            if isinstance(value, Decimal) and (
                                not value.is_finite() or abs(value) > Decimal("1e15")
                            ):
                                raise ValueError("Invalid amount")
                            if (
                                getattr(result, field) is not None
                                and getattr(result, field) != value
                            ):
                                result.warnings.append(f"Conflicting {field}")
                            else:
                                setattr(result, field, value)
                                result.field_evidence[field] = [pi, bi]
                        except (InvalidOperation, ValueError):
                            result.warnings.append(f"Invalid {field}")
                # Explicit pipe-separated rows; arbitrary table layouts remain unsupported.
                match = re.fullmatch(r"([^|]+)\|([^|]+)\|\s*([\d.]+)\s*\|\s*([\d.]+)", row.strip())
                if match:
                    try:
                        result.lines.append(
                            Line(
                                sku=match[1].strip(),
                                description=match[2].strip(),
                                quantity=match[3],
                                unit_price=match[4],
                                evidence=[pi, bi],
                            )
                        )
                    except ValueError:
                        result.warnings.append("Invalid line")
    if not text.strip():
        result.warnings.append("OCR required; native text unavailable")
    if not result.lines:
        result.warnings.append("No supported line-item rows; manual extraction required")
    if result.kind == "unknown":
        result.warnings.append("Document classification requires review")
    for required in ["identifier", "supplier", "currency", "po_reference"]:
        if getattr(result, required) is None:
            result.warnings.append(f"Missing {required}; review required")
    output = result.model_dump(mode="json")
    output["method"] = (
        "rapidocr_onnx"
        if any(b.get("method") == "rapidocr_onnx" for p in pages for b in p["blocks"])
        else "native_pdf"
    )
    return media, pages, output
