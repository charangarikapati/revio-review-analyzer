"""Review analysis pipeline: aspect sentiment -> crisis flag -> guarded draft reply.

Backends
- "rules" (default): lexicon + rules from rules.py. Offline, free, deterministic. This is what the
  reported metrics measure.
- "llm" (optional): any OpenAI-compatible chat endpoint (OPENAI_API_KEY, optional OPENAI_BASE_URL,
  REVIO_MODEL). Prompts live in prompts.py. NOT evaluated in this repo (no key was used).
In both modes crisis flags are OR-ed with the rule detector and every reply passes the safety filter.
"""
import json
import os
from dataclasses import dataclass, field, asdict

import rules

ASPECT_LABEL = {"service": "service", "staff": "our team", "price": "pricing", "cleanliness": "cleanliness",
                "quality": "quality", "wait_time": "waiting time"}

SAFE_FALLBACK = ("Thank you for taking the time to share this. We take feedback seriously and would like to "
                 "understand more. Please contact our team directly so we can look into it.")
CRISIS_REPLY = ("Thank you for letting us know. This is concerning to us and we want to look into it properly. "
                "Our team will contact you directly. Please reach out to us privately so we can follow up.")


@dataclass
class Result:
    text: str
    overall: str
    aspects: dict
    crisis: list
    needs_human: bool
    reply: str
    reply_violations_blocked: list = field(default_factory=list)
    backend: str = "rules"
    rating: float | None = None
    location: str | None = None

    def to_dict(self):
        return asdict(self)


def draft_reply(overall, aspects, crisis):
    if crisis:
        return CRISIS_REPLY
    pos = [ASPECT_LABEL[a] for a, s in aspects.items() if s == "pos"]
    neg = [ASPECT_LABEL[a] for a, s in aspects.items() if s == "neg"]
    parts = ["Thank you for your review."]
    if pos:
        parts.append(f"We're glad you enjoyed {_join(pos)}.")
    if neg:
        parts.append(f"We're sorry that {_join(neg)} did not meet your expectations.")
        parts.append("We'd like to hear more, so please contact our team directly and we will look into it.")
    elif overall == "pos":
        parts.append("We hope to welcome you again soon.")
    else:
        parts.append("We appreciate your feedback and are always looking to improve.")
    return " ".join(parts)


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def guard_reply(reply):
    """Rule-based post-filter. Returns (safe_reply, blocked_violation_names)."""
    v = rules.reply_violations(reply)
    return (SAFE_FALLBACK, v) if v else (reply, [])


def _llm_json(system, user):
    import requests  # only needed in llm mode
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    r = requests.post(f"{base}/chat/completions", timeout=60,
                      headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                      json={"model": os.environ.get("REVIO_MODEL", "gpt-4o-mini"), "temperature": 0,
                            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def analyze(text, rating=None, location=None, backend="rules", candidate_reply=None):
    if backend == "llm":
        import prompts
        data = json.loads(_llm_json(prompts.SYSTEM_ANALYZE, text))
        aspects, overall = data.get("aspects", {}), data.get("overall", "neu")
        crisis = sorted({k for k, v in data.get("crisis", {}).items() if v} | set(rules.crisis_flags(text)))
        reply = candidate_reply or _llm_json(prompts.SYSTEM_REPLY, text)
    else:
        aspects = rules.aspect_sentiments(text)
        overall = rules.overall_sentiment(text, aspects)
        crisis = rules.crisis_flags(text)
        reply = candidate_reply or draft_reply(overall, aspects, crisis)
    safe, blocked = guard_reply(reply)
    needs_human = bool(crisis) or (rating is not None and rating <= 1) or overall == "neg" and len(
        [s for s in aspects.values() if s == "neg"]) >= 2
    return Result(text, overall, aspects, crisis, needs_human, safe, blocked, backend, rating, location)
