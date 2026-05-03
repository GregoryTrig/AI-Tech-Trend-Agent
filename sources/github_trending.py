"""
sources/github_trending.py
Fetches trending repositories from the GitHub Search API.
No API key required (60 unauthenticated requests/hour).
"""

import requests
from datetime import datetime, timedelta, timezone

GITHUB_SEARCH_URL = "https://api.github.com/search/repositories"

_HEADERS = {
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "TechTrendAgent/2.0",
}


def fetch(days: int = 7, max_results: int = 100) -> list[dict]:
    """
    Returns repos created in the last `days` days, sorted by stars descending.
    Each item uses the standard {title, url, score, num_comments, source, date} schema.
    The repo name + description form the "title" fed into the AI analysis pipeline.
    """
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")

    params = {
        "q": f"created:>{cutoff} stars:>5",
        "sort": "stars",
        "order": "desc",
        "per_page": 100,
    }

    try:
        resp = requests.get(
            GITHUB_SEARCH_URL, params=params, headers=_HEADERS, timeout=15
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[GitHub] Error fetching trending repos: {e}")
        return []

    items = []
    for repo in data.get("items", []):
        raw_name = repo.get("name", "")
        name = raw_name.replace("-", " ").replace("_", " ").title()
        desc = (repo.get("description") or "").strip()
        topics = repo.get("topics", [])

        if desc:
            title = f"{name}: {desc}"
        elif topics:
            title = f"{name} [{', '.join(topics[:4])}]"
        else:
            title = name

        items.append({
            "title": title,
            "url": repo.get("html_url", ""),
            "score": repo.get("stargazers_count", 0),
            "num_comments": repo.get("open_issues_count", 0),
            "source": "GitHub Trending",
            "date": repo.get("created_at", ""),
        })

    items.sort(key=lambda x: x["score"], reverse=True)
    return items[:max_results]
