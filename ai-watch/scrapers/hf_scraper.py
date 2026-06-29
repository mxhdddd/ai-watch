"""
HuggingFace scraper — fetches trending models and latest papers from HF Hub API.
No API key required for public endpoints.
"""

import requests
from datetime import datetime
from typing import Optional


HF_API = "https://huggingface.co/api"
HF_PAPERS_URL = "https://huggingface.co/api/daily_papers"


def fetch_hf_trending_models(limit: int = 10) -> list[dict]:
    """
    Fetch trending models from HuggingFace Hub.

    Returns:
        List of model dicts with keys: title, authors, abstract, url, published, category.
    """
    url = f"{HF_API}/models?sort=trending&direction=-1&limit={limit}"
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[HF] Model fetch error: {e}")
        return []

    results = []
    for model in data:
        model_id = model.get("modelId", model.get("id", "unknown"))
        author = model_id.split("/")[0] if "/" in model_id else "Unknown"
        task = model.get("pipeline_tag", "general")

        # Format likes/downloads
        likes = model.get("likes", 0)
        downloads = model.get("downloads", 0)

        results.append({
            "source": "HuggingFace",
            "title": model_id,
            "authors": author,
            "abstract": (
                f"Trending model on HuggingFace. "
                f"Task: {task}. "
                f"Likes: {likes:,} · Downloads last month: {downloads:,}."
            ),
            "url": f"https://huggingface.co/{model_id}",
            "published": "Trending now",
            "category": task.replace("-", " ").title() if task else "General",
            "raw_category": "hf_model",
        })

    return results


def fetch_hf_daily_papers(limit: int = 10) -> list[dict]:
    """
    Fetch HuggingFace daily papers (curated from ArXiv by the HF community).

    Returns:
        List of paper dicts.
    """
    try:
        resp = requests.get(HF_PAPERS_URL, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[HF] Daily papers fetch error: {e}")
        return []

    results = []
    for item in data[:limit]:
        paper = item.get("paper", {})
        title = paper.get("title", "Untitled")
        abstract = paper.get("summary", paper.get("abstract", "No abstract available."))

        # Authors
        authors_raw = paper.get("authors", [])
        if authors_raw and isinstance(authors_raw[0], dict):
            authors = [a.get("name", "") for a in authors_raw[:3]]
        else:
            authors = authors_raw[:3]
        author_str = ", ".join(authors)
        if len(authors_raw) > 3:
            author_str += f" +{len(authors_raw) - 3} more"

        # Date
        published_raw = item.get("publishedAt", paper.get("publishedAt", ""))
        try:
            dt = datetime.strptime(published_raw[:10], "%Y-%m-%d")
            published_str = dt.strftime("%d %b %Y")
        except Exception:
            published_str = published_raw[:10] if published_raw else "Recent"

        # Upvotes
        upvotes = item.get("totalUpvotes", 0)
        paper_id = paper.get("id", "")
        hf_url = f"https://huggingface.co/papers/{paper_id}" if paper_id else ""

        results.append({
            "source": "HuggingFace Papers",
            "title": title,
            "authors": author_str,
            "abstract": abstract[:800],
            "url": hf_url,
            "published": published_str,
            "category": "Research Paper",
            "raw_category": "hf_paper",
            "upvotes": upvotes,
        })

    return results
