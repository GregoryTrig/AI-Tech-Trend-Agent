"""
analyzer.py
Uses local Ollama or LM Studio (OpenAI-compatible /v1/chat/completions endpoint)
to analyze collected headlines and return Top N blog article titles.
"""

import json
import re
import requests
import config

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

    # Load configuration
    ai_endpoint = config.get_ai_endpoint().rstrip("/")
    model = config.get_model()

    url = f"{ai_endpoint}/v1/chat/completions"

    # Auto-detect the loaded model from LM Studio (it may differ from config)
    try:
        models_resp = requests.get(f"{ai_endpoint}/v1/models", timeout=10)
        if models_resp.ok:
            model_list = models_resp.json().get("data", [])
            if model_list:
                # Use the first loaded model if the configured one isn't found
                available_ids = [m["id"] for m in model_list]
                if model not in available_ids:
                    model = available_ids[0]
    except Exception:
        pass  # keep configured model name as-is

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
        resp = requests.post(url, json=payload, timeout=300)
        if resp.status_code == 400:
            # Include response body for better diagnostics
            try:
                detail = resp.json()
            except Exception:
                detail = resp.text
            raise RuntimeError(
                f"HTTP 400 from AI server.\n"
                f"Model used: '{model}'\n"
                f"Server response: {detail}\n\n"
                "Tip: In LM Studio, check the exact model identifier shown in the loaded model."
            )
        resp.raise_for_status()
        data = resp.json()
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            f"Cannot connect to AI at {ai_endpoint}.\n"
            "Make sure Ollama or LM Studio is running."
        )
    except requests.exceptions.Timeout:
        raise RuntimeError("AI request timed out (300s). Try a smaller model or fewer topics.")
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"AI server returned HTTP error: {e}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error calling AI: {e}")

    try:
        raw = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(f"Unexpected response format from AI: {data}")

    # Try to extract a JSON array from the response
    match = re.search(r"\[.*?\]", raw, re.DOTALL)
    if match:
        try:
            titles = json.loads(match.group())
            if isinstance(titles, list) and titles:
                return [str(t).strip() for t in titles[:top_n]]
        except json.JSONDecodeError:
            pass

    # Fallback: split by newlines if JSON failed
    lines = [l.strip().lstrip("0123456789.-) ") for l in raw.splitlines() if l.strip()]
    lines = [l for l in lines if len(l) > 10]
    if lines:
        return lines[:top_n]

    raise RuntimeError("AI returned an empty or unreadable response. Please try again.")
