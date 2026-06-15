"""
summary_service.py — LangChain map-reduce summarization pipeline.

Pipeline:
  1. Wrap extracted text in a LangChain Document object.
  2. Split into overlapping chunks via RecursiveCharacterTextSplitter.
  3. MAP  : format each chunk with MAP_PROMPT and invoke the Gemini LLM.
  4. REDUCE: combine all chunk summaries with COMBINE_PROMPT and invoke Gemini once more.
  5. Return the final consolidated summary string.

Note: The map-reduce logic is implemented directly using LangChain's core primitives
(ChatGoogleGenerativeAI, PromptTemplate, RecursiveCharacterTextSplitter) rather than
the chain-based API, which has known incompatibilities with Python 3.14's stricter
forward-reference evaluation in pydantic v2.
"""

from __future__ import annotations

import logging
import os

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.prompts.summary_prompt import COMBINE_PROMPT, MAP_PROMPT
from app.services.gemini_service import MissingAPIKeyError, get_llm

logger = logging.getLogger(__name__)

_DEFAULT_CHUNK_SIZE = 4000
_DEFAULT_CHUNK_OVERLAP = 400


def _chunk_config() -> tuple[int, int]:
    """Read CHUNK_SIZE and CHUNK_OVERLAP from env with validated defaults."""
    try:
        chunk_size = int(os.getenv("CHUNK_SIZE", str(_DEFAULT_CHUNK_SIZE)))
    except ValueError:
        chunk_size = _DEFAULT_CHUNK_SIZE

    try:
        chunk_overlap = int(os.getenv("CHUNK_OVERLAP", str(_DEFAULT_CHUNK_OVERLAP)))
    except ValueError:
        chunk_overlap = _DEFAULT_CHUNK_OVERLAP

    chunk_size = max(500, min(chunk_size, 15_000))
    chunk_overlap = max(0, min(chunk_overlap, chunk_size // 2))
    return chunk_size, chunk_overlap


def _call_llm(prompt_text: str) -> str:
    """Invoke the Gemini LLM with a plain string prompt and return its text response."""
    llm = get_llm()
    response = llm.invoke(prompt_text)
    # ChatGoogleGenerativeAI returns an AIMessage; extract content
    content = response.content if hasattr(response, "content") else str(response)
    return content.strip()


def summarize_text(text: str, filename: str = "") -> str:
    """
    Run the full map-reduce summarization pipeline on a plain-text string.

    Args:
        text: Extracted plain text from the uploaded document.
        filename: Original filename used only for log context.

    Returns:
        A coherent, comprehensive summary string.

    Raises:
        MissingAPIKeyError: Propagated from gemini_service if the API key is absent.
        RuntimeError: If the LLM call fails or returns an empty response.
    """
    # This call raises MissingAPIKeyError early if the key is missing
    get_llm()

    chunk_size, chunk_overlap = _chunk_config()
    logger.info(
        "Summarizing '%s': text_len=%d, chunk_size=%d, chunk_overlap=%d",
        filename or "document",
        len(text),
        chunk_size,
        chunk_overlap,
    )

    # Step 1 — Wrap in a LangChain Document
    source_doc = Document(
        page_content=text,
        metadata={"source": filename or "uploaded_document"},
    )

    # Step 2 — Split into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks: list[Document] = splitter.split_documents([source_doc])

    if not chunks:
        raise RuntimeError("Text splitter produced zero chunks — text may be too short.")

    logger.info("Document split into %d chunk(s).", len(chunks))

    # Step 3 — MAP: summarize each chunk individually
    chunk_summaries: list[str] = []
    for i, chunk in enumerate(chunks, start=1):
        map_prompt_text = MAP_PROMPT.format(text=chunk.page_content)
        try:
            summary = _call_llm(map_prompt_text)
        except Exception as exc:
            logger.error("LLM call failed on chunk %d/%d: %s", i, len(chunks), exc)
            raise RuntimeError(
                f"AI summarization failed on chunk {i}/{len(chunks)}. "
                f"This may be a temporary API issue. Details: {exc}"
            ) from exc

        if not summary:
            logger.warning("Chunk %d returned an empty summary — skipping.", i)
            continue

        chunk_summaries.append(summary)
        logger.info("Chunk %d/%d summarized (%d chars).", i, len(chunks), len(summary))

    if not chunk_summaries:
        raise RuntimeError("All chunk summaries were empty. Please try again.")

    # Step 4 — REDUCE: combine all chunk summaries into one final summary
    if len(chunk_summaries) == 1:
        # Single chunk — the map output IS the final summary
        final_summary = chunk_summaries[0]
        logger.info("Single chunk: using map output directly as final summary.")
    else:
        combined_text = "\n\n---\n\n".join(chunk_summaries)
        combine_prompt_text = COMBINE_PROMPT.format(text=combined_text)
        try:
            final_summary = _call_llm(combine_prompt_text)
        except Exception as exc:
            logger.error("LLM combine step failed: %s", exc)
            raise RuntimeError(
                f"AI failed to combine chunk summaries. Details: {exc}"
            ) from exc

    if not final_summary:
        raise RuntimeError("The AI returned an empty final summary. Please try again.")

    logger.info("Summarization complete: %d characters in final summary.", len(final_summary))
    return final_summary
