"""
sources/rss_feeds.py
Fetches technology news from a large collection of free RSS/Atom feeds,
using concurrent workers so all sources are polled in parallel.
No API key required.
"""

import threading
import requests
import feedparser
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── Request headers ────────────────────────────────────────────────────────────
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; TechTrendAgent/2.0)",
    "Accept": "application/rss+xml,application/atom+xml,application/xml,text/xml,*/*",
}

# ── Source registry ────────────────────────────────────────────────────────────
RSS_SOURCES = [
    # ── Major Tech News ──────────────────────────────────────────────────────
    {"name": "TechCrunch",         "url": "https://techcrunch.com/feed/"},
    {"name": "The Verge",          "url": "https://www.theverge.com/rss/index.xml"},
    {"name": "Ars Technica",       "url": "https://feeds.arstechnica.com/arstechnica/index"},
    {"name": "Wired",              "url": "https://www.wired.com/feed/rss"},
    {"name": "MIT Tech Review",    "url": "https://www.technologyreview.com/feed/"},
    {"name": "Reuters Technology", "url": "https://feeds.reuters.com/reuters/technologyNews"},
    {"name": "TechRadar",          "url": "https://www.techradar.com/rss"},
    {"name": "PCMag",              "url": "https://www.pcmag.com/feeds/feed.rss"},
    {"name": "Digital Trends",     "url": "https://www.digitaltrends.com/feed/"},
    {"name": "CNET",               "url": "https://www.cnet.com/rss/news/"},
    {"name": "Engadget",           "url": "https://www.engadget.com/rss.xml"},
    {"name": "The Guardian Tech",  "url": "https://www.theguardian.com/technology/rss"},

    # ── How-To & Consumer ────────────────────────────────────────────────────
    {"name": "How-To Geek", "url": "https://www.howtogeek.com/feed/"},
    {"name": "MakeUseOf",   "url": "https://www.makeuseof.com/feed/"},

    # ── Investigative / Ethics / Privacy ─────────────────────────────────────
    {"name": "The Markup",         "url": "https://themarkup.org/feeds/rss.xml"},
    {"name": "Common Sense Media", "url": "https://www.commonsensemedia.org/rss.xml"},
    {"name": "Consumer Reports",   "url": "https://www.consumerreports.org/cro/feeds/rss/news.htm"},
    {"name": "Pew Research Tech",  "url": "https://www.pewresearch.org/internet/feed/"},

    # ── Global / Regional ────────────────────────────────────────────────────
    {"name": "Rest of World",    "url": "https://restofworld.org/feed/"},
    {"name": "Nikkei Asia",      "url": "https://asia.nikkei.com/rss/feed/nar"},
    {"name": "SCMP Technology",  "url": "https://www.scmp.com/rss/5/feed"},

    # ── Company Blogs / Newsrooms ─────────────────────────────────────────────
    {"name": "Google Blog",       "url": "https://blog.google/rss/"},
    {"name": "Microsoft News",    "url": "https://news.microsoft.com/feed/"},
    {"name": "Meta Engineering",  "url": "https://engineering.fb.com/feed/"},
    {"name": "NVIDIA Blog",       "url": "https://blogs.nvidia.com/feed/"},
    {"name": "Apple Newsroom",    "url": "https://www.apple.com/newsroom/rss-feed.rss"},
    {"name": "AWS Blog",          "url": "https://aws.amazon.com/blogs/aws/feed/"},
    {"name": "Intel Newsroom",    "url": "https://newsroom.intel.com/feed/"},
    {"name": "Samsung Newsroom",  "url": "https://news.samsung.com/global/feed"},
    {"name": "Qualcomm News",     "url": "https://www.qualcomm.com/news/rss.xml"},

    # ── Cybersecurity ────────────────────────────────────────────────────────
    {"name": "CISA Advisories", "url": "https://www.cisa.gov/cybersecurity-advisories/alerts.xml"},
    {"name": "ENISA News",      "url": "https://www.enisa.europa.eu/news/rss"},

    # ── Academic & Open Research ─────────────────────────────────────────────
    {"name": "arXiv CS-AI",        "url": "https://arxiv.org/rss/cs.AI"},
    {"name": "arXiv CS-Security",  "url": "https://arxiv.org/rss/cs.CR"},
    {"name": "arXiv CS-CV",        "url": "https://arxiv.org/rss/cs.CV"},
    {"name": "PLOS ONE",           "url": "https://journals.plos.org/plosone/feed/atom"},
]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _parse_date(entry) -> datetime | None:
    """Try to parse the published date from an RSS entry."""
    for field in ("published", "updated"):
        raw = getattr(entry, field, None)
        if not raw:
            continue
        try:
            return parsedate_to_datetime(raw).astimezone(timezone.utc)
        except Exception:
            pass
    ptime = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if ptime:
        try:
            return datetime(*ptime[:6], tzinfo=timezone.utc)
        except Exception:
            pass
    return None


def _fetch_one(src: dict, cutoff: datetime) -> list[dict]:
    """Fetch a single RSS/Atom source. Returns list of article dicts."""
    articles = []
    try:
        resp = requests.get(src["url"], timeout=12, headers=_HEADERS)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)

        for entry in feed.entries:
            title = (getattr(entry, "title", "") or "").strip()
            if not title:
                continue
            pub_date = _parse_date(entry)
            if pub_date and pub_date < cutoff:
                continue
            articles.append({
                "title": title,
                "url": getattr(entry, "link", ""),
                "source": src["name"],
                "date": pub_date.isoformat() if pub_date else "",
                "score": 0,
                "num_comments": 0,
            })
    except Exception as e:
        print(f"[RSS] Error fetching {src['name']}: {e}")
    return articles


# ── Public API ─────────────────────────────────────────────────────────────────

def fetch(days: int = 10, progress_callback=None) -> list[dict]:
    """
    Returns a list of article dicts filtered to the last `days` days.
    All sources are fetched concurrently for speed.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    all_articles: list[dict] = []
    total = len(RSS_SOURCES)
    counter = [0]
    lock = threading.Lock()

    with ThreadPoolExecutor(max_workers=14) as executor:
        future_to_src = {
            executor.submit(_fetch_one, src, cutoff): src
            for src in RSS_SOURCES
        }
        for future in as_completed(future_to_src):
            src = future_to_src[future]
            with lock:
                counter[0] += 1
                idx = counter[0]
            if progress_callback:
                progress_callback(f"Fetching {src['name']}…", idx, total)
            try:
                all_articles.extend(future.result())
            except Exception as e:
                print(f"[RSS] Unexpected error for {src['name']}: {e}")

    return all_articles
