"""Reddit text collection via PRAW (r/all search) — bounded for MVP performance."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import praw
from dotenv import load_dotenv

load_dotenv()


@dataclass
class RedditBundle:
    posts: list[dict] = field(default_factory=list)
    comments: list[str] = field(default_factory=list)
    error: str | None = None


def _reddit_or_none() -> praw.Reddit | None:
    cid = os.getenv("REDDIT_CLIENT_ID", "").strip()
    secret = os.getenv("REDDIT_CLIENT_SECRET", "").strip()
    ua = os.getenv("REDDIT_USER_AGENT", "market-signal-engine/0.1").strip()
    if not cid or not secret:
        return None
    return praw.Reddit(client_id=cid, client_secret=secret, user_agent=ua)


def fetch_reddit_discussion(
    query: str,
    post_limit: int = 14,
    max_comments_total: int = 120,
    comments_per_post: int = 22,
) -> RedditBundle:
    bundle = RedditBundle()
    q = (query or "").strip()
    if not q:
        bundle.error = "empty_query"
        return bundle

    reddit = _reddit_or_none()
    if reddit is None:
        bundle.error = "reddit_credentials_missing"
        return bundle

    try:
        comments_collected = 0
        for submission in reddit.subreddit("all").search(q, sort="relevance", time_filter="year", limit=post_limit):
            bundle.posts.append(
                {
                    "title": submission.title or "",
                    "text": submission.selftext or "",
                    "subreddit": str(submission.subreddit),
                    "permalink": f"https://www.reddit.com{submission.permalink}",
                }
            )
            submission.comments.replace_more(limit=0)
            flat = submission.comments.list()[:comments_per_post]
            for c in flat:
                if comments_collected >= max_comments_total:
                    break
                body = getattr(c, "body", None)
                if not body or body in ("[deleted]", "[removed]"):
                    continue
                bundle.comments.append(body)
                comments_collected += 1
            if comments_collected >= max_comments_total:
                break
    except Exception as e:  # noqa: BLE001
        bundle.error = str(e)[:500]

    return bundle
