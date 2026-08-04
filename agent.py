"""
agent.py
Orchestrator: fetches data from all sources, deduplicates by topic, and runs analysis.
"""

import re
import threading
from sources import hackernews, rss_feeds, github_trending
from analyzer import analyze

# Common words ignored when comparing headline topics
_STOPWORDS = frozenset({
    'a', 'an', 'the', 'is', 'it', 'in', 'on', 'at', 'to', 'for',
    'of', 'and', 'or', 'but', 'how', 'why', 'what', 'when', 'who',
    'with', 'by', 'from', 'as', 'are', 'was', 'be', 'has', 'have',
    'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may',
    'can', 'its', 'this', 'that', 'their', 'they', 'we', 'you',
    'your', 'our', 'not', 'new', 'more', 'over', 'up', 'out',
    'about', 'after', 'just', 'also', 'now', 'here', 'says',
})


def _tokenize(title: str) -> frozenset:
    words = re.findall(r'[a-zA-Z]{3,}', title.lower())
    return frozenset(w for w in words if w not in _STOPWORDS)


def _deduplicate_by_topic(items: list[dict], threshold: float = 0.45) -> list[dict]:
    """
    Groups articles that cover the same topic (Jaccard similarity on title tokens).
    Returns one representative per cluster, with its score boosted by how many
    sources/articles covered that topic.
    """
    # Each cluster: (representative_item, merged_token_set, coverage_count)
    clusters: list[tuple[dict, frozenset, int]] = []

    for item in items:
        tokens = _tokenize(item["title"])
        if not tokens:
            continue

        best_idx = -1
        best_sim = threshold - 0.001  # must strictly exceed threshold

        for ci, (_, rep_tokens, _) in enumerate(clusters):
            union_size = len(rep_tokens | tokens)
            if union_size == 0:
                continue
            sim = len(rep_tokens & tokens) / union_size
            if sim > best_sim:
                best_sim = sim
                best_idx = ci

        if best_idx >= 0:
            rep, rep_tokens, count = clusters[best_idx]
            # Keep the higher-engagement article as cluster representative
            item_rank = item.get("score", 0) + item.get("num_comments", 0) * 2
            rep_rank  = rep.get("score", 0)  + rep.get("num_comments", 0) * 2
            chosen = item if item_rank > rep_rank else rep
            clusters[best_idx] = (chosen, rep_tokens | tokens, count + 1)
        else:
            clusters.append((item, tokens, 1))

    result = []
    for rep, _, count in clusters:
        merged = dict(rep)
        # Boost score by cross-site coverage so popular topics rank higher
        merged["score"] = merged.get("score", 0) + (count - 1) * 10
        merged["coverage"] = count
        result.append(merged)

    result.sort(
        key=lambda x: x.get("score", 0) + x.get("num_comments", 0) * 2,
        reverse=True,
    )
    return result


def run(
    days: int = 10,
    top_n: int = 20,
    progress_callback=None,
    result_callback=None,
    error_callback=None,
):
    """
    Runs the full pipeline in a background thread.
    Calls result_callback(titles: list[str], raw_count: int, warnings: list[str], source_metrics: dict[str, int]) on success.
    """
    def _pipeline():
        try:
            all_items = []
            warnings: list[str] = []
            source_metrics = {"hacker_news": 0, "github_trending": 0, "rss": 0}

            # 1. Hacker News
            if progress_callback:
                progress_callback("Fetching from Hacker News…", 3, 100)
            hn_items = hackernews.fetch(days=days, diagnostics=warnings)
            source_metrics["hacker_news"] = len(hn_items)
            if not hn_items:
                warnings.append("Hacker News returned no items.")
            all_items.extend(hn_items)

            # 2. GitHub Trending
            if progress_callback:
                progress_callback("Fetching GitHub Trending repos…", 8, 100)
            gh_items = github_trending.fetch(days=min(days, 7), diagnostics=warnings)
            source_metrics["github_trending"] = len(gh_items)
            if not gh_items:
                warnings.append("GitHub Trending returned no items.")
            all_items.extend(gh_items)

            # 3. RSS Feeds (36 sources, fetched concurrently)
            def rss_prog(msg, i, total):
                if progress_callback:
                    pct = 12 + int((i / max(total, 1)) * 50)
                    progress_callback(msg, pct, 100)

            rss_items = rss_feeds.fetch(days=days, progress_callback=rss_prog, diagnostics=warnings)
            source_metrics["rss"] = len(rss_items)
            if not rss_items:
                warnings.append("RSS feeds returned no items.")
            all_items.extend(rss_items)

            raw_count = len(all_items)

            # 4. Cluster articles by topic (same story from multiple sites → one entry)
            if progress_callback:
                progress_callback("Grouping articles by topic…", 64, 100)
            deduped = _deduplicate_by_topic(all_items)

            if progress_callback:
                progress_callback(f"Analyzing {len(deduped)} unique topics with AI…", 67, 100)

            # 4. LLM Analysis
            titles = analyze(deduped, top_n=top_n)

            if progress_callback:
                progress_callback("Done!", 100, 100)

            if result_callback:
                result_callback(titles, raw_count, warnings, source_metrics)

        except Exception as e:
            if error_callback:
                error_callback(str(e))

    t = threading.Thread(target=_pipeline, daemon=True)
    t.start()
    return t
