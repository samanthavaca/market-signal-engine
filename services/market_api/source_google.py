"""
Google-side demand + search intent (Trends, autocomplete, related queries).

Autocomplete uses Google's public suggest endpoint (unofficial, may rate-limit).
Isolated in ``fetch_autocomplete_suggestions`` with graceful failure.
"""

from __future__ import annotations

import urllib.parse
from typing import Any

from http_utils import urlopen_json_value
from normalizer import normalize_record
from trends import fetch_trends

UA = "market-signal-engine/0.2 (personal research)"


def fetch_autocomplete_suggestions(query: str, limit: int = 12) -> list[str]:
    """
    Unofficial Google suggest API. Returns [] on any failure — never raises.
    """
    q = (query or "").strip()
    if len(q) < 2:
        return []
    try:
        params = urllib.parse.urlencode({"client": "firefox", "hl": "en", "q": q})
        url = f"https://suggestqueries.google.com/complete/search?{params}"
        raw = urlopen_json_value(url, user_agent=UA, timeout=12)
        if isinstance(raw, list) and len(raw) > 1 and isinstance(raw[1], list):
            out = [str(s) for s in raw[1][:limit] if s]
            return out
    except (OSError, ValueError, TypeError):
        pass
    return []


def _question_like_phrases(suggestions: list[str]) -> list[str]:
    """Heuristic 'customer question' bucket from autocomplete-style strings."""
    keys = (
        "how ",
        "why ",
        "what ",
        "when ",
        "where ",
        "can ",
        "does ",
        "is ",
        "should ",
        "which ",
    )
    out: list[str] = []
    for s in suggestions:
        low = s.lower().strip()
        if len(low) < 10:
            continue
        if any(low.startswith(k) or f" {k}" in low for k in keys):
            out.append(s)
        if len(out) >= 10:
            break
    return out


def fetch_google_bundle(query: str) -> dict[str, Any]:
    """
    Returns:
      - ``normalized``: records for the shared analysis pipeline
      - ``trends``: Google Trends payload (interest, regions, relatedQueries)
      - ``searchIntent``: autocomplete, flattened related searches, heuristic questions
    """
    q = (query or "").strip()
    normalized: list[dict[str, Any]] = []
    ac_err: str | None = None
    suggestions: list[str] = []
    try:
        suggestions = fetch_autocomplete_suggestions(q)
    except Exception as e:  # noqa: BLE001
        ac_err = str(e)[:200]

    for phrase in suggestions:
        normalized.append(
            normalize_record(
                "google",
                phrase,
                "query",
                {"title": phrase, "url": "", "kind": "autocomplete"},
            )
        )

    trends = fetch_trends(q)
    related_flat: list[str] = []
    for bucket in (trends.get("relatedQueries") or {}).get("top") or []:
        qq = bucket.get("query")
        if qq:
            related_flat.append(str(qq))
            normalized.append(
                normalize_record(
                    "google",
                    str(qq),
                    "query",
                    {"title": str(qq), "url": "", "kind": "related_search", "value": bucket.get("value")},
                )
            )
    for bucket in (trends.get("relatedQueries") or {}).get("rising") or []:
        qq = bucket.get("query")
        if qq and str(qq) not in related_flat:
            related_flat.append(str(qq))
            normalized.append(
                normalize_record(
                    "google",
                    str(qq),
                    "query",
                    {"title": str(qq), "url": "", "kind": "rising_search", "value": bucket.get("value")},
                )
            )

    # Primary query as intent anchor
    normalized.insert(
        0,
        normalize_record(
            "google",
            q,
            "query",
            {"title": q, "url": "", "kind": "user_query"},
        ),
    )

    customer_questions = _question_like_phrases(suggestions + related_flat[:8])

    return {
        "normalized": normalized,
        "trends": trends,
        "searchIntent": {
            "autocomplete": [{"phrase": s} for s in suggestions],
            "relatedSearches": [{"phrase": s} for s in related_flat[:20]],
            "customerQuestions": [{"phrase": s} for s in customer_questions],
            "autocompleteError": ac_err,
        },
        "sourceId": "google",
        "path": None,
        "error": None,
    }
