"""
YouTube-style comments — file-based for MVP.

Set ``MSE_YOUTUBE_JSON`` to a JSON array of objects with ``text`` or ``comment``,
plus optional ``video_title``, ``url``.

File rows are not pre-filtered by the search query (filtering is in ``analysis.py``).

TODO: YouTube Data API v3 (comments.list) with API key + quota when ready.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from normalizer import normalize_record


def _default_sample_path() -> Path:
    return Path(__file__).resolve().parent / "data" / "sample_youtube_comments.json"


def load_youtube_bundle(query: str) -> dict[str, Any]:
    _ = query
    path = os.getenv("MSE_YOUTUBE_JSON", "").strip() or str(_default_sample_path())
    normalized: list[dict[str, Any]] = []
    error: str | None = None

    if not Path(path).is_file():
        return {"normalized": [], "sourceId": "youtube", "error": f"youtube_file_missing:{path}", "path": path}

    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return {"normalized": [], "sourceId": "youtube", "error": str(e)[:300], "path": path}

    rows = data if isinstance(data, list) else data.get("comments") or []
    if not isinstance(rows, list):
        return {
            "normalized": [],
            "sourceId": "youtube",
            "error": "youtube_json_must_be_array_or_object_with_comments_key",
            "path": path,
        }

    for row in rows:
        if not isinstance(row, dict):
            continue
        text = str(row.get("text") or row.get("comment") or row.get("body") or "").strip()
        if len(text) < 12:
            continue
        vtitle = str(row.get("video_title") or row.get("title") or "")
        meta = {
            "title": vtitle or "YouTube comment",
            "url": str(row.get("url") or row.get("video_url") or ""),
            "author": str(row.get("author") or ""),
        }
        normalized.append(normalize_record("youtube", text, "comment", meta))

    if not normalized and rows:
        error = "no_valid_comment_rows_after_parse"

    return {"normalized": normalized, "sourceId": "youtube", "error": error, "path": path, "rawCount": len(rows)}
