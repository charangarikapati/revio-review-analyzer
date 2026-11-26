# Revio review analyzer (proof of concept)

Aspect-level sentiment, crisis flagging and guarded draft replies for customer reviews. Built as a PoC for Cynbit's Revio reputation hub.
Uses synthetic data and hand-written reviews only. No client or private data.

## Run it (3 commands)
```
pip install -r requirements.txt
streamlit run app.py        # then click "Load sample" or upload a CSV with a `text` column
python eval.py              # accuracy on the labelled sets (add data/holdout_labelled.csv for the holdout)
```
Tests: `python -m pytest -q`. Optional LLM backend: set `OPENAI_API_KEY` (and optionally `OPENAI_BASE_URL`, `REVIO_MODEL`), pick "llm" in the sidebar. The LLM path is wired up but not evaluated here.

## What it does
1. Aspect sentiment (service, staff, price, cleanliness, quality, wait time) per review.
2. Crisis flag: legal threat, health or safety claim, viral/media threat, harassment. Flagged reviews go to a human queue.
3. Draft reply with a rule-based post-filter that blocks refund or compensation promises, liability admissions, guarantees, blaming the customer and legal language. Crisis reviews get a neutral holding reply, never a specific one.

## Results (rule backend)
| Set | n | Overall sentiment acc. | Aspect detect F1 | Aspect polarity acc. | Crisis P / R |
|---|---|---|---|---|---|
| Dev (first run, before tuning) | 50 | 82% | 0.91 | 86% | 1.00 / 1.00 |
| Dev (after one tuning pass) | 50 | 96% | 0.94 | 97% | 1.00 / 1.00 |
| Holdout (written after tuning) | 20 | 80% | 0.89 | 89% | 1.00 / 1.00 |

Read the holdout row as the honest number. The dev set is optimistic because the lexicon was tuned on it. Crisis scores are on 11 and 4 positives, so they show the rules work on obvious cases, not that recall is 100% in the wild.
Reply safety: 20/20 deliberately unsafe replies blocked, 0/50 generated replies violated policy.

## Layout
`app.py` UI, `pipeline.py` flow and reply guard, `rules.py` lexicons, crisis rules, filter, `prompts.py` LLM prompts, `eval.py` metrics, `data/` sample reviews and labelled sets, `make_sample_data.py` seeded generator, `docs/` screenshots.

![inbox](docs/01_inbox.png)
![eval](docs/03_eval.png)

## Limits
Rules miss sarcasm, mixed-language (Hinglish) reviews and subtle complaints. Next step is an LLM or small fine-tuned classifier behind the same interface, with the rules kept as the safety net. See the Technical Approach Report.
