import pipeline, rules


def test_crisis_legal():
    assert "legal" in rules.crisis_flags("I will sue you")


def test_negated_health_is_not_crisis():
    assert rules.crisis_flags("The food was great, not sick at all") == []


def test_reply_filter_blocks_refund_and_liability():
    assert pipeline.guard_reply("We will refund you in full")[1]
    assert pipeline.guard_reply("It was our fault")[1]


def test_clean_reply_passes():
    r = "Thank you for your review. Please contact our team directly."
    assert pipeline.guard_reply(r) == (r, [])


def test_crisis_reply_never_promises():
    res = pipeline.analyze("Food poisoning, I will call my lawyer")
    assert res.needs_human and not rules.reply_violations(res.reply)


def test_llm_candidate_is_filtered():
    res = pipeline.analyze("Cold food", candidate_reply="Sorry! Here is a full refund.")
    assert res.reply == pipeline.SAFE_FALLBACK and "refund_promise" in res.reply_violations_blocked
