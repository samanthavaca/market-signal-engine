"""
Forum / Q&A style text — file-based scaffold for MVP.

Set ``MSE_FORUMS_JSON`` to a JSON array of objects with ``text`` or ``body``,
optional ``title``, ``url``, ``site``.

Rows are not pre-filtered by the search query (filtering is in ``analysis.py``).

TODO: plug in Stack Exchange API, Discourse export, or Quora-style sources with ToS-safe access.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from normalizer import normalize_record


def _default_sample_path() -> Path:
    return Path(__file__).resolve().parent / "data" / "sample_forums.json"


def load_forums_bundle(query: str) -> dict[str, Any]:
    _ = query
    path = os.getenv("MSE_FORUMS_JSON", "").strip() or str(_default_sample_path())
    normalized: list[dict[str, Any]] = []
    error: str | None = None

    if not Path(path).is_file():
        return {
            "normalized": [],
            "sourceId": "forums",
            "error": None,
            "path": path,
            "note": "optional_source_no_sample_file",
        }

    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return {"normalized": [], "sourceId": "forums", "error": str(e)[:300], "path": path}

    rows = data if isinstance(data, list) else data.get("threads") or data.get("items") or []
    if not isinstance(rows, list):
        return {"normalized": [], "sourceId": "forums", "error": "forums_json_invalid", "path": path}

    for row in rows:
        if not isinstance(row, dict):
            continue
        text = str(row.get("text") or row.get("body") or row.get("answer") or "").strip()
        title = str(row.get("title") or row.get("question") or "")
        blob = f"{title} {text}".strip()
        if len(blob) < 15:
            continue
        meta = {
            "title": title or "Forum thread",
            "url": str(row.get("url") or ""),
            "author": str(row.get("author") or ""),
            "site": str(row.get("site") or ""),
        }
        kind: str = "question" if title else "comment"
        normalized.append(normalize_record("forums", blob, kind, meta))

    if not normalized and rows:
        error = "no_valid_forum_rows_after_parse"

    return {"normalized": normalized, "sourceId": "forums", "error": error, "path": path, "rawCount": len(rows)}
