from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

import fitz  # PyMuPDF
import numpy as np
from PIL import Image

from app.config import PAGES_DIR
from app.schemas import BoundingBox, PageArtifact, ReadabilityStatus


@dataclass
class TextSpan:
    text: str
    page: int
    bbox: BoundingBox


@dataclass
class IngestedPage:
    page_number: int
    width: int
    height: int
    image_path: Path
    image_url: str
    full_text: str
    spans: List[TextSpan] = field(default_factory=list)
    readability_score: float = 100.0
    readability_status: ReadabilityStatus = "GOOD"
    blur_metric: float = 0.0
    contrast_metric: float = 0.0

    def to_artifact(self) -> PageArtifact:
        return PageArtifact(
            page_number=self.page_number,
            width=self.width,
            height=self.height,
            image_url=self.image_url,
            readability_score=round(self.readability_score, 1),
            readability_status=self.readability_status,
            blur_metric=round(self.blur_metric, 2),
            contrast_metric=round(self.contrast_metric, 2),
            text_length=len(self.full_text.strip()),
        )


@dataclass
class IngestedDocument:
    doc_id: str
    filename: str
    file_type: str
    file_size: int
    file_path: Path
    pages: List[IngestedPage] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return "\n\n".join(
            f"--- Page {p.page_number} ---\n{p.full_text}" for p in self.pages
        ).strip()

    @property
    def all_spans(self) -> List[TextSpan]:
        spans: List[TextSpan] = []
        for p in self.pages:
            spans.extend(p.spans)
        return spans


def compute_image_readability(img: Image.Image) -> Tuple[float, ReadabilityStatus, float, float]:
    """Compute deterministic image readability using Laplacian variance (sharpness) and contrast.

    Returns:
        (readability_score_0_100, status, blur_metric_laplacian_var, contrast_metric_std)
    """
    gray = img.convert("L")
    # Downscale very large images slightly for consistent blur scale
    max_dim = 1200
    if max(gray.size) > max_dim:
        scale = max_dim / max(gray.size)
        gray = gray.resize(
            (max(1, int(gray.width * scale)), max(1, int(gray.height * scale))),
            Image.Resampling.BILINEAR,
        )

    arr = np.asarray(gray, dtype=np.float32)
    contrast = float(np.std(arr))

    # 3x3 discrete Laplacian kernel: [[0,1,0],[1,-4,1],[0,1,0]]
    if arr.shape[0] >= 3 and arr.shape[1] >= 3:
        lap = (
            arr[:-2, 1:-1]
            + arr[2:, 1:-1]
            + arr[1:-1, :-2]
            + arr[1:-1, 2:]
            - 4.0 * arr[1:-1, 1:-1]
        )
        lap_var = float(np.var(lap))
    else:
        lap_var = 0.0

    # Clean rendered document pages typically have lap_var > 150 and contrast > 25.
    # Heavily blurred / low-contrast scans drop below lap_var < 35 or contrast < 12.
    sharpness_score = min(100.0, (lap_var / 140.0) * 100.0)
    contrast_score = min(100.0, (contrast / 35.0) * 100.0)
    score = 0.72 * sharpness_score + 0.28 * contrast_score
    score = max(0.0, min(100.0, score))

    if lap_var < 28.0 or contrast < 8.0 or score < 32.0:
        status: ReadabilityStatus = "UNREADABLE"
    elif lap_var < 75.0 or contrast < 13.0 or score < 62.0:
        status = "DEGRADED"
    else:
        status = "GOOD"

    return score, status, lap_var, contrast


def _normalize_bbox(
    rect: Tuple[float, float, float, float], page_width: float, page_height: float
) -> BoundingBox:
    x0, y0, x1, y1 = rect
    w = max(page_width, 1.0)
    h = max(page_height, 1.0)
    return BoundingBox(
        x0=max(0.0, min(1.0, x0 / w)),
        y0=max(0.0, min(1.0, y0 / h)),
        x1=max(0.0, min(1.0, x1 / w)),
        y1=max(0.0, min(1.0, y1 / h)),
    )


def ingest_document(
    doc_id: str,
    file_path: Path,
    filename: str,
    file_type: str,
) -> IngestedDocument:
    """Ingest a PDF or image file into page images, text spans, and readability metrics."""
    page_dir = PAGES_DIR / doc_id
    page_dir.mkdir(parents=True, exist_ok=True)
    file_size = file_path.stat().st_size
    ext = file_path.suffix.lower()

    pages: List[IngestedPage] = []

    if ext == ".pdf" or file_type == "application/pdf":
        doc = fitz.open(str(file_path))
        try:
            for idx, page in enumerate(doc):
                page_num = idx + 1
                rect = page.rect
                # Render page image at 150 DPI
                pix = page.get_pixmap(dpi=150, alpha=False)
                out_img_path = page_dir / f"page_{page_num}.png"
                pix.save(str(out_img_path))

                with Image.open(out_img_path) as pil_img:
                    r_score, r_status, lap_var, contrast = compute_image_readability(pil_img)
                    img_w, img_h = pil_img.size

                # Extract line-level text spans with bounding boxes
                spans: List[TextSpan] = []
                text_dict = page.get_text("dict")
                lines_text: List[str] = []
                for block in text_dict.get("blocks", []):
                    if block.get("type") != 0:
                        continue
                    for line in block.get("lines", []):
                        line_str = "".join(
                            s.get("text", "") for s in line.get("spans", [])
                        ).strip()
                        if not line_str:
                            continue
                        lines_text.append(line_str)
                        lb = line.get("bbox", block.get("bbox", (0, 0, rect.width, rect.height)))
                        spans.append(
                            TextSpan(
                                text=line_str,
                                page=page_num,
                                bbox=_normalize_bbox(lb, rect.width, rect.height),
                            )
                        )

                full_text = "\n".join(lines_text) if lines_text else page.get_text("text").strip()
                pages.append(
                    IngestedPage(
                        page_number=page_num,
                        width=img_w,
                        height=img_h,
                        image_path=out_img_path,
                        image_url=f"/static/pages/{doc_id}/page_{page_num}.png",
                        full_text=full_text,
                        spans=spans,
                        readability_score=r_score,
                        readability_status=r_status,
                        blur_metric=lap_var,
                        contrast_metric=contrast,
                    )
                )
        finally:
            doc.close()
    elif ext in {".png", ".jpg", ".jpeg"} or file_type.startswith("image/"):
        out_img_path = page_dir / "page_1.png"
        with Image.open(file_path) as pil_img:
            rgb_img = pil_img.convert("RGB")
            rgb_img.save(str(out_img_path), format="PNG")
            r_score, r_status, lap_var, contrast = compute_image_readability(rgb_img)
            img_w, img_h = rgb_img.size

        # Optional OCR only when pytesseract is installed and image is not completely unreadable
        ocr_text = ""
        ocr_spans: List[TextSpan] = []
        if r_status != "UNREADABLE":
            try:
                import pytesseract  # type: ignore

                ocr_text = pytesseract.image_to_string(str(out_img_path)).strip()
                if ocr_text:
                    for line in ocr_text.splitlines():
                        cleaned = line.strip()
                        if cleaned:
                            ocr_spans.append(
                                TextSpan(
                                    text=cleaned,
                                    page=1,
                                    bbox=BoundingBox(x0=0.05, y0=0.05, x1=0.95, y1=0.95),
                                )
                            )
            except Exception:
                ocr_text = ""

        pages.append(
            IngestedPage(
                page_number=1,
                width=img_w,
                height=img_h,
                image_path=out_img_path,
                image_url=f"/static/pages/{doc_id}/page_1.png",
                full_text=ocr_text,
                spans=ocr_spans,
                readability_score=r_score,
                readability_status=r_status,
                blur_metric=lap_var,
                contrast_metric=contrast,
            )
        )
    else:
        raise ValueError(f"Unsupported file format: {ext or file_type}. Upload PDF, JPG, or PNG.")

    return IngestedDocument(
        doc_id=doc_id,
        filename=filename,
        file_type=file_type,
        file_size=file_size,
        file_path=file_path,
        pages=pages,
    )
