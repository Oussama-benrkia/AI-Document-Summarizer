"""
summarize.py — FastAPI route definitions.

Routes:
  GET  /           → serve the single-page HTML interface via Jinja2
  POST /summarize  → accept file upload, extract text, generate summary, return JSON
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request, UploadFile, status
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates

from app.services.document_service import (
    DocumentExtractionError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
    extract_text,
)
from app.services.gemini_service import MissingAPIKeyError
from app.services.summary_service import summarize_text

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", include_in_schema=False)
async def index(request: Request) -> object:
    """Serve the single-page frontend."""
    templates: Jinja2Templates = request.app.state.templates
    return templates.TemplateResponse(
        request,
        "index.html",
        {"title": "AI Document Summarizer"},
    )


@router.post(
    "/summarize",
    summary="Summarize a PDF or TXT document",
    status_code=status.HTTP_200_OK,
)
async def summarize_document(file: UploadFile) -> JSONResponse:
    """
    Accept a multipart file upload (.pdf or .txt) and return an AI-generated summary.

    Returns JSON:
    ```json
    {"summary": "...", "filename": "doc.pdf", "char_count": 12543}
    ```
    """
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file was uploaded. Please attach a PDF or TXT file.",
        )

    filename = file.filename

    try:
        file_bytes: bytes = await file.read()
    except Exception as exc:
        logger.error("Failed to read uploaded file '%s': %s", filename, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not read the uploaded file. Please try again.",
        ) from exc
    finally:
        await file.close()

    # Extract text from the file
    try:
        text = extract_text(filename, file_bytes)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc
    except EmptyDocumentError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except DocumentExtractionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # Generate AI summary
    try:
        summary = summarize_text(text, filename=filename)
    except MissingAPIKeyError as exc:
        logger.error("Missing API key: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        logger.error("Summarization failed for '%s': %s", filename, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error summarizing '%s'", filename)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred: {exc}",
        ) from exc

    return JSONResponse(
        content={
            "summary": summary,
            "filename": filename,
            "char_count": len(text),
        }
    )
