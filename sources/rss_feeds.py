"""
sources/rss_feeds.py
Fetches technology news from a large collection of free RSS/Atom feeds,
using concurrent workers so all sources are polled in parallel.
No API key required.
"""

import threading
import logging
import feedparser
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from http_client import get_http_client, HttpClientError

# ── Request headers ────────────────────────────────────────────────────────────
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; TechTrendAgent/2.0)",
    "Accept": "application/rss+xml,application/atom+xml,application/xml,text/xml,*/*",
}
logger = logging.getLogger(__name__)

# ── Source registry ────────────────────────────────────────────────────────────
RSS_SOURCES = [
    # ── Major Tech News ──────────────────────────────────────────────────────
    {"name": "TechCrunch",        "url": "https://techcrunch.com/feed/"},
    {"name": "The Verge",         "url": "https://www.theverge.com/rss/index.xml"},
    {"name": "Ars Technica",      "url": "https://feeds.arstechnica.com/arstechnica/index"},
    {"name": "Wired",             "url": "https://www.wired.com/feed/rss"},
    {"name": "MIT Tech Review",   "url": "https://www.technologyreview.com/feed/"},
    {"name": "BBC Technology",    "url": "https://feeds.bbci.co.uk/news/technology/rss.xml"},
    {"name": "NPR Technology",    "url": "https://feeds.npr.org/1019/rss.xml"},
    {"name": "TechRadar",         "url": "https://www.techradar.com/rss"},
    {"name": "PCMag",             "url": "https://www.pcmag.com/feeds/feed.rss"},
    {"name": "Digital Trends",    "url": "https://www.digitaltrends.com/feed/"},
    {"name": "CNET",              "url": "https://www.cnet.com/rss/news/"},
    {"name": "Engadget",          "url": "https://www.engadget.com/rss.xml"},
    {"name": "The Guardian Tech", "url": "https://www.theguardian.com/technology/rss"},
    {"name": "ZDNet",             "url": "https://www.zdnet.com/news/rss.xml"},
    {"name": "Mashable Tech",     "url": "https://mashable.com/feeds/rss/all"},

    # ── How-To & Consumer ────────────────────────────────────────────────────
    {"name": "How-To Geek", "url": "https://www.howtogeek.com/feed/"},
    {"name": "MakeUseOf",   "url": "https://www.makeuseof.com/feed/"},

    # ── Investigative / Ethics / Privacy ─────────────────────────────────────
    {"name": "The Markup", "url": "https://themarkup.org/feeds/rss.xml"},

    # ── Global / Regional ────────────────────────────────────────────────────
    {"name": "Rest of World", "url": "https://restofworld.org/feed/latest/"},
    {"name": "Nikkei Asia",   "url": "https://asia.nikkei.com/rss/feed/nar"},
    {"name": "SCMP Technology","url": "https://www.scmp.com/rss/91/feed"},

    # ── Company Blogs / Newsrooms ─────────────────────────────────────────────
    {"name": "Google Blog",      "url": "https://blog.google/rss/"},
    {"name": "Microsoft News",   "url": "https://news.microsoft.com/feed/"},
    {"name": "Meta Engineering", "url": "https://engineering.fb.com/feed/"},
    {"name": "NVIDIA Blog",      "url": "https://blogs.nvidia.com/feed/"},
    {"name": "Apple Newsroom",   "url": "https://www.apple.com/newsroom/rss-feed.rss"},
    {"name": "AWS Blog",         "url": "https://aws.amazon.com/blogs/aws/feed/"},
    {"name": "Intel Newsroom",   "url": "https://newsroom.intel.com/feed/"},
    {"name": "Samsung Newsroom", "url": "https://news.samsung.com/global/feed"},
    {"name": "Qualcomm News",    "url": "https://www.qualcomm.com/news/rss.xml"},

    # ── Cybersecurity ────────────────────────────────────────────────────────
    {"name": "CISA Advisories", "url": "https://www.cisa.gov/cybersecurity-advisories/alerts.xml"},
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


def _fetch_one(src: dict, cutoff: datetime) -> tuple[list[dict], str | None]:
    """Fetch a single RSS/Atom source. Returns articles and optional failure name."""
    articles = []
    http = get_http_client()
    try:
        body = http.get_bytes(
            src["url"],
            headers=_HEADERS,
            error_prefix=f"RSS fetch failed for {src['name']}",
        )
        feed = feedparser.parse(body)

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
    except HttpClientError as e:
        logger.warning("RSS source error for %s: %s", src["name"], e)
        return articles, src["name"]
    return articles, None


# ── Public API ─────────────────────────────────────────────────────────────────

def fetch(days: int = 10, progress_callback=None, diagnostics: list[str] | None = None) -> list[dict]:
    """
    Returns a list of article dicts filtered to the last `days` days.
    All sources are fetched concurrently for speed.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    all_articles: list[dict] = []
    failed_sources: list[str] = []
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
                articles, failed_source = future.result()
                all_articles.extend(articles)
                if failed_source:
                    failed_sources.append(failed_source)
            except Exception as e:
                logger.exception("RSS unexpected error for %s: %s", src["name"], e)
                failed_sources.append(src["name"])

    if diagnostics is not None and failed_sources:
        sample = ", ".join(failed_sources[:4])
        diagnostics.append(
            f"RSS failures: {len(failed_sources)}/{total} sources (e.g. {sample})"
        )

    return all_articles
