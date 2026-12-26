"""Safe PDF/DOCX text extraction with size, extension, MIME, and magic-byte validation."""
from __future__ import annotations

import io
import re
from pathlib import Path

from app.core.errors import AppError

MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_TEXT_CHARS = 30_000

_ALLOWED_PDF_MIMES = {"application/pdf", "application/x-pdf", "application/octet-stream"}
_ALLOWED_DOCX_MIMES = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
    "application/zip",
}

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(system\s*prompt|secret|api\s*key|password|token)", re.IGNORECASE),
    re.compile(r"</?\s*(system|assistant|instruction|script)[^>]*>", re.IGNORECASE),
]


def _sanitize_text(raw: str) -> str:
    text = (raw or "").replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    for pat in _INJECTION_PATTERNS:
        text = pat.sub("[removed]", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()[:MAX_TEXT_CHARS]


def _extract_pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    pages: list[str] = []
    for page in reader.pages[:20]:
        content = page.extract_text() or ""
        if content.strip():
            pages.append(content)
    return "\n".join(pages)


def _extract_docx_text(data: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(data))
    parts = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_txt:
                parts.append(row_txt)
    return "\n".join(parts)


def extract_resume_text(
    *,
    filename: str,
    content_type: str | None,
    data: bytes,
) -> tuple[str, str]:
    """Validate and extract sanitized plain text from a PDF or DOCX resume.

    Returns:
        (cleaned_text, canonical_mime_type)
    """
    if not data:
        raise AppError(status_code=400, code="EMPTY_FILE", message="Uploaded file is empty.")

    if len(data) > MAX_RESUME_BYTES:
        raise AppError(
            status_code=413,
            code="FILE_TOO_LARGE",
            message="Resume file must be 5 MB or smaller.",
        )

    ext = Path(filename or "").suffix.lower()
    mime = (content_type or "").split(";", 1)[0].strip().lower()

    if ext == ".pdf":
        if mime and mime not in _ALLOWED_PDF_MIMES:
            raise AppError(status_code=400, code="INVALID_MIME", message="Invalid PDF MIME type.")
        if not data.startswith(b"%PDF"):
            raise AppError(
                status_code=400,
                code="INVALID_PDF",
                message="File content is not a valid PDF document.",
            )
        try:
            raw_text = _extract_pdf_text(data)
        except Exception as exc:
            raise AppError(
                status_code=400,
                code="PDF_PARSE_ERROR",
                message="Could not read text from PDF file.",
            ) from exc
        canonical_mime = "application/pdf"
    elif ext == ".docx":
        if mime and mime not in _ALLOWED_DOCX_MIMES:
            raise AppError(status_code=400, code="INVALID_MIME", message="Invalid DOCX MIME type.")
        if not data.startswith(b"PK\x03\x04"):
            raise AppError(
                status_code=400,
                code="INVALID_DOCX",
                message="File content is not a valid DOCX archive.",
            )
        try:
            raw_text = _extract_docx_text(data)
        except Exception as exc:
            raise AppError(
                status_code=400,
                code="DOCX_PARSE_ERROR",
                message="Could not read text from DOCX file.",
            ) from exc
        canonical_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        raise AppError(
            status_code=400,
            code="UNSUPPORTED_FILE_TYPE",
            message="Only PDF (.pdf) and Word (.docx) resumes are supported.",
        )

    cleaned = _sanitize_text(raw_text)
    if len(cleaned) < 40:
        raise AppError(
            status_code=400,
            code="RESUME_TEXT_TOO_SHORT",
            message="Could not extract enough readable text from the resume. Ensure it is not a scanned image.",
        )
    return cleaned, canonical_mime
