"""
Reusable LangChain PromptTemplates for the map-reduce summarization pipeline.

MAP_PROMPT     : applied to each individual document chunk (map step)
COMBINE_PROMPT : applied to all chunk summaries to produce the final summary (reduce step)
"""

from langchain_core.prompts import PromptTemplate

# ---------------------------------------------------------------------------
# Map step — condense a single chunk into focused key points
# ---------------------------------------------------------------------------
_MAP_TEMPLATE = """\
You are an expert document analyst specializing in concise, accurate summarization.

Your task is to summarize the following excerpt from a larger document.
- Identify the main ideas, key facts, and important details.
- Write in professional, neutral language.
- Be concise but complete — do not omit critical information.
- Do NOT add commentary, opinions, or information not present in the excerpt.
- Do NOT hallucinate or infer beyond what the text states.

DOCUMENT EXCERPT:
{text}

CONCISE EXCERPT SUMMARY:"""

MAP_PROMPT = PromptTemplate(
    template=_MAP_TEMPLATE,
    input_variables=["text"],
)

# ---------------------------------------------------------------------------
# Combine / reduce step — synthesise all chunk summaries into a final document
# ---------------------------------------------------------------------------
_COMBINE_TEMPLATE = """\
You are an expert document analyst tasked with producing a final, comprehensive summary.

Below are summaries of individual sections of a document.
Combine them into ONE cohesive, well-structured summary that:
- Opens with a single sentence describing the overall document topic and purpose.
- Organizes information logically into clear paragraphs.
- Preserves all key facts, figures, and conclusions from the section summaries.
- Uses professional, neutral, and precise language.
- Avoids repetition and redundancy.
- Does NOT introduce information not present in the section summaries.

SECTION SUMMARIES:
{text}

FINAL COMPREHENSIVE SUMMARY:"""

COMBINE_PROMPT = PromptTemplate(
    template=_COMBINE_TEMPLATE,
    input_variables=["text"],
)
