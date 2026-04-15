"""Rule-based customer discovery from Reddit text + opportunity scoring."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any

from reddit_client import RedditBundle
from trends import trends_strength_score


def _norm(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"\s+", " ", s)
    return s


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    out: list[str] = []
    for p in parts:
        p = _norm(p)
        if len(p) < 12:
            continue
        out.append(p)
    return out


PAIN_CLUSTERS: list[tuple[str, tuple[str, ...]]] = [
    ("Difficulty & effort", ("struggle", "so hard", "really hard", "too hard", "difficult", "tough", "impossible")),
    ("Frustration & annoyance", ("frustrat", "annoying", "annoyed", "irritat", "infuriat", "ugh")),
    ("Problems & blockers", ("problem", "issue", "doesn't work", "does not work", "broken", "bug", "blocked")),
    ("Strong dislike", ("hate ", "hate.", "hate!", "can't stand", "cannot stand", "worst", "terrible", "awful")),
    ("Can't / inability", ("can't ", "cannot ", "unable to", "no way to", "won't let me")),
]

PAIN_EXTRA = ("struggle", "hard", "difficult", "frustrating", "annoying", "problem", "issue", "hate", "can't", "cannot")

DESIRE_TRIGGERS = (
    "i wish ",
    "i want ",
    "i need ",
    "would love ",
    "looking for ",
    "i'd love ",
    "i would love ",
)

JTBD_PREFIXES = (
    "i want to ",
    "i need to ",
    "trying to ",
    "i'm trying to ",
    "im trying to ",
)

WTP_PATTERNS: list[tuple[str, int]] = [
    (r"i['’]d pay", 4),
    (r"i would pay", 4),
    (r"i would buy", 3),
    (r"worth paying", 3),
    (r"take my money", 5),
    (r"shut up and take my money", 5),
    (r"would pay for", 3),
    (r"pay for this", 3),
    (r"pay good money", 3),
]

WORKAROUND_TRIGGERS = (
    "i use ",
    "i currently ",
    "i have to ",
    "right now i ",
    "i've been using ",
    "ive been using ",
    "i am using ",
    "i'm using ",
)

EMOTION_MAP: list[tuple[str, tuple[str, ...]]] = [
    ("frustration", ("frustrat", "annoyed", "sick of", "fed up")),
    ("anxiety", ("anxious", "anxiety", "panic", "worried sick")),
    ("stress", ("stressed", "stress", "overwhelmed", "burnout", "burned out")),
    ("excitement", ("excited", "can't wait", "cannot wait", "stoked", "pumped")),
]


def _snippet_after(s: str, prefix: str, max_len: int = 120) -> str:
    i = s.find(prefix)
    if i < 0:
        return ""
    rest = s[i + len(prefix) :].strip()
    rest = re.split(r"[.!?;\n]", rest, maxsplit=1)[0].strip()
    if len(rest) > max_len:
        rest = rest[: max_len - 1].rsplit(" ", 1)[0] + "…"
    return rest


def _label_for_pain(s: str) -> str | None:
    low = s
    for label, keys in PAIN_CLUSTERS:
        if any(k in low for k in keys):
            return label
    if any(k in low for k in PAIN_EXTRA):
        return "General pain & friction"
    return None


def _desire_phrase(s: str) -> str | None:
    low = s
    for trig in DESIRE_TRIGGERS:
        if trig in low:
            snip = _snippet_after(low, trig, 100)
            if snip:
                return f"{trig.strip().title()}: {snip}"
            return trig.strip().title()
    return None


def _jtbd_statement(s: str) -> str | None:
    low = s
    for pref in JTBD_PREFIXES:
        if pref in low:
            tail = _snippet_after(low, pref, 140)
            if tail:
                verb = pref.replace("i ", "").replace("i'm ", "").strip()
                return f"When discussing this topic, people say they are {verb} {tail}".strip()
    if "trying to " in low:
        tail = _snippet_after(low, "trying to ", 140)
        if tail:
            return f"Trying to {tail}"
    return None


def _wtp_hits(s: str) -> tuple[int, int]:
    intensity = 0
    count = 0
    for pat, w in WTP_PATTERNS:
        for m in re.finditer(pat, s, flags=re.IGNORECASE):
            count += 1
            intensity += w
    return count, intensity


def _workaround_phrase(s: str) -> str | None:
    low = s
    for trig in WORKAROUND_TRIGGERS:
        if trig in low:
            snip = _snippet_after(low, trig, 110)
            if snip:
                return snip
    return None


def _emotion_hits(s: str) -> list[str]:
    low = s
    found: list[str] = []
    for label, keys in EMOTION_MAP:
        if any(k in low for k in keys):
            found.append(label)
    if "love" in low and "hate" not in low and "frustrat" not in low:
        found.append("positive affinity")
    if "hate" in low and ("hate " in low or "hate." in low or low.startswith("hate")):
        if "frustration" not in found:
            found.append("strong aversion")
    return list(dict.fromkeys(found))


def _quote_quality(s: str) -> float:
    if len(s) < 40 or len(s) > 320:
        return 0.0
    score = 1.0
    if "http" in s or "www." in s:
        score -= 0.5
    if s.count(" ") < 5:
        score -= 0.3
    return max(0.0, score)


def analyze_bundle(query: str, bundle: RedditBundle, trends: dict[str, Any]) -> dict[str, Any]:
    blocks: list[str] = []
    for p in bundle.posts:
        blocks.append(f"{p.get('title', '')}. {p.get('text', '')}")
    blocks.extend(bundle.comments)
    raw = "\n".join(blocks)
    sentences = _sentences(raw)
    total_s = max(len(sentences), 1)

    pain_counter: Counter[str] = Counter()
    desire_counter: Counter[str] = Counter()
    jtbd_counter: Counter[str] = Counter()
    workaround_counter: Counter[str] = Counter()
    emotion_counter: Counter[str] = Counter()
    wtp_count = 0
    wtp_intensity = 0

    quote_candidates: list[tuple[float, str, str]] = []  # (score, sentence, kind)

    for s in sentences:
        low = s.lower()

        pl = _label_for_pain(low)
        if pl:
            pain_counter[pl] += 1
            quote_candidates.append((_quote_quality(s) + 0.5, s, "pain"))

        dp = _desire_phrase(low)
        if dp:
            desire_counter[dp] += 1
            quote_candidates.append((_quote_quality(s) + 0.6, s, "desire"))

        job = _jtbd_statement(low)
        if job:
            jtbd_counter[job] += 1

        wc, wi = _wtp_hits(low)
        if wc:
            wtp_count += wc
            wtp_intensity += wi

        wo = _workaround_phrase(low)
        if wo:
            workaround_counter[wo] += 1

        for em in _emotion_hits(low):
            emotion_counter[em] += 1

    def pct(n: int) -> float:
        return round(100.0 * n / total_s, 1)

    pain_list = []
    for label, c in pain_counter.most_common(8):
        pain_list.append({"label": label, "count": int(c), "percent": pct(int(c))})

    desire_list = []
    for text, c in desire_counter.most_common(10):
        desire_list.append({"text": text, "count": int(c), "percent": pct(int(c))})

    jobs_list = [{"statement": k, "count": int(v)} for k, v in jtbd_counter.most_common(8)]

    work_list = []
    for text, c in workaround_counter.most_common(10):
        work_list.append({"text": text, "count": int(c), "percent": pct(int(c))})

    # Emotion strength 0–100: scale relative to corpus
    max_e = max(emotion_counter.values(), default=0)
    emotions_out: list[dict[str, Any]] = []
    for em, c in emotion_counter.most_common(6):
        strength = int(round(min(100.0, 35.0 + 65.0 * (c / max(max_e, 1)))))
        emotions_out.append({"emotion": em, "count": int(c), "strength": strength})

    # Quotes: 8–10 unique, prefer pain/desire
    quote_candidates.sort(key=lambda x: (-x[0], -len(x[1])))
    picked: list[dict[str, str]] = []
    seen = set()
    for score, sent, kind in quote_candidates:
        if kind not in ("pain", "desire"):
            continue
        key = sent[:80]
        if key in seen:
            continue
        tag = "pain" if kind == "pain" else "desire"
        picked.append({"text": sent, "tag": tag})
        seen.add(key)
        if len(picked) >= 10:
            break

    if len(picked) < 8:
        for s in sentences:
            if len(picked) >= 10:
                break
            low = s.lower()
            key = s[:80]
            if key in seen:
                continue
            pl = _label_for_pain(low)
            dp = _desire_phrase(low)
            if not pl and not dp:
                continue
            if _quote_quality(s) <= 0:
                continue
            tag = "desire" if dp and not pl else "pain" if pl else "desire"
            picked.append({"text": s, "tag": tag})
            seen.add(key)

    trends_score = trends_strength_score(trends)
    pain_hits = sum(pain_counter.values())
    desire_hits = sum(desire_counter.values())
    pain_component = min(100.0, 18.0 * pain_hits / max(total_s / 10.0, 1.0))
    desire_component = min(100.0, 22.0 * desire_hits / max(total_s / 10.0, 1.0))
    wtp_component = min(100.0, wtp_count * 18.0 + min(40.0, wtp_intensity * 2.0))

    opportunity = (
        0.30 * trends_score
        + 0.30 * pain_component
        + 0.20 * desire_component
        + 0.20 * wtp_component
    )
    opportunity = float(max(0.0, min(100.0, round(opportunity, 1))))

    explanation_parts = []
    if trends_score >= 35:
        explanation_parts.append("search interest looks meaningful for this phrasing")
    elif trends_score > 0:
        explanation_parts.append("trends are present but modest")
    else:
        explanation_parts.append("trends data was thin or unavailable")

    if pain_hits:
        explanation_parts.append(f"people repeatedly describe friction ({pain_hits} pain-aligned sentences)")
    else:
        explanation_parts.append("limited explicit pain language in the sampled threads")

    if desire_hits:
        explanation_parts.append("clear articulated wants show up in discussions")
    if wtp_count:
        explanation_parts.append("some users signal willingness to pay")

    explanation = "; ".join(explanation_parts) + "."

    return {
        "reddit": {
            "totalPosts": len(bundle.posts),
            "totalComments": len(bundle.comments),
            "totalSentencesAnalyzed": len(sentences),
            "painPoints": pain_list,
            "desires": desire_list,
            "jobs": jobs_list,
            "willingnessToPay": {
                "count": int(wtp_count),
                "intensity": int(wtp_intensity),
            },
            "workarounds": work_list,
            "emotions": emotions_out,
            "quotes": picked[:10],
            "redditError": bundle.error,
        },
        "opportunityScore": {"score": opportunity, "explanation": explanation},
        "components": {
            "trendsStrength": round(trends_score, 1),
            "painIntensity": round(pain_component, 1),
            "desireFrequency": round(desire_component, 1),
            "wtpSignals": round(wtp_component, 1),
        },
    }
