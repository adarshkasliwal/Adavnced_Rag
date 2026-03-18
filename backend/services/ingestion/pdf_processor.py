"""PDF processing pipeline using PyMuPDF (fitz)."""
import hashlib
import io
import os
from pathlib import Path
from typing import Optional
from uuid import UUID

import fitz  # PyMuPDF
import structlog
from PIL import Image

from core.config import settings
from core.exceptions import (
    FileTooLargeError,
    InvalidFileTypeError,
)

logger = structlog.get_logger(__name__)


def compute_sha256(data: bytes) -> str:
    """Compute SHA-256 hash of file bytes."""
    return hashlib.sha256(data).hexdigest()


def validate_pdf(filename: str, data: bytes) -> None:
    """Validate file type and size constraints."""
    if not filename.lower().endswith(".pdf"):
        raise InvalidFileTypeError(filename)
    size_mb = len(data) / (1024 * 1024)
    if size_mb > settings.max_upload_size_mb:
        raise FileTooLargeError(filename, settings.max_upload_size_mb)


def extract_text_pages(pdf_bytes: bytes) -> list[dict]:
    """
    Extract text from each page of a PDF.

    Returns a list of dicts with:
      - page_number (1-indexed)
      - text
      - is_scanned (bool)
    """
    pages: list[dict] = []
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        is_scanned = len(text) < 50 and len(page.get_images()) > 0
        pages.append(
            {
                "page_number": page_num,
                "text": text,
                "is_scanned": is_scanned,
            }
        )
    doc.close()
    return pages


def ocr_page(page: fitz.Page) -> str:
    """OCR fallback for scanned pages using pytesseract."""
    try:
        import pytesseract

        pix = page.get_pixmap(dpi=200)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        return pytesseract.image_to_string(img)
    except ImportError:
        logger.warning("pytesseract not available, OCR skipped")
        return ""
    except Exception as exc:
        logger.error("OCR failed", error=str(exc))
        return ""


def extract_page_count(pdf_bytes: bytes) -> int:
    """Return total number of pages in the PDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    count = doc.page_count
    doc.close()
    return count


async def extract_images_from_pdf(
    pdf_bytes: bytes,
    project_id: UUID,
    document_id: UUID,
) -> list[dict]:
    """
    Extract embedded images from all PDF pages.

    Saves images to /data/images/{project_id}/{document_id}/page_{n}_{i}.png
    Returns list of dicts with image_path and page_number.
    """
    save_dir = Path(settings.images_dir) / str(project_id) / str(document_id)
    save_dir.mkdir(parents=True, exist_ok=True)

    extracted: list[dict] = []
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    for page_num, page in enumerate(doc, start=1):
        images = page.get_images(full=True)
        for img_idx, img_info in enumerate(images):
            xref = img_info[0]
            try:
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                ext = base_image.get("ext", "png")
                filename = f"page_{page_num}_{img_idx}.{ext}"
                image_path = save_dir / filename

                with open(image_path, "wb") as f:
                    f.write(image_bytes)

                extracted.append(
                    {
                        "page_number": page_num,
                        "image_path": str(image_path),
                    }
                )
            except Exception as exc:
                logger.warning(
                    "Failed to extract image",
                    page=page_num,
                    img_idx=img_idx,
                    error=str(exc),
                )

    doc.close()
    return extracted
