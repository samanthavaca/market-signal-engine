# Market Signal Engine

Personal MVP for **idea validation**: combines **Google Trends** (demand over time, related queries, regions) with **discussion text** mined via Reddit’s **official Data API** (PRAW) to surface pain points, desires, jobs-to-be-done style phrases, willingness-to-pay language, workarounds, emotions, and quotes. Includes a simple **opportunity score** heuristic.

- **Frontend:** Next.js (App Router), TypeScript, Tailwind, Recharts — `app/`, `components/`, `lib/types.ts`
- **Backend:** FastAPI in `services/market_api/` — `main.py`, `trends.py` (pytrends), `reddit_client.py` (PRAW), `analysis.py` (rule-based NLP)

Reddit access is **read-only search** over public posts/comments; credentials live in `services/market_api/.env` (not committed). Copy from `services/market_api/.env.example` and root `.env.example`.

## Run locally

**API** (from `services/market_api/`):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

**Web** (from repo root):

```bash
npm install
npm run dev
```

Optional: set `MARKET_API_URL` in `.env` if the API is not at `http://127.0.0.1:8000`.

## Reddit API usage (transparency)

The code that calls Reddit is in [`services/market_api/reddit_client.py`](services/market_api/reddit_client.py) (fetch) and [`services/market_api/main.py`](services/market_api/main.py) (HTTP entrypoint). The Next.js app proxies to this API via [`app/api/analyze/route.ts`](app/api/analyze/route.ts).
