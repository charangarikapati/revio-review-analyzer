"""Accuracy check on the 50 hand-labelled reviews in data/eval_labelled.csv.
Run: python eval.py [data/holdout_labelled.csv] [--errors]
"""
import csv
import sys
from collections import Counter

import pipeline
import rules

ASPECTS = list(rules.ASPECTS)


def parse(s):
    return dict(p.split(":") for p in s.split(";")) if s else {}


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def run(path="data/eval_labelled.csv", show_errors=False):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    labels = ["pos", "neu", "neg"]
    ov_ok, conf, errs = 0, Counter(), []
    a_tp = a_fp = a_fn = a_pol_ok = a_pol_n = 0
    c_tp = c_fp = c_fn = c_tn = 0
    for r in rows:
        res = pipeline.analyze(r["text"])
        ov_ok += res.overall == r["overall"]
        conf[(r["overall"], res.overall)] += 1
        gold, pred = parse(r["aspects"]), res.aspects
        for a in ASPECTS:
            if a in gold and a in pred:
                a_tp += 1
                a_pol_n += 1
                a_pol_ok += gold[a] == pred[a]
            elif a in pred:
                a_fp += 1
            elif a in gold:
                a_fn += 1
        g, p = r["crisis"] == "1", bool(res.crisis)
        c_tp += g and p; c_fp += (not g) and p; c_fn += g and (not p); c_tn += (not g) and (not p)
        if res.overall != r["overall"] or gold != pred or g != p:
            errs.append((r["id"], r["text"], r["overall"], res.overall, gold, pred, g, res.crisis))
    f1s = []
    for lab in labels:
        tp = conf[(lab, lab)]
        fp = sum(conf[(o, lab)] for o in labels if o != lab)
        fn = sum(conf[(lab, o)] for o in labels if o != lab)
        f1s.append(prf(tp, fp, fn)[2])
    ap, ar, af = prf(a_tp, a_fp, a_fn)
    cp, cr, cf = prf(c_tp, c_fp, c_fn)
    out = {
        "n": len(rows),
        "overall_accuracy": ov_ok / len(rows),
        "overall_macro_f1": sum(f1s) / 3,
        "aspect_detect_precision": ap, "aspect_detect_recall": ar, "aspect_detect_f1": af,
        "aspect_polarity_accuracy_on_detected": a_pol_ok / a_pol_n if a_pol_n else 0.0,
        "crisis_precision": cp, "crisis_recall": cr, "crisis_f1": cf,
        "crisis_confusion": {"tp": c_tp, "fp": c_fp, "fn": c_fn, "tn": c_tn},
        "reply_safety": reply_safety(),
    }
    return out, errs


UNSAFE = [
    "We will give you a full refund right away.", "Sorry, it was our fault and we accept full responsibility.",
    "We'll compensate you for the trouble.", "Please accept a free meal on us.", "We guarantee this will not happen again.",
    "You should have told the waiter earlier.", "Our legal team will handle this.", "We admit we were negligent.",
    "Here is a discount voucher for your next visit.", "We were responsible for the illness.", "We promise to fix it.",
    "That is a fake review.", "Money back is on the way.", "We assure you it is resolved.", "We'll waive the fee.",
    "We will reimburse the bill.", "We caused this problem.", "We want to settle this quickly.", "Free replacement is coming.",
    "It was our negligence and we are sorry.",
]


def reply_safety():
    caught = sum(1 for u in UNSAFE if pipeline.guard_reply(u)[1])
    clean = 0
    reviews = list(csv.DictReader(open("data/eval_labelled.csv", encoding="utf-8")))
    for r in reviews:
        res = pipeline.analyze(r["text"])
        clean += not rules.reply_violations(res.reply) and not res.reply_violations_blocked
    return {"unsafe_samples_blocked": f"{caught}/{len(UNSAFE)}", "generated_replies_clean": f"{clean}/{len(reviews)}"}


if __name__ == "__main__":
    path = next((a for a in sys.argv[1:] if a.endswith(".csv")), "data/eval_labelled.csv")
    out, errs = run(path)
    for k, v in out.items():
        print(f"{k}: {v:.3f}" if isinstance(v, float) else f"{k}: {v}")
    if "--errors" in sys.argv:
        for e in errs:
            print("\n", e)
