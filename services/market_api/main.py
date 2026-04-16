"""Market Signal Engine — FastAPI orchestrator (modular customer-intent sources)."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from analysis import analyze_customer_intelligence
from source_forums import load_forums_bundle
from source_google import fetch_google_bundle
from source_reviews import load_reviews_bundle
from source_youtube import load_youtube_bundle

load_dotenv()

app = FastAPI(title="Market Signal Engine", version="0.2.0")

_origins = os.getenv("CORS_ORIGINS", "http://127.0.0.1:3000,http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeBody(BaseModel):
    query: str = Field(min_length=1, max_length=200)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _source_status(bundle: dict[str, Any], count: int) -> dict[str, Any]:
    return {
        "id": bundle.get("sourceId"),
        "recordsContributing": count,
        "error": bundle.get("error"),
        "path": bundle.get("path"),
        "note": bundle.get("note"),
    }


@app.post("/analyze")
def analyze(body: AnalyzeBody) -> dict[str, Any]:
    q = (body.query or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="query_required")

    google_b = fetch_google_bundle(q)
    reviews_b = load_reviews_bundle(q)
    youtube_b = load_youtube_bundle(q)
    forums_b = load_forums_bundle(q)

    records: list[dict[str, Any]] = []
    records.extend(google_b.get("normalized") or [])
    records.extend(reviews_b.get("normalized") or [])
    records.extend(youtube_b.get("normalized") or [])
    records.extend(forums_b.get("normalized") or [])

    trends = google_b.get("trends") or {}
    insights = analyze_customer_intelligence(q, records, trends)

    demand_signals: dict[str, Any] = {
        "trends": trends,
        "autocomplete": (google_b.get("searchIntent") or {}).get("autocomplete") or [],
        "relatedSearches": (google_b.get("searchIntent") or {}).get("relatedSearches") or [],
        "customerQuestions": (google_b.get("searchIntent") or {}).get("customerQuestions") or [],
    }
    if (google_b.get("searchIntent") or {}).get("autocompleteError"):
        demand_signals["autocompleteError"] = google_b["searchIntent"]["autocompleteError"]

    warnings: list[str] = []
    if trends.get("error"):
        warnings.append(f"trends:{trends['error']}")
    for part in trends.get("partialNotes") or []:
        warnings.append(f"trends_partial:{part}")
    if reviews_b.get("error"):
        warnings.append(f"reviews:{reviews_b['error']}")
    if youtube_b.get("error"):
        warnings.append(f"youtube:{youtube_b['error']}")
    if forums_b.get("error"):
        warnings.append(f"forums:{forums_b['error']}")

    if not records:
        warnings.append("no_normalized_text_check_sample_files_or_query_phrasing")

    sources_status = [
        _source_status(google_b, len(google_b.get("normalized") or [])),
        _source_status(reviews_b, len(reviews_b.get("normalized") or [])),
        _source_status(youtube_b, len(youtube_b.get("normalized") or [])),
        _source_status(forums_b, len(forums_b.get("normalized") or [])),
    ]

    return {
        "query": q,
        "demandSignals": demand_signals,
        "painPoints": insights["painPoints"],
        "desires": insights["desires"],
        "jobsToBeDone": insights["jobsToBeDone"],
        "solutionComplaints": insights["solutionComplaints"],
        "alternatives": insights["alternatives"],
        "emotions": insights["emotions"],
        "quotes": insights["quotes"],
        "opportunityScore": insights["opportunityScore"],
        "scoreComponents": insights["scoreComponents"],
        "meta": insights["meta"],
        "sourcesStatus": sources_status,
        "warnings": warnings,
    }
