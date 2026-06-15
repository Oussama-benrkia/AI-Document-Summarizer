"""
document_service.py — Text extraction from uploaded PDF and TXT files.

All processing is done in-memory from raw bytes — no files are written to disk.

Supported formats:
  .pdf  → pypdf PdfReader (page-by-page text extraction)
  .txt  → UTF-8 with latin-1 fallback
"""

from __future__ import annotations

import io
import logging
from typing import Final

from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS: Final[frozenset[str]] = frozenset({".pdf", ".txt"})
MAX_FILE_SIZE_BYTES: Final[int] = 20 * 1024 * 1024  # 20 MB


class DocumentExtractionError(Exception):
    """Raised when text extraction fails for any recoverable reason."""


class UnsupportedFileTypeError(DocumentExtractionError):
    """Raised when the file extension is not .pdf or .txt."""


class EmptyDocumentError(DocumentExtractionError):
    """Raised when the file yields no extractable text content."""


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Extract text from all pages of a PDF given its raw bytes.

    Args:
        file_bytes: Raw bytes of the PDF file.

    Returns:
        Concatenated text from all pages, stripped of surrounding whitespace.

    Raises:
        DocumentExtractionError: If pypdf cannot parse the file.
        EmptyDocumentError: If no text can be extracted (e.g., scanned images).
    """
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except PdfReadError as exc:
        raise DocumentExtractionError(
            f"Cannot parse PDF — it may be corrupted or password-protected: {exc}"
        ) from exc
    except Exception as exc:
        raise DocumentExtractionError(
            f"Unexpected error reading PDF: {exc}"
        ) from exc

    page_texts: list[str] = []
    for page_num, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
            page_texts.append(text)
        except Exception as exc:
            logger.warning("Skipping page %d — extraction failed: %s", page_num, exc)

    full_text = "\n".join(page_texts).strip()
    if not full_text:
        raise EmptyDocumentError(
            "No text could be extracted from the PDF. "
            "The file may consist of scanned images without embedded text."
        )

    logger.info("PDF extracted: %d pages, %d characters.", len(reader.pages), len(full_text))
    return full_text


def extract_text_from_txt(file_bytes: bytes) -> str:
    """
    Decode a plain-text file, trying UTF-8 first then latin-1.

    Args:
        file_bytes: Raw bytes of the text file.

    Returns:
        Decoded string content.

    Raises:
        DocumentExtractionError: If the file cannot be decoded.
        EmptyDocumentError: If the file is blank after decoding.
    """
    for encoding in ("utf-8", "latin-1"):
        try:
            text = file_bytes.decode(encoding).strip()
            if encoding != "utf-8":
                logger.info("TXT file decoded with %s fallback.", encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise DocumentExtractionError(
            "Could not decode the text file. "
            "Please ensure it uses UTF-8 or latin-1 encoding."
        )

    if not text:
        raise EmptyDocumentError("The uploaded text file is empty.")

    logger.info("TXT extracted: %d characters.", len(text))
    return text


def extract_text(filename: str, file_bytes: bytes) -> str:
    """
    Public dispatcher: extract text based on file extension.

    Args:
        filename: Original filename (extension determines the parser).
        file_bytes: Raw file content as bytes.

    Returns:
        Extracted plain text.

    Raises:
        UnsupportedFileTypeError: Extension is not .pdf or .txt.
        EmptyDocumentError: File is empty or yields no text.
        DocumentExtractionError: Extraction fails for any other reason.
    """
    if len(file_bytes) == 0:
        raise EmptyDocumentError("The uploaded file is empty (0 bytes).")

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise DocumentExtractionError(
            f"File exceeds the {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB size limit."
        )

    lower = filename.lower()

    if lower.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    elif lower.endswith(".txt"):
        return extract_text_from_txt(file_bytes)
    else:
        ext = f".{lower.rsplit('.', 1)[-1]}" if "." in lower else "(no extension)"
        raise UnsupportedFileTypeError(
            f"File type '{ext}' is not supported. Please upload a PDF (.pdf) or text (.txt) file."
        )
