"""CPU OCR with bundled Paddle-derived ONNX models; no external document requests."""

import io
from functools import lru_cache

import numpy as np
from PIL import Image


@lru_cache(maxsize=1)
def engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=2)


def recognize(content, scale=1.0):
    with Image.open(io.BytesIO(content)) as image:
        pixels = np.array(image.convert("RGB"))[:, :, ::-1].copy()
    rows, _ = engine()(pixels)
    blocks = []
    for box, text, confidence in rows or []:
        xs = [p[0] / scale for p in box]
        ys = [p[1] / scale for p in box]
        blocks.append(
            {
                "bbox": [float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))],
                "text": text,
                "confidence": float(confidence),
                "method": "rapidocr_onnx",
            }
        )
    # Group cells on the same baseline without inventing their contents.
    lines = []
    for block in sorted(blocks, key=lambda b: (b["bbox"][1], b["bbox"][0])):
        group = next(
            (g for g in lines if abs(g[0]["bbox"][1] - block["bbox"][1]) < 8 / scale), None
        )
        if group is None:
            lines.append([block])
        else:
            group.append(block)
    result = []
    for group in lines:
        group.sort(key=lambda b: b["bbox"][0])
        result.append(
            {
                "bbox": [
                    min(b["bbox"][0] for b in group),
                    min(b["bbox"][1] for b in group),
                    max(b["bbox"][2] for b in group),
                    max(b["bbox"][3] for b in group),
                ],
                "text": " ".join(b["text"] for b in group),
                "confidence": min(b["confidence"] for b in group),
                "method": "rapidocr_onnx",
            }
        )
    return result
