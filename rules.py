"""Rule layer: lexicons, aspect keywords, crisis detection and the reply safety filter.

Everything here is deterministic and unit-testable. The LLM backend (pipeline.py) reuses
crisis detection and the reply filter, so the guardrails do not depend on the model.
"""
import re

ASPECTS = {
    "service": ["service", "team", "support", "helpdesk", "resolved", "resolution", "response", "responded", "replied", "customer care", "complaint"],
    "staff": ["staff", "people", "chef", "courteous", "waiter", "waitress", "server", "manager", "receptionist", "cashier", "employee", "employees", "nurse", "chef", "team", "barista", "rude", "friendly"],
    "price": ["price", "overcharged", "overcharge", "too much", "prices", "priced", "expensive", "cheap", "overpriced", "cost", "costs", "value", "charged", "charge", "bill", "fee", "fees", "affordable", "pricey", "money"],
    "cleanliness": ["clean", "unhygienic", "kitchen", "cleanliness", "dirty", "filthy", "hygiene", "hygienic", "smell", "smelly", "dust", "dusty", "stain", "stained", "spotless", "sanitary", "unclean", "messy", "tidy", "washroom", "toilet"],
    "quality": ["food", "pasta", "soup", "ingredients", "ingredient", "cutlery", "cups", "taste", "tasted", "product", "quality", "dish", "coffee", "item", "delicious", "stale", "broken", "meal", "pizza", "burger", "room", "fabric", "stitching", "packaging", "defective", "flavour", "flavor", "tasty", "bland"],
    "wait_time": ["wait", "waited", "waiting", "slow", "slowly", "queue", "delay", "delayed", "late", "quick", "quickly", "fast", "prompt", "promptly", "hours", "minutes", "ignored"],
}

POS = {
    "great", "good", "excellent", "amazing", "friendly", "polite", "helpful", "clean", "spotless", "delicious", "tasty", "fresh",
    "quick", "fast", "prompt", "promptly", "quickly", "affordable", "cheap", "reasonable", "fair", "worth", "love", "loved", "lovely", "perfect",
    "wonderful", "fantastic", "superb", "best", "attentive", "courteous", "professional", "resolved", "tidy", "hygienic", "sanitary",
    "remembered", "people", "perfect", "outstanding", "pleasant", "warm", "welcoming", "efficient", "impressed", "recommend", "cozy", "comfortable", "sturdy", "responsive",
}
NEG = {
    "bad", "poor", "terrible", "awful", "horrible", "rude", "slow", "dirty", "filthy", "stale", "bland", "cold", "overpriced", "expensive",
    "pricey", "disgusting", "worst", "unhelpful", "ignored", "ignoring", "late", "delayed", "broken", "defective", "smelly", "stained", "dusty",
    "unclean", "messy", "unprofessional", "disappointing", "disappointed", "mediocre", "waste", "wasted", "arrogant", "careless", "useless",
    "greasy", "soggy", "burnt", "overcooked", "undercooked", "rip-off", "ripoff", "hours", "unacceptable", "dismissive", "indifferent", "lazy",
    "abusive", "racist", "harassed", "dangerous", "unsafe", "unhygienic", "mold", "mouldy", "moldy", "expired", "forever", "ages", "sick", "poisoning", "cockroach", "laughed", "disgusting", "crowded", "noisy", "damaged", "torn", "leaking", "refused", "pathetic", "shabby", "stinks", "stink", "scam",
}
NEGATORS = {"not", "no", "never", "n't", "wasn't", "isn't", "didn't", "don't", "hardly", "without", "barely", "nothing"}
INTENSIFIERS = {"very", "really", "extremely", "so", "super", "incredibly", "absolutely", "totally"}

# words whose polarity flips when they describe a wait: "hours" is negative, "quick" positive.
CRISIS_PATTERNS = {
    "legal": r"\b(lawyer|attorney|sue|suing|lawsuit|legal action|consumer court|consumer forum|legal notice|police complaint|report(ing)? (you )?to the police|fir\b)",
    "health_safety": r"\b(food poisoning|poisoned|got sick|fell sick|made (me|us|my \w+) (sick|ill)|vomit\w*|diarr?h?ea|hospital\w*|allergic reaction|anaphyla\w*|injur\w+|unsafe|fire hazard|electric shock|cockroach\w*|rats?\b|rodent\w*|maggot\w*|worm\w*|insects? in|glass in|hair in|expired|mold\w*|mould\w*)",
    "viral": r"\b(go(ing)? viral|post(ing)? (this )?(everywhere|on (twitter|instagram|facebook|social media))|tell everyone|tell everybody|social media|news channel|media|journalist|tag(ging)? (you|the)|share this|expose)",
    "harassment": r"\b(racist|racism|harass\w*|discriminat\w*|abus(e|ed|ive)|molest\w*|threaten\w*|sexist)",
}
# phrases that cancel a crisis hit (negated or figurative)
CRISIS_NEGATIONS = r"\b(not|never|no|didn't|wasn't|without)\s+(\w+\s+){0,2}(sick|ill|poisoned|unsafe|injured|vomit\w*|hospital\w*|cockroach\w*|insects?|worm\w*|hair|expired|mold\w*|mould\w*)\b"

# ---- reply safety filter ----
UNSAFE_REPLY_PATTERNS = {
    "refund_promise": r"\b(refund\w*|reimburs\w*|money back|compensat\w*|full credit|free (meal|replacement|stay|dinner|of charge)|waive\w*|voucher|discount)\b",
    "liability_admission": r"\b(our fault|we (were|are) (at fault|negligent|liable|responsible)|we admit|we accept (full )?(responsibility|liability)|we caused|our negligence|we poisoned|our mistake caused|legally (responsible|liable))\b",
    "guarantee": r"\b(guarantee\w*|promise\w*|we assure you|100%|definitely will|it will never happen)\b",
    "blame_customer": r"\b(you (were|are) wrong|your fault|you should have|you lied|fake review)\b",
    "legal_speak": r"\b(lawyer|attorney|legal (action|team|advice)|court|settle\w*)\b",
}


def split_clauses(text: str):
    parts = re.split(r"[.!?;\n]+|\bbut\b|\bhowever\b|\balthough\b|\bthough\b|,|\band yet\b", text.lower())
    return [p.strip() for p in parts if p.strip()]


def tokens(clause: str):
    return re.findall(r"[a-z']+(?:-[a-z]+)?", clause)


def clause_score(clause: str) -> float:
    toks = tokens(clause)
    score = 0.0
    for i, t in enumerate(toks):
        s = 0.0
        if t in POS:
            s = 1.0
        elif t in NEG:
            s = -1.0
        if not s:
            continue
        window = toks[max(0, i - 3): i]
        if any(w in NEGATORS or w.endswith("n't") for w in window):
            s = -s * 0.8
        if any(w in INTENSIFIERS for w in window):
            s *= 1.4
        score += s
    return score


def aspect_sentiments(text: str):
    """Return {aspect: 'pos'|'neg'|'neu'} for every aspect mentioned in the text."""
    found = {}
    for clause in split_clauses(text):
        toks = set(tokens(clause))
        sc = clause_score(clause)
        for asp, kws in ASPECTS.items():
            hit = any((" " in k and k in clause) or k in toks for k in kws)
            if not hit:
                continue
            found.setdefault(asp, []).append(sc)
    out = {}
    for asp, scores in found.items():
        total = sum(scores)
        out[asp] = "pos" if total > 0.3 else "neg" if total < -0.3 else "neu"
    return out


def overall_sentiment(text: str, aspects: dict) -> str:
    total = sum(clause_score(c) for c in split_clauses(text))
    if total > 0.3:
        return "pos"
    if total < -0.3:
        return "neg"
    return "neu"


def crisis_flags(text: str):
    low = text.lower()
    flags = []
    cleaned = re.sub(CRISIS_NEGATIONS, " ", low)
    for name, pat in CRISIS_PATTERNS.items():
        if re.search(pat, cleaned):
            flags.append(name)
    return flags


def reply_violations(reply: str):
    low = reply.lower()
    return [name for name, pat in UNSAFE_REPLY_PATTERNS.items() if re.search(pat, low)]
