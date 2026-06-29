"""
Reddit scraper — fetches hot/top posts from AI-related subreddits.
Uses Reddit's public JSON API (no authentication required for read-only access).
Optional: PRAW for authenticated access (higher rate limits).
"""

import requests
import os
from datetime import datetime
from typing import Optional


SUBREDDITS = [
    "MachineLearning",
    "artificial",
    "LocalLLaMA",
    "singularity",
]

HEADERS = {
    "User-Agent": os.getenv("REDDIT_USER_AGENT", "ai-watch-bot/1.0 (educational project)")
}


def fetch_reddit_posts(
    subreddits: list[str] = None,
    sort: str = "hot",
    limit: int = 5,
    min_score: int = 10,
) -> list[dict]:
    """
    Fetch posts from AI-related subreddits using the public JSON API.

    Args:
        subreddits: List of subreddit names (without r/).
        sort: 'hot', 'top', or 'new'.
        limit: Posts to fetch per subreddit.
        min_score: Minimum upvote score to include.

    Returns:
        List of post dicts with keys: title, authors, abstract, url, published, category.
    """
    if subreddits is None:
        subreddits = SUBREDDITS

    all_posts = []

    for sub in subreddits:
        url = f"https://www.reddit.com/r/{sub}/{sort}.json?limit={limit}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            print(f"[Reddit] Error fetching r/{sub}: {e}")
            continue

        posts = data.get("data", {}).get("children", [])

        for post_wrapper in posts:
            post = post_wrapper.get("data", {})
            score = post.get("score", 0)

            if score < min_score:
                continue

            # Skip pure image/video posts with no text
            selftext = post.get("selftext", "").strip()
            permalink = post.get("permalink", "")
            external_url = post.get("url", "")

            # Build description from selftext or link
            if selftext and len(selftext) > 50:
                description = selftext[:600] + ("..." if len(selftext) > 600 else "")
            elif external_url and not external_url.startswith("https://www.reddit.com"):
                description = f"Link post: {external_url}"
            else:
                description = "Discussion thread — click to read the comments."

            # Date
            created_utc = post.get("created_utc", 0)
            if created_utc:
                dt = datetime.utcfromtimestamp(created_utc)
                published_str = dt.strftime("%d %b %Y")
            else:
                published_str = "Recent"

            num_comments = post.get("num_comments", 0)
            flair = post.get("link_flair_text") or ""

            all_posts.append({
                "source": f"r/{sub}",
                "title": post.get("title", "No title"),
                "authors": f"u/{post.get('author', 'unknown')}",
                "abstract": description,
                "url": f"https://www.reddit.com{permalink}",
                "published": published_str,
                "category": flair if flair else sub,
                "raw_category": "reddit",
                "score": score,
                "num_comments": num_comments,
            })

    # Sort by score descending
    all_posts.sort(key=lambda x: x.get("score", 0), reverse=True)
    return all_posts
