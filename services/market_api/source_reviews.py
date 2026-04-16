"""
App / product reviews — file-based for MVP.

Set ``MSE_REVIEWS_JSON`` to a JSON file (array of objects). Each object should include
review text under one of: ``text``, ``body``, ``review_text``, ``content``.

Optional fields: ``title``, ``url``, ``rating`` / ``stars``, ``app_name`` / ``product``.

Ingestion does **not** pre-filter by search query so local/sample files always load; alignment to
the user's query happens in ``analysis.py`` (sentence-level).

TODO: plug in App Store / Play Store APIs or a commercial reviews provider when ready.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from normalizer import normalize_record


def _default_sample_path() -> Path:
    return Path(__file__).resolve().parent / "data" / "sample_reviews.json"


def load_reviews_bundle(query: str) -> dict[str, Any]:
    _ = query  # reserved for future live-API scoping; file ingest is unfiltered at load time
    path = os.getenv("MSE_REVIEWS_JSON", "").strip() or str(_default_sample_path())
    normalized: list[dict[str, Any]] = []
    error: str | None = None

    if not Path(path).is_file():
        return {
            "normalized": [],
            "sourceId": "reviews",
            "error": f"reviews_file_missing:{path}",
            "path": path,
        }

    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return {
            "normalized": [],
            "sourceId": "reviews",
            "error": str(e)[:300],
            "path": path,
        }

    rows = data if isinstance(data, list) else data.get("reviews") or data.get("items") or []
    if not isinstance(rows, list):
        error = "reviews_json_must_be_array_or_object_with_reviews_key"
        return {"normalized": [], "sourceId": "reviews", "error": error, "path": path}

    for row in rows:
        if not isinstance(row, dict):
            continue
        text = (
            row.get("text")
            or row.get("body")
            or row.get("review_text")
            or row.get("content")
            or ""
        )
        text = str(text).strip()
        if len(text) < 12:
            continue
        title = str(row.get("title") or row.get("summary") or "")
        meta: dict[str, Any] = {
            "title": title or (row.get("app_name") or "Review")[:120],
            "url": str(row.get("url") or ""),
            "author": str(row.get("author") or row.get("user") or ""),
            "rating": row.get("rating") if row.get("rating") is not None else row.get("stars"),
            "app_name": row.get("app_name") or row.get("product") or row.get("app"),
        }
        normalized.append(normalize_record("reviews", text, "review", meta))

    if not normalized and rows:
        error = "no_valid_review_rows_after_parse"

    return {"normalized": normalized, "sourceId": "reviews", "error": error, "path": path, "rawCount": len(rows)}
