"""Keep discussion text aligned with the user's search query (no LLM)."""

from __future__ import annotations

import re

# Words that match almost every thread if required alone (e.g. "hire a lawyer").
LOW_SIGNAL: frozenset[str] = frozenset(
    {
        "hire",
        "find",
        "get",
        "got",
        "need",
        "needs",
        "want",
        "wants",
        "buy",
        "sell",
        "help",
        "best",
        "good",
        "top",
        "new",
        "free",
        "cheap",
        "online",
        "looking",
        "list",
        "tool",
        "tools",
        "app",
        "apps",
        "site",
        "sites",
        "learn",
        "make",
        "start",
        "try",
        "question",
        "advice",
        "idea",
        "ideas",
        "who",
        "which",
        "way",
        "ways",
        "time",
        "work",
        "works",
        "use",
        "using",
        "used",
        "how",
        "what",
        "when",
        "why",
        "any",
        "some",
        "more",
        "just",
        "like",
        "really",
        "very",
    }
)

STOPWORDS: frozenset[str] = frozenset(
    {
        "the",
        "a",
        "an",
        "for",
        "to",
        "and",
        "or",
        "in",
        "of",
        "on",
        "at",
        "is",
        "it",
        "as",
        "be",
        "by",
        "we",
        "you",
        "are",
        "was",
        "were",
        "my",
        "me",
        "i",
        "with",
        "this",
        "that",
        "from",
        "can",
        "has",
        "had",
        "have",
        "all",
        "your",
        "about",
        "into",
        "out",
        "up",
        "no",
        "not",
        "so",
        "if",
        "do",
        "does",
        "did",
        "their",
        "there",
        "them",
        "will",
        "would",
        "could",
        "should",
        "his",
        "her",
        "our",
        "its",
        "than",
        "then",
        "also",
        "only",
        "over",
        "such",
        "being",
        "been",
        "most",
        "may",
        "might",
        "must",
        "shall",
    }
)


def _tokens(q: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", q.lower()) if len(w) > 2]


def discriminative_tokens(query: str) -> list[str]:
    """Topic anchors: not stopwords and not ultra-generic intent words."""
    return [w for w in _tokens(query) if w not in STOPWORDS and w not in LOW_SIGNAL]


def _token_in_haystack(token: str, hay: str) -> bool:
    h = hay.lower()
    if token in h:
        return True
    if len(token) >= 5 and token.endswith("s") and token[:-1] in h:
        return True
    if len(token) >= 6 and token.endswith("ers") and token[:-3] + "er" in h:
        return True
    if len(token) >= 5 and token.endswith("ing") and token[:-3] in h:
        return True
    if "photograph" in token and "photograph" in h:
        return True
    return False


def relevance_gate(query: str, text: str) -> bool:
    """
    True if ``text`` is plausibly about the same topic as ``query``.
    Uses discriminative tokens + optional full-phrase match.
    """
    q = (query or "").strip()
    t = (text or "").strip()
    if not q or not t:
        return False

    qn = re.sub(r"\s+", " ", q.lower())
    tn = t.lower()
    if len(qn) >= 10 and qn in tn:
        return True

    disc = discriminative_tokens(q)
    if disc:
        if len(disc) >= 3:
            need = max(2, int(0.65 * len(disc) + 0.999))
            hits = sum(1 for w in disc if _token_in_haystack(w, tn))
            return hits >= need
        return all(_token_in_haystack(w, tn) for w in disc)

    # Query is only generic words (e.g. "hire help") — require all non-stop tokens.
    loose = [w for w in _tokens(q) if w not in STOPWORDS]
    if not loose:
        return True
    return all(_token_in_haystack(w, tn) for w in loose)


def _has_insight_language(sentence: str) -> bool:
    low = sentence.lower()
    if any(low.startswith(p) or p in low for p in DESIRE_HINTS):
        return True
    if any(k in low for k in PAIN_HINTS):
        return True
    if any(low.startswith(p) for p in JTBD_HINTS):
        return True
    return False


DESIRE_HINTS = ("i wish ", "i want ", "i need ", "would love ", "looking for ")
JTBD_HINTS = ("i want to ", "i need to ", "trying to ", "i'm trying to ", "im trying to ")
PAIN_HINTS = (
    "struggle",
    "difficult",
    "frustrat",
    "annoying",
    "problem",
    "issue",
    "hate ",
    "can't",
    "cannot",
)


def sentence_kept(query: str, sentence: str, block: str) -> bool:
    """
    Keep a sentence if it clearly matches the query, OR it carries insight language
    inside a block that already matched the query.
    """
    if relevance_gate(query, sentence):
        return True
    if relevance_gate(query, block) and _has_insight_language(sentence):
        return True
    return False


def relevance_quote_gate(query: str, sentence: str) -> bool:
    """
    Stricter than ``relevance_gate`` for **verbatim quotes** only.
    When the query hinges on one main anchor (e.g. "photographers"), require that anchor
    to show up in the first ~55% of the sentence so we do not surface trailing asides.
    """
    if not relevance_gate(query, sentence):
        return False
    disc = discriminative_tokens(query)
    if len(disc) != 1:
        return True
    t = disc[0]
    n = len(sentence)
    # Long rambles (e.g. conference checklists) can mention the topic once near the end — quotes should lead with it.
    if n > 420:
        head = sentence[:240].lower()
    else:
        span = min(n, max(int(n * 0.55), 120))
        head = sentence[:span].lower()
    return _token_in_haystack(t, head)


def quote_bonus_for_query(query: str, sentence: str) -> float:
    """Boost quote ranking when the sentence clearly matches the query (same bar as quotes)."""
    return 0.35 if relevance_quote_gate(query, sentence) else 0.0
