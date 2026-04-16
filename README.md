# Market Signal Engine

Personal MVP for **customer discovery**: modular sources normalize into one schema, then a **rule-based** engine extracts pains, desires, JTBD-style outcomes, solution complaints, workarounds, emotions, and quotes — plus **Google Trends** demand and **search intent** (autocomplete + related queries). **No Reddit, no LLM.**

## Backend layout (`services/market_api/`)

| Module | Role |
|--------|------|
| [`main.py`](services/market_api/main.py) | Orchestrates sources → `analyze_customer_intelligence` → JSON report |
| [`normalizer.py`](services/market_api/normalizer.py) | `normalize_record(source, text, type, metadata)` |
| [`source_google.py`](services/market_api/source_google.py) | Trends (`trends.py`) + Google Suggest autocomplete (best-effort) |
| [`source_reviews.py`](services/market_api/source_reviews.py) | JSON/CSV-style **file** ingest (`MSE_REVIEWS_JSON` or `data/sample_reviews.json`) |
| [`source_youtube.py`](services/market_api/source_youtube.py) | File-based **YouTube-style** comments (`MSE_YOUTUBE_JSON` or sample) |
| [`source_forums.py`](services/market_api/source_forums.py) | File-based Q&amp;A threads (`MSE_FORUMS_JSON` or sample) |
| [`analysis.py`](services/market_api/analysis.py) | Cross-source sentence analysis + opportunity score |
| [`query_relevance.py`](services/market_api/query_relevance.py) | Query–text alignment for customer-intent focus |
| [`trends.py`](services/market_api/trends.py) | pytrends with retries / pacing |
| [`http_utils.py`](services/market_api/http_utils.py) | HTTPS with `certifi` |

Copy [`services/market_api/.env.example`](services/market_api/.env.example) → `.env` and set optional paths. Never commit secrets.

## Run

**API:** `cd services/market_api && pip install -r requirements.txt && uvicorn main:app --reload`

**Web:** `npm install && npm run dev` (repo root). Optional `MARKET_API_URL` if API is not `http://127.0.0.1:8000`.

## Manual data for reviews / YouTube / forums

Drop JSON arrays under `services/market_api/data/` (samples included) or point env vars at your own files. See field expectations in each `source_*.py` module docstring.
