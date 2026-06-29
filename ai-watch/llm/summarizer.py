"""
LLM Summarizer — generates concise AI-focused summaries using Groq API.
Falls back gracefully when no API key is set (returns truncated abstract).
"""

import os
import time
from typing import Optional

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False


SYSTEM_PROMPT = """You are an AI research analyst writing for a technical audience of data scientists and ML engineers. 
Your task: given a title and abstract/description, produce a concise summary in 2-3 sentences.
Focus on: what was built or discovered, why it matters, any key numbers or benchmarks.
Write in English. Be direct and precise. No filler phrases like "This paper presents..."."""

SUMMARY_PROMPT_TEMPLATE = """Title: {title}
Source: {source}
Category: {category}
Content: {abstract}

Provide a 2-3 sentence technical summary:"""


def _truncate_fallback(abstract: str, max_chars: int = 300) -> str:
    """Return a clean truncation when LLM is unavailable."""
    if len(abstract) <= max_chars:
        return abstract
    return abstract[:max_chars].rsplit(" ", 1)[0] + "..."


def summarize_item(
    item: dict,
    client=None,
    model: str = "llama-3.1-8b-instant",
) -> str:
    """
    Generate a summary for a single scraped item.

    Args:
        item: Dict with keys: title, abstract, source, category.
        client: Groq client instance (optional, created from env if None).
        model: Groq model to use.

    Returns:
        Summary string.
    """
    if not GROQ_AVAILABLE:
        return _truncate_fallback(item.get("abstract", ""))

    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        return _truncate_fallback(item.get("abstract", ""))

    if client is None:
        client = Groq(api_key=api_key)

    prompt = SUMMARY_PROMPT_TEMPLATE.format(
        title=item.get("title", ""),
        source=item.get("source", ""),
        category=item.get("category", ""),
        abstract=item.get("abstract", "")[:1500],  # Cap to avoid token overflow
    )

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            max_tokens=200,
            temperature=0.3,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"[LLM] Summarization error: {e}")
        return _truncate_fallback(item.get("abstract", ""))


def summarize_batch(
    items: list[dict],
    model: str = "llama-3.1-8b-instant",
    delay_between: float = 0.3,
) -> list[dict]:
    """
    Summarize a list of items, adding a 'summary' key to each.
    Respects Groq rate limits with a small delay between calls.

    Args:
        items: List of item dicts.
        model: Groq model.
        delay_between: Seconds to wait between API calls.

    Returns:
        Same list with 'summary' key added to each item.
    """
    api_key = os.getenv("GROQ_API_KEY", "")
    client = Groq(api_key=api_key) if (GROQ_AVAILABLE and api_key) else None

    enriched = []
    for item in items:
        summary = summarize_item(item, client=client, model=model)
        enriched.append({**item, "summary": summary})
        if client and delay_between > 0:
            time.sleep(delay_between)

    return enriched
