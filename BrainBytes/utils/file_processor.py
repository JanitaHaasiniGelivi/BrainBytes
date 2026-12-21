"""In-memory image and PDF processing utilities for BrainBytes.

Uploaded student documents are processed in memory using Pillow and PyPDF
and are never permanently saved to disk by default.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from utils.validators import validate_uploaded_file

MAX_IMAGE_DIMENSION = 2048
MIN_MEANINGFUL_PDF_CHARS = 40


class FileProcessingError(Exception):
    """Raised when an uploaded image or PDF cannot be safely processed."""


@dataclass
class ProcessedImage:
    """Validated image ready to be previewed and sent to Gemini."""

    data: bytes
    mime_type: str
    width: int
    height: int
    filename: str
    size_bytes: int


@dataclass
class ProcessedPDF:
    """Validated PDF with extracted text and a flag for scanned documents."""

    data: bytes
    mime_type: str
    extracted_text: str
    page_count: int
    is_scanned_or_empty: bool
    filename: str
    size_bytes: int


def process_image(file_bytes: bytes, filename: str) -> ProcessedImage:
    """Validate, verify, and optimize an uploaded JPG/PNG image in memory."""
    is_valid, error = validate_uploaded_file(
        filename=filename,
        file_size_bytes=len(file_bytes),
        expected_kind="image",
    )
    if not is_valid:
        raise FileProcessingError(error or "Invalid image file.")

    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            original_format = (img.format or "").upper()
            # Correct phone photo rotation using EXIF orientation if present
            img = ImageOps.exif_transpose(img)

            # Resize very large images to keep API requests fast and light
            if max(img.size) > MAX_IMAGE_DIMENSION:
                img.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION), Image.Resampling.LANCZOS)

            output = io.BytesIO()
            if original_format == "PNG" and img.mode in ("RGBA", "LA"):
                img.save(output, format="PNG", optimize=True)
                mime_type = "image/png"
            elif original_format == "PNG":
                img.convert("RGB").save(output, format="PNG", optimize=True)
                mime_type = "image/png"
            else:
                img.convert("RGB").save(output, format="JPEG", quality=88, optimize=True)
                mime_type = "image/jpeg"

            processed_bytes = output.getvalue()
            width, height = img.size
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise FileProcessingError(
            "Could not read this image file. Please make sure it is a valid, uncorrupted JPG or PNG image."
        ) from exc

    return ProcessedImage(
        data=processed_bytes,
        mime_type=mime_type,
        width=width,
        height=height,
        filename=filename,
        size_bytes=len(processed_bytes),
    )


def process_pdf(file_bytes: bytes, filename: str) -> ProcessedPDF:
    """Validate a PDF and extract readable text using PyPDF in memory.

    If little or no text is found (for example, a scanned or handwritten PDF),
    `is_scanned_or_empty` is set to True so the AI engine can send the raw PDF
    directly to Gemini's document understanding API.
    """
    is_valid, error = validate_uploaded_file(
        filename=filename,
        file_size_bytes=len(file_bytes),
        expected_kind="pdf",
    )
    if not is_valid:
        raise FileProcessingError(error or "Invalid PDF file.")

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except (PdfReadError, OSError, ValueError) as exc:
        raise FileProcessingError(
            "Could not open this PDF. It may be corrupted or saved in an unsupported format."
        ) from exc

    if reader.is_encrypted:
        raise FileProcessingError(
            "This PDF is password-protected. Please unlock it or export an unprotected copy before uploading."
        )

    page_count = len(reader.pages)
    if page_count == 0:
        raise FileProcessingError("This PDF appears to have zero pages.")

    text_chunks: list[str] = []
    for index, page in enumerate(reader.pages, start=1):
        try:
            page_text = (page.extract_text() or "").strip()
        except Exception:
            page_text = ""
        if page_text:
            text_chunks.append(f"--- Page {index} ---\n{page_text}")

    combined_text = "\n\n".join(text_chunks).strip()
    meaningful_length = len("".join(combined_text.split()))
    is_scanned_or_empty = meaningful_length < MIN_MEANINGFUL_PDF_CHARS

    return ProcessedPDF(
        data=file_bytes,
        mime_type="application/pdf",
        extracted_text=combined_text,
        page_count=page_count,
        is_scanned_or_empty=is_scanned_or_empty,
        filename=filename,
        size_bytes=len(file_bytes),
    )
