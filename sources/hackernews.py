"""
sources/hackernews.py
Fetches top technology stories from the last N days via HN Algolia API.
No API key required.
"""

import requests
from datetime import datetime, timedelta, timezone


HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search"


def fetch(days: int = 10, max_results: int = 200) -> list[dict]:
    """
    Returns a list of story dicts: {title, url, score, num_comments, source, date}
    covering the last `days` days, sorted by popularity.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    timestamp = int(cutoff.timestamp())

    stories = []
    page = 0

    tech_tags = "(story,show_hn,ask_hn)"

    while len(stories) < max_results:
        params = {
            "tags": "story",
            "numericFilters": f"created_at_i>{timestamp},points>10",
            "hitsPerPage": 100,
            "page": page,
        }
        try:
            resp = requests.get(HN_SEARCH_URL, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            print(f"[HN] Error fetching page {page}: {e}")
            break

        hits = data.get("hits", [])
        if not hits:
            break

        for hit in hits:
            title = hit.get("title", "").strip()
            if not title:
                continue
            stories.append({
                "title": title,
                "url": hit.get("url", ""),
                "score": hit.get("points", 0),
                "num_comments": hit.get("num_comments", 0),
                "source": "Hacker News",
                "date": hit.get("created_at", ""),
            })

        if page >= data.get("nbPages", 1) - 1:
            break
        page += 1

    # Sort by a combined score: points + comments*2
    stories.sort(key=lambda x: x["score"] + x["num_comments"] * 2, reverse=True)
    return stories[:max_results]
