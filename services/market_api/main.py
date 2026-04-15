"""Market Signal Engine — FastAPI entrypoint."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from analysis import analyze_bundle
from reddit_client import fetch_reddit_discussion
from trends import fetch_trends

load_dotenv()

app = FastAPI(title="Market Signal Engine", version="0.1.0")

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


@app.post("/analyze")
def analyze(body: AnalyzeBody) -> dict[str, Any]:
    q = (body.query or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="query_required")

    trends = fetch_trends(q)
    bundle = fetch_reddit_discussion(q)
    insights = analyze_bundle(q, bundle, trends)

    warnings: list[str] = []
    if trends.get("error"):
        warnings.append(f"trends:{trends['error']}")
    if bundle.error == "reddit_credentials_missing":
        warnings.append("reddit_credentials_missing")
    elif bundle.error:
        warnings.append(f"reddit:{bundle.error}")
    if not bundle.posts and not bundle.error:
        warnings.append("no_reddit_results")

    return {
        "query": q,
        "trends": trends,
        "reddit": insights["reddit"],
        "opportunityScore": insights["opportunityScore"],
        "scoreComponents": insights["components"],
        "warnings": warnings,
    }
