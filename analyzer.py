"""
analyzer.py
Uses local Ollama or LM Studio (OpenAI-compatible /v1/chat/completions endpoint)
to analyze collected headlines and return Top N blog article titles.
"""

import json
import logging
import re
import config
from http_client import get_http_client, HttpClientError, HttpTimeouts

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert technology journalist and editor.
Your task is to analyze a list of recent technology news headlines and identify the most important,
widely-discussed topics that interest ordinary people (not just developers or experts).

Focus on topics about: AI, smartphones, privacy, social media, electric vehicles, gaming, cybersecurity,
big tech companies, space tech, health tech, and internet culture.

Avoid overly niche developer topics (e.g. specific programming language releases, obscure open-source tools).
"""


def _build_prompt(headlines: list[str], top_n: int, max_chars: int = 6000) -> str:
    # Trim headlines to fit within context window.
    # Each headline ~60 chars avg → 100 headlines ≈ 6000 chars ≈ 1500 tokens.
    lines = []
    total = 0
    for h in headlines:
        line = f"- {h}"
        total += len(line) + 1
        if total > max_chars:
            break
        lines.append(line)
    joined = "\n".join(lines)

    return f"""Below are recent technology news headlines from the last 10 days,
collected from Hacker News, TechCrunch, The Verge, Ars Technica, Wired, and MIT Technology Review.

HEADLINES:
{joined}

YOUR TASK:
1. Identify the TOP {top_n} most broadly popular technology topics that the average person would care about.
2. For each topic, write ONE compelling blog article title (not just a copy of the headline).
   - Make it informative, engaging, and SEO-friendly.
   - Avoid clickbait, but make it interesting.
3. Write all {top_n} titles in ENGLISH. The titles should sound engaging and click-worthy for an English-language blog.
4. Return ONLY a valid JSON array of exactly {top_n} strings (the titles). No explanation, no markdown fences.

Example format:
["Title one here", "Title two here", ..., "Title {top_n} here"]
"""


def _sanitize_titles(candidates: list[str], top_n: int) -> list[str]:
    """Normalize and deduplicate title candidates while preserving order."""
    out: list[str] = []
    seen: set[str] = set()
    for raw in candidates:
        title = str(raw).strip().strip('"').strip("'")
        if len(title) < 10:
            continue
        key = re.sub(r"\s+", " ", title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append(title)
        if len(out) >= top_n:
            break
    return out


def _extract_titles_from_raw(raw: str, top_n: int) -> list[str]:
    """Extract titles from model text output using JSON-first, line-fallback parsing."""
    if not raw or not raw.strip():
        return []

    # Preferred path: a valid JSON list in the output.
    match = re.search(r"\[.*?\]", raw, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group())
            if isinstance(parsed, list):
                cleaned = _sanitize_titles([str(t) for t in parsed], top_n)
                if cleaned:
                    return cleaned
        except json.JSONDecodeError:
            pass

    # Fallback path: bullet/numbered lines.
    lines = [l.strip().lstrip("0123456789.-) ") for l in raw.splitlines() if l.strip()]
    return _sanitize_titles(lines, top_n)


def analyze(items: list[dict], top_n: int = 20, progress_callback=None) -> list[str]:
    """
    Takes a list of story dicts (each with a 'title' key),
    sends them to Ollama or LM Studio via the OpenAI-compatible
    /v1/chat/completions endpoint, returns Top N blog article titles.

    Raises RuntimeError on failure so the caller can route to error_callback.
    """
    if progress_callback:
        progress_callback("Analyzing with AI…", 0, 1)

    headlines = [item["title"] for item in items if item.get("title")]

    if not headlines:
        raise RuntimeError("No headlines collected — check your internet connection.")

    prompt = _build_prompt(headlines, top_n)
    http = get_http_client()

    # Load configuration
    ai_endpoint = config.get_ai_endpoint().rstrip("/")
    model = config.get_model()

    url = f"{ai_endpoint}/v1/chat/completions"

    # Auto-detect the loaded model from LM Studio (it may differ from config)
    try:
        models_data = http.get_json(
            f"{ai_endpoint}/v1/models",
            timeouts=HttpTimeouts(connect=5, read=10),
            error_prefix="AI models check failed",
        )
        model_list = models_data.get("data", [])
        if model_list:
            available_ids = [m.get("id") for m in model_list if m.get("id")]
            if model not in available_ids and available_ids:
                model = available_ids[0]
    except HttpClientError as exc:
        logger.info("Skipping model auto-detection: %s", exc)

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "stream": False,
    }

    try:
        data = http.post_json(
            url,
            payload=payload,
            timeouts=HttpTimeouts(connect=10, read=300),
            error_prefix=f"AI request failed using model '{model}'",
        )
    except HttpClientError as exc:
        raise RuntimeError(
            f"Cannot complete AI analysis at {ai_endpoint}.\n"
            f"Reason: {exc}\n\n"
            "Tip: Verify endpoint/model settings and ensure Ollama or LM Studio is running."
        ) from exc

    try:
        raw = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(f"Unexpected response format from AI: {data}")

    extracted = _extract_titles_from_raw(raw, top_n)
    if extracted:
        return extracted

    raise RuntimeError("AI returned an empty or unreadable response. Please try again.")
