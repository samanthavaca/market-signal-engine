"""Google Trends via pytrends — normalized payloads for the API."""

from __future__ import annotations

import math
import random
import time
from typing import Any

from pytrends.request import TrendReq


def _safe_float(x: Any) -> float:
    try:
        v = float(x)
        return v if math.isfinite(v) else 0.0
    except (TypeError, ValueError):
        return 0.0


def _safe_int(x: Any) -> int:
    try:
        return int(x)
    except (TypeError, ValueError):
        return 0


def _direction_from_series(values: list[float]) -> str:
    if len(values) < 4:
        return "flat"
    n = len(values)
    early = values[: max(1, n // 3)]
    late = values[-max(1, n // 3) :]
    a = sum(early) / len(early)
    b = sum(late) / len(late)
    if a <= 0:
        return "rising" if b > 5 else "flat"
    delta = (b - a) / max(a, 1e-6)
    if delta > 0.12:
        return "rising"
    if delta < -0.12:
        return "declining"
    return "flat"


def _is_rate_limited(msg: str) -> bool:
    m = (msg or "").lower()
    return "429" in m or "too many requests" in m or "rate limit" in m


def _backoff(attempt: int, err: str | None) -> None:
    """Wait before retry; longer waits for HTTP 429 from Google."""
    if err and _is_rate_limited(err):
        base = min(75.0, 12.0 * (2**attempt))
        time.sleep(base + random.uniform(0, 4))
    else:
        time.sleep(2.0 + attempt * 4 + random.uniform(0, 2))


def _gentle_pause() -> None:
    """Space out pytrends calls — burst requests often trigger 429."""
    time.sleep(2.8 + random.uniform(0, 1.2))


def fetch_trends(keyword: str, timeframe: str = "today 3-m") -> dict[str, Any]:
    """
    Returns normalized trends dict. On failure, fills error and empty structures.
    Uses pauses between Google sub-requests and partial results when IOT succeeds
    but related queries / regions are rate-limited.
    """
    out: dict[str, Any] = {
        "interestOverTime": [],
        "direction": "flat",
        "relatedQueries": {"top": [], "rising": []},
        "regions": [],
        "keyword": keyword,
        "timeframe": timeframe,
        "error": None,
        "partialNotes": [],
    }
    kw = (keyword or "").strip()
    if not kw:
        out["error"] = "empty_keyword"
        return out

    last_err: str | None = None
    partial_notes: list[str] = []

    for attempt in range(4):
        out["interestOverTime"] = []
        out["direction"] = "flat"
        out["relatedQueries"] = {"top": [], "rising": []}
        out["regions"] = []
        partial_notes = []

        try:
            pytrends = TrendReq(hl="en-US", tz=360, timeout=(15, 35))
            pytrends.build_payload([kw], timeframe=timeframe, geo="")
            _gentle_pause()

            iot = pytrends.interest_over_time()
            if iot is not None and not iot.empty and kw in iot.columns:
                series = [_safe_float(v) for v in iot[kw].tolist()]
                idx = [str(d.date()) for d in iot.index.to_pydatetime()]
                out["interestOverTime"] = [{"date": d, "value": v} for d, v in zip(idx, series)]
                out["direction"] = _direction_from_series(series)

            if not out["interestOverTime"]:
                out["error"] = "Google Trends returned no time series for this keyword (try a broader phrase)."
                return out

            _gentle_pause()
            try:
                rq = pytrends.related_queries()
                if rq and kw in rq and rq[kw]:
                    top_df = rq[kw].get("top")
                    rising_df = rq[kw].get("rising")
                    if top_df is not None and not top_df.empty:
                        rows = top_df.head(12)
                        out["relatedQueries"]["top"] = [
                            {"query": str(r["query"]), "value": _safe_int(r.get("value", 0))}
                            for _, r in rows.iterrows()
                        ]
                    if rising_df is not None and not rising_df.empty:
                        rows = rising_df.head(12)
                        out["relatedQueries"]["rising"] = [
                            {"query": str(r["query"]), "value": _safe_int(r.get("value", 0))}
                            for _, r in rows.iterrows()
                        ]
            except Exception as e:  # noqa: BLE001
                msg = str(e)[:400]
                partial_notes.append(
                    "Related queries were skipped (often Google rate limits). Wait a minute and re-run."
                    if _is_rate_limited(msg)
                    else f"Related queries unavailable: {msg[:180]}"
                )

            _gentle_pause()
            try:
                reg = pytrends.interest_by_region(
                    resolution="REGION", inc_low_vol=True, inc_geo_code=False
                )
                if reg is not None and not reg.empty and kw in reg.columns:
                    s = reg[kw].sort_values(ascending=False).head(15)
                    out["regions"] = [
                        {"region": str(idx), "value": int(_safe_float(v))}
                        for idx, v in s.items()
                    ]
            except Exception as e:  # noqa: BLE001
                msg = str(e)[:400]
                partial_notes.append(
                    "Regional breakdown was skipped (often Google rate limits). Wait a minute and re-run."
                    if _is_rate_limited(msg)
                    else f"Regions unavailable: {msg[:180]}"
                )

            out["partialNotes"] = partial_notes
            out["error"] = None
            return out

        except Exception as e:  # noqa: BLE001
            last_err = str(e)[:500]
            _backoff(attempt, last_err)

    out["error"] = last_err
    out["partialNotes"] = partial_notes
    return out


def trends_strength_score(trends: dict[str, Any]) -> float:
    """0–100 heuristic from recent interest level vs series max."""
    iot = trends.get("interestOverTime") or []
    if not iot:
        return 0.0
    vals = [_safe_float(p.get("value")) for p in iot]
    if not vals:
        return 0.0
    mx = max(vals) or 1.0
    recent = sum(vals[-4:]) / max(1, min(4, len(vals)))
    return float(max(0.0, min(100.0, 100.0 * (recent / mx))))
