---
title: "Technical Approach Report: Revio Review Analyzer PoC"
subtitle: "AI/ML Engineer Intern assessment submission"
---

**Garikapati Charandeep** | +91 80748 22651 | charandeepgarikapati@gmail.com

## 1. Problem and scope
Input: a CSV of reviews (`text`, optional `id`, `location`, `rating`). Output per review: overall sentiment, per-aspect sentiment, crisis flags, a "needs human" decision and a safe draft reply.
In scope: the analysis pipeline, a review inbox UI, evaluation. Out of scope: syncing from Google or social APIs, auth and roles, posting replies, multilingual support.

## 2. Architecture
```
CSV / API -> preprocessing (clause split, normalise)
          -> analysis backend: rules (default) | LLM (optional, JSON schema)
          -> crisis detector (always runs, OR-ed with LLM output)
          -> reply drafting -> rule-based safety filter -> needs_human routing
          -> Streamlit UI (inbox, crisis queue, branch view, evaluation)
```
The crisis detector and the reply filter sit outside the model on purpose, so safety does not depend on a model behaving.

## 3. Data
- `data/sample_reviews.csv`: 150 synthetic reviews over 3 locations, generated from templates (seeded, `make_sample_data.py`). Used for the demo only, never for metrics.
- `data/eval_labelled.csv`: 50 reviews I wrote and labelled by hand (overall sentiment, aspect polarity, crisis yes/no). 11 crisis cases.
- `data/holdout_labelled.csv`: 20 more written and labelled after the rule tuning, for an unbiased check. 4 crisis cases.
- No real client data, no scraped data, no personal data.

## 4. Model choices
- **Default: lexicon and rules.** Free, instant, offline, deterministic, easy to audit. It also gives a baseline any model has to beat. Latency is well under 1 ms per review on a laptop.
- **LLM backend (wired, not evaluated):** any OpenAI-compatible chat endpoint with temperature 0 and a strict JSON schema. Better on sarcasm, mixed aspects and other languages. Cost grows per review, so batching and caching are needed. I did not run it, so I make no accuracy claim for it.
- **Recommended production shape:** LLM or a small fine-tuned multilingual classifier for sentiment and aspects, rules kept for crisis detection and the reply filter.

## 5. Prompt and guardrail design
- Analysis prompt asks for JSON only (overall, aspects mentioned, four crisis booleans) and forbids inferring aspects from star ratings (`prompts.py`).
- Reply prompt hard rules: no refund, compensation, discount or free item; no admission of fault or liability; no promises; no legal talk; no blaming the customer; under 60 words; move the conversation to a private channel.
- Post-filter (`rules.py`): regex families for refund promise, liability admission, guarantee, blaming the customer and legal language. Any hit replaces the reply with a neutral fallback and records the blocked violation.
- Crisis reviews skip drafting and get a neutral holding reply, and are queued for a human.

## 6. Evaluation
Metrics: overall sentiment accuracy and macro F1, aspect detection precision/recall/F1, aspect polarity accuracy on correctly detected aspects, crisis precision and recall, reply safety.

| Set | n | Overall acc. | Macro F1 | Aspect F1 | Aspect polarity acc. | Crisis P / R |
|---|---|---|---|---|---|---|
| Dev, first run | 50 | 0.82 | 0.71 | 0.91 | 0.86 | 1.00 / 1.00 |
| Dev, after one tuning pass | 50 | 0.96 | 0.87 | 0.94 | 0.97 | 1.00 / 1.00 |
| Holdout | 20 | 0.80 | 0.70 | 0.89 | 0.89 | 1.00 / 1.00 |

Reply safety: 20 of 20 hand-written unsafe replies blocked, and 0 of 50 generated replies violate the policy.

**Reading the numbers honestly.** The dev jump from 0.82 to 0.96 came from adding words to the lexicon after looking at the misses, so it is optimistic. The holdout (0.80) is the better estimate, and with only 20 reviews it has a wide margin of error. Crisis results rest on 11 and 4 positive cases, so they only show the rules catch clear cases.

**Error analysis (holdout).** Misses came from: polite or neutral wording around a real complaint ("average at best" read as positive), mixed reviews where a positive and a negative cancel out in the overall label ("delicious but overpriced"), words that map to two aspects (team: service or staff), and negative tone words not in the lexicon. A model-based backend should help with these.

## 7. Productionising
- Queue incoming reviews, process in batches, cache by text hash, retry with backoff.
- Multi-tenant isolation per client and location. Roles as in Revio: advisor drafts, manager approves, admin sees the crisis queue.
- Human in the loop for every crisis and any reply the filter changed. Log model, prompt version, filter hits and human edits.
- Monitoring: weekly accuracy on a rolling labelled sample, crisis recall alerts, filter-hit rate, cost per review.
- Privacy: minimal storage, redact names and health details before logging, no training on client data without consent.

## 8. Execution plan
| When | Work |
|---|---|
| Week 1 | PoC (done), label 200 to 300 reviews from a consenting pilot client |
| Week 2 | LLM backend evaluated against the rules on the same set, pick by cost and accuracy |
| Weeks 3 to 4 | Pilot with 2 clients, approval flow, crisis alerts |
| Month 2 to 3 | Dashboard integration, multilingual support, monitoring |

## 9. Repo guide
```
pip install -r requirements.txt
streamlit run app.py
python eval.py            # dev set; add data/holdout_labelled.csv for the holdout
python -m pytest -q
```
Optional LLM: `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `REVIO_MODEL`. Layout: `app.py`, `pipeline.py`, `rules.py`, `prompts.py`, `eval.py`, `data/`, `docs/` (screenshots), `tests/`.
