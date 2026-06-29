"""
ArXiv scraper — fetches latest papers from cs.AI, cs.LG, cs.CL categories.
Uses the ArXiv Atom feed (no API key required).
"""

import feedparser
import re
import urllib.parse
from datetime import datetime, timezone
from typing import Optional


CATEGORIES = {
    "cs.AI": "Artificial Intelligence",
    "cs.LG": "Machine Learning",
    "cs.CL": "Computation & Language (NLP)",
}

BASE_URL = "https://export.arxiv.org/api/query"


def _clean_text(text: str) -> str:
    """Strip newlines and extra spaces from abstract text."""
    return re.sub(r"\s+", " ", text.strip())


def fetch_arxiv_papers(
    categories: list[str] = None,
    max_results: int = 10,
    sort_by: str = "submittedDate",
) -> list[dict]:
    """
    Fetch recent ArXiv papers.

    Args:
        categories: List of ArXiv category codes. Defaults to cs.AI + cs.LG + cs.CL.
        max_results: Number of papers to retrieve.
        sort_by: 'submittedDate' or 'lastUpdatedDate'.

    Returns:
        List of paper dicts with keys: title, authors, abstract, url, published, category.
    """
    if categories is None:
        categories = list(CATEGORIES.keys())

    query = " OR ".join(f"cat:{c}" for c in categories)
    params = urllib.parse.urlencode({
        "search_query": query,
        "start": 0,
        "max_results": max_results,
        "sortBy": sort_by,
        "sortOrder": "descending",
    })
    url = f"{BASE_URL}?{params}"

    feed = feedparser.parse(url)
    papers = []

    for entry in feed.entries:
        # Extract primary category
        tags = [t.get("term", "") for t in entry.get("tags", [])]
        primary_cat = tags[0] if tags else "Unknown"

        # Parse authors
        authors = [a.get("name", "") for a in entry.get("authors", [])]
        author_str = ", ".join(authors[:3])
        if len(authors) > 3:
            author_str += f" +{len(authors) - 3} more"

        # Parse date
        published_raw = entry.get("published", "")
        try:
            published_dt = datetime.strptime(published_raw, "%Y-%m-%dT%H:%M:%SZ")
            published_str = published_dt.strftime("%d %b %Y")
        except Exception:
            published_str = published_raw[:10]

        papers.append({
            "source": "ArXiv",
            "title": _clean_text(entry.get("title", "No title")),
            "authors": author_str,
            "abstract": _clean_text(entry.get("summary", "")),
            "url": entry.get("link", ""),
            "published": published_str,
            "category": CATEGORIES.get(primary_cat, primary_cat),
            "raw_category": primary_cat,
        })

    return papers
