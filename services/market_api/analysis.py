"""
Cross-source customer language analysis (rule-based).

Consumes normalized records from ``normalizer`` + Google Trends payload for demand scoring.
"""

from __future__ import annotations

import html
import re
from collections import Counter, defaultdict
from typing import Any

from query_relevance import relevance_quote_gate, relevance_gate, sentence_kept
from trends import trends_strength_score


def _norm(s: str) -> str:
    s = html.unescape(s or "")
    s = s.lower().strip()
    return re.sub(r"\s+", " ", s)


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    out: list[str] = []
    for p in parts:
        p = _norm(p)
        if len(p) < 14:
            continue
        out.append(p)
    return out


def _record_blob(rec: dict[str, Any]) -> str:
    meta = rec.get("metadata") or {}
    title = str(meta.get("title") or "")
    body = str(rec.get("text") or "")
    return f"{title}. {body}".strip()


PAIN_CLUSTERS: list[tuple[str, tuple[str, ...]]] = [
    ("Too expensive / not worth it", ("too expensive", "overpriced", "not worth", "waste of money", "rip off", "ripoff", "costs too much", "subscription")),
    ("Doesn't work / unreliable", ("doesn't work", "does not work", "never works", "unreliable", "broken", "buggy", "crash", "freezes")),
    ("Hard to use / confusing", ("confusing", "complicated", "hard to use", "steep learning", "unclear", "poor ux", "cluttered", "overwhelming")),
    ("Doesn't help in real situations", ("doesn't help", "does not help", "in real life", "real situations", "actual use", "when i need")),
    ("Time & consistency", ("don't have time", "no time", "hard to stay consistent", "keep forgetting", "fall off")),
    ("Trust & support issues", ("no support", "ignored", "refund", "scam", "shady", "misleading", "cancelled")),
    ("Difficulty & effort", ("struggle", "so hard", "really hard", "difficult", "tough", "impossible")),
    ("Frustration", ("frustrat", "annoying", "annoyed", "fed up", "sick of")),
    ("Problems & blockers", ("problem", "issue", "blocked", "stuck")),
]

SOLUTION_COMPLAINTS: list[tuple[str, tuple[str, ...]]] = [
    ("Missing features / gaps", ("missing", "lacks", "no way to", "doesn't let", "does not let", "should add", "feature request", "wish it had")),
    ("Poor quality / shallow content", ("shallow", "generic", "low quality", "not detailed", "surface level")),
    ("Bad onboarding / setup", ("onboarding", "setup is", "confusing to set", "took forever to")),
    ("Performance & stability", ("slow", "laggy", "battery", "data loss", "sync issues")),
]

DESIRE_TRIGGERS = (
    "i wish ",
    "i want ",
    "i need ",
    "would love ",
    "looking for ",
    "i'd love ",
    "i would love ",
    "hoping for ",
)

JTBD_PREFIXES = (
    "i want to ",
    "i need to ",
    "trying to ",
    "i'm trying to ",
    "im trying to ",
    "we're trying to ",
    "we are trying to ",
)

WORKAROUND_TRIGGERS = (
    "i use ",
    "i currently ",
    "i have to ",
    "right now i ",
    "i've been using ",
    "ive been using ",
    "i end up using ",
    "i just use ",
    "we use ",
)

EMOTION_MAP: list[tuple[str, tuple[str, ...]]] = [
    ("frustration", ("frustrat", "annoyed", "fed up", "sick of", "ugh")),
    ("anxiety", ("anxious", "anxiety", "worried", "nervous", "panic")),
    ("overwhelm", ("overwhelmed", "too much", "drowning in", "burnout")),
    ("disappointment", ("disappointed", "let down", "expected more", "not what i")),
    ("excitement", ("excited", "can't wait", "love this", "game changer")),
]


def _label_pain(s: str) -> str | None:
    low = s
    for label, keys in PAIN_CLUSTERS:
        if any(k in low for k in keys):
            return label
    return None


def _label_solution_complaint(s: str) -> str | None:
    low = s
    for label, keys in SOLUTION_COMPLAINTS:
        if any(k in low for k in keys):
            return label
    if "doesn't" in low or "does not" in low:
        return "Product doesn't meet expectations"
    return None


def _desire_phrase(s: str) -> str | None:
    low = s
    for trig in DESIRE_TRIGGERS:
        if trig in low:
            rest = low.split(trig, 1)[1].strip()
            rest = re.split(r"[.!?;\n]", rest, maxsplit=1)[0].strip()
            if len(rest) > 100:
                rest = rest[:99].rsplit(" ", 1)[0] + "…"
            return f"{trig.strip().title()}: {rest}" if rest else trig.strip().title()
    return None


def _jtbd_statement(s: str) -> str | None:
    low = s
    for pref in JTBD_PREFIXES:
        if pref in low:
            tail = low.split(pref, 1)[1].strip()
            tail = re.split(r"[.!?;\n]", tail, maxsplit=1)[0].strip()
            if tail:
                return f"People are trying to {pref.strip()} {tail[:100]}".strip()
    return None


def _workaround_phrase(s: str) -> str | None:
    low = s
    for trig in WORKAROUND_TRIGGERS:
        if trig in low:
            tail = low.split(trig, 1)[1].strip()
            tail = re.split(r"[.!?;\n]", tail, maxsplit=1)[0].strip()
            if tail:
                return tail[:110]
    return None


def _emotion_hits(s: str) -> list[str]:
    low = s
    found: list[str] = []
    for label, keys in EMOTION_MAP:
        if any(k in low for k in keys):
            found.append(label)
    return list(dict.fromkeys(found))


def _quote_quality(s: str) -> float:
    if len(s) < 35 or len(s) > 400:
        return 0.0
    score = 1.0
    if "http" in s or "www." in s:
        score -= 0.4
    if s.count(" ") < 4:
        score -= 0.25
    return max(0.0, score)


def _add_example(store: dict[str, list[str]], label: str, sentence: str, cap: int = 3) -> None:
    if label not in store:
        store[label] = []
    if len(store[label]) >= cap:
        return
    if sentence in store[label]:
        return
    store[label].append(sentence)


def analyze_customer_intelligence(
    query: str,
    records: list[dict[str, Any]],
    trends: dict[str, Any],
) -> dict[str, Any]:
    q = (query or "").strip()
    tagged: list[tuple[str, str, str]] = []

    for rec in records:
        blob = _record_blob(rec)
        if q and not relevance_gate(q, blob):
            continue
        src = str(rec.get("source") or "unknown")
        for s in _sentences(blob):
            if not sentence_kept(q, s, blob):
                continue
            tagged.append((s, blob, src))

    total_s = max(len(tagged), 1)
    source_counts: Counter[str] = Counter()
    for _, _, src in tagged:
        source_counts[src] += 1

    pain_c: Counter[str] = Counter()
    pain_ex: dict[str, list[str]] = defaultdict(list)

    sol_c: Counter[str] = Counter()
    sol_ex: dict[str, list[str]] = defaultdict(list)

    desire_c: Counter[str] = Counter()
    desire_ex: dict[str, list[str]] = defaultdict(list)

    jtbd_c: Counter[str] = Counter()
    jtbd_ex: dict[str, list[str]] = defaultdict(list)

    alt_c: Counter[str] = Counter()
    alt_ex: dict[str, list[str]] = defaultdict(list)

    emo_c: Counter[str] = Counter()
    emo_ex: dict[str, list[str]] = defaultdict(list)

    quote_cands: list[tuple[float, str, str]] = []

    for s, blob, src in tagged:
        low = s.lower()
        boost = 0.35 if relevance_quote_gate(q, s) else 0.0

        pl = _label_pain(low)
        if pl:
            pain_c[pl] += 1
            _add_example(pain_ex, pl, s)
            if relevance_quote_gate(q, s):
                quote_cands.append((_quote_quality(s) + boost + 0.5, s, "pain"))

        sc = _label_solution_complaint(low)
        if sc:
            sol_c[sc] += 1
            _add_example(sol_ex, sc, s)
            if relevance_quote_gate(q, s):
                quote_cands.append((_quote_quality(s) + boost + 0.45, s, "complaint"))

        dp = _desire_phrase(low)
        if dp:
            desire_c[dp] += 1
            _add_example(desire_ex, dp, s)
            if relevance_quote_gate(q, s):
                quote_cands.append((_quote_quality(s) + boost + 0.55, s, "desire"))

        job = _jtbd_statement(low)
        if job:
            jtbd_c[job] += 1
            _add_example(jtbd_ex, job, s)

        wo = _workaround_phrase(low)
        if wo:
            alt_c[wo] += 1
            _add_example(alt_ex, wo, s)

        for em in _emotion_hits(low):
            emo_c[em] += 1
            _add_example(emo_ex, em, s)

    def pct(n: int) -> float:
        return round(100.0 * n / total_s, 1)

    def rows_with_examples(counter: Counter[str], examples: dict[str, list[str]], n: int = 8):
        rows = []
        for label, c in counter.most_common(n):
            rows.append(
                {
                    "label": label,
                    "count": int(c),
                    "percent": pct(int(c)),
                    "examples": examples.get(label, [])[:3],
                }
            )
        return rows

    desire_rows = []
    for text, c in desire_c.most_common(10):
        desire_rows.append(
            {
                "label": text,
                "count": int(c),
                "percent": pct(int(c)),
                "examples": desire_ex.get(text, [])[:3],
            }
        )

    jtbd_rows = []
    for stmt, c in jtbd_c.most_common(8):
        jtbd_rows.append(
            {
                "statement": stmt,
                "count": int(c),
                "percent": pct(int(c)),
                "examples": jtbd_ex.get(stmt, [])[:3],
            }
        )

    alt_rows = []
    for text, c in alt_c.most_common(10):
        alt_rows.append(
            {
                "workaround": text,
                "count": int(c),
                "percent": pct(int(c)),
                "examples": alt_ex.get(text, [])[:2],
            }
        )

    max_e = max(emo_c.values(), default=0)
    emotions_out = []
    for em, c in emo_c.most_common(6):
        strength = int(round(min(100.0, 30.0 + 70.0 * (c / max(max_e, 1)))))
        emotions_out.append(
            {
                "emotion": em,
                "count": int(c),
                "strength": strength,
                "examples": emo_ex.get(em, [])[:2],
            }
        )

    quote_cands.sort(key=lambda x: (-x[0], -len(x[1])))
    picked: list[dict[str, str]] = []
    seen = set()
    for score, sent, kind in quote_cands:
        key = sent[:100]
        if key in seen:
            continue
        seen.add(key)
        picked.append({"text": sent, "tag": kind})
        if len(picked) >= 12:
            break

    if len(picked) < 8:
        for s, blob, _src in tagged:
            if len(picked) >= 12:
                break
            if not relevance_quote_gate(q, s):
                continue
            low = s.lower()
            key = s[:100]
            if key in seen:
                continue
            if not (_label_pain(low) or _desire_phrase(low) or _label_solution_complaint(low)):
                continue
            qb = 0.35 if relevance_quote_gate(q, s) else 0.0
            if _quote_quality(s) + qb <= 0:
                continue
            if _desire_phrase(low) and not _label_pain(low) and not _label_solution_complaint(low):
                tag = "desire"
            elif _label_solution_complaint(low) and not _label_pain(low):
                tag = "complaint"
            else:
                tag = "pain"
            picked.append({"text": s, "tag": tag})
            seen.add(key)

    demand_score = trends_strength_score(trends)
    pain_hits = sum(pain_c.values())
    desire_hits = sum(desire_c.values())
    sol_hits = sum(sol_c.values())

    pain_component = min(100.0, 20.0 * pain_hits / max(total_s / 8.0, 1.0))
    desire_component = min(100.0, 22.0 * desire_hits / max(total_s / 8.0, 1.0))
    sol_component = min(100.0, 22.0 * sol_hits / max(total_s / 8.0, 1.0))

    opportunity = (
        0.30 * demand_score
        + 0.30 * pain_component
        + 0.20 * desire_component
        + 0.20 * sol_component
    )
    opportunity = float(max(0.0, min(100.0, round(opportunity, 1))))

    expl_parts = []
    if demand_score >= 35:
        expl_parts.append("search demand looks meaningful for this phrasing")
    elif demand_score > 0:
        expl_parts.append("demand signals are present but modest")
    else:
        expl_parts.append("limited demand signal from Trends for this query")

    if pain_hits:
        expl_parts.append("clear frustration language in customer text")
    if desire_hits:
        expl_parts.append("explicit wants show up across sources")
    if sol_hits:
        expl_parts.append("users criticize how existing solutions fall short")

    explanation = "; ".join(expl_parts) + "."

    return {
        "painPoints": rows_with_examples(pain_c, pain_ex),
        "desires": desire_rows,
        "jobsToBeDone": jtbd_rows,
        "solutionComplaints": rows_with_examples(sol_c, sol_ex),
        "alternatives": alt_rows,
        "emotions": emotions_out,
        "quotes": picked[:12],
        "opportunityScore": {"score": opportunity, "explanation": explanation},
        "scoreComponents": {
            "searchDemand": round(demand_score, 1),
            "painIntensity": round(pain_component, 1),
            "desireFrequency": round(desire_component, 1),
            "solutionDissatisfaction": round(sol_component, 1),
        },
        "meta": {
            "totalSentencesAnalyzed": len(tagged),
            "totalRecordsIn": len(records),
            "sourceMix": dict(source_counts),
        },
    }
