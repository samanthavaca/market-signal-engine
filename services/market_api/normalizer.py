"""Shared normalized record schema for all customer-intent sources."""

from __future__ import annotations

from typing import Any, Literal

SourceId = Literal["google", "reviews", "youtube", "forums"]


def normalize_record(
    source: SourceId,
    text: str,
    item_type: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one unified record for the analysis pipeline."""
    return {
        "source": source,
        "text": (text or "").strip(),
        "type": item_type,
        "metadata": metadata or {},
    }
