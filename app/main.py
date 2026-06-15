"""
main.py — FastAPI application entry point.

IMPORTANT: load_dotenv() is called first, before any app imports, so that
environment variables are available when service modules read os.getenv().
"""

from __future__ import annotations

# Load .env BEFORE importing any module that reads environment variables
from dotenv import load_dotenv
load_dotenv()

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.routes.summarize import router as summarize_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("AI Document Summarizer starting up...")
    app.state.templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
    logger.info("Ready. Visit http://localhost:8000")
    yield
    logger.info("AI Document Summarizer shutting down.")


app = FastAPI(
    title="AI Document Summarizer",
    description=(
        "Upload a PDF or TXT file and receive an AI-generated summary "
        "powered by Google Gemini via LangChain."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)

app.include_router(summarize_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception on %s %s", request.method, request.url)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )
