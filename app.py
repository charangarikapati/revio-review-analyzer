"""Revio review analyzer PoC (Streamlit). Run: streamlit run app.py"""
import pandas as pd
import streamlit as st

import eval as ev
import pipeline

st.set_page_config(page_title="Revio Review Analyzer (PoC)", layout="wide")
st.title("Revio review analyzer: aspect sentiment, crisis flag, guarded reply")
st.caption("Proof of concept using synthetic or public review data only. Default backend is rule-based and runs offline.")

with st.sidebar:
    backend = st.radio("Backend", ["rules", "llm"], help="'llm' needs OPENAI_API_KEY. Not evaluated in this repo.")
    st.markdown("Upload a CSV with a `text` column. Optional: `id`, `location`, `rating`.")
    up = st.file_uploader("Reviews CSV", type="csv")
    use_sample = st.button("Load sample (150 synthetic reviews)")

tab_inbox, tab_branch, tab_eval = st.tabs(["Review inbox", "Branch view", "Evaluation"])

df = None
if up is not None:
    df = pd.read_csv(up)
elif use_sample or st.session_state.get("sample"):
    st.session_state["sample"] = True
    df = pd.read_csv("data/sample_reviews.csv")


@st.cache_data(show_spinner=False)
def run_all(frame: pd.DataFrame, backend: str):
    out = []
    for r in frame.to_dict("records"):
        res = pipeline.analyze(str(r["text"]), r.get("rating"), r.get("location"), backend)
        out.append({
            "id": r.get("id", ""), "location": r.get("location", ""), "rating": r.get("rating"),
            "review": res.text, "overall": res.overall,
            "aspects": ", ".join(f"{a}:{s}" for a, s in res.aspects.items()),
            "crisis": ", ".join(res.crisis), "needs_human": res.needs_human, "draft_reply": res.reply,
        })
    return pd.DataFrame(out)


with tab_inbox:
    if df is None:
        st.info("Upload a CSV or load the sample from the sidebar.")
    else:
        if "text" not in df.columns:
            st.error("CSV needs a `text` column.")
            st.stop()
        res = run_all(df, backend)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Reviews", len(res))
        c2.metric("Negative", int((res.overall == "neg").sum()))
        c3.metric("Crisis flagged", int((res.crisis != "").sum()))
        c4.metric("Needs human", int(res.needs_human.sum()))
        only = st.checkbox("Show only reviews that need a human", value=False)
        view = res[res.needs_human] if only else res
        st.dataframe(view.assign(needs_human=view.needs_human.map({True: "NEEDS HUMAN", False: ""})), use_container_width=True, height=420)
        st.subheader("Crisis queue")
        for _, r in res[res.crisis != ""].head(8).iterrows():
            st.error(f"[{r.crisis}] {r.review}")
            st.caption(f"Draft reply (held for human approval): {r.draft_reply}")

with tab_branch:
    if df is None or "location" not in df.columns:
        st.info("Needs a CSV with a `location` column.")
    else:
        res = run_all(df, backend)
        res["neg"] = (res.overall == "neg").astype(int)
        res["crisis_flag"] = (res.crisis != "").astype(int)
        agg = res.groupby("location").agg(reviews=("review", "count"), avg_rating=("rating", "mean"),
                                           negative_share=("neg", "mean"), crisis=("crisis_flag", "sum")).round(2)
        st.dataframe(agg, use_container_width=True)
        st.bar_chart(agg["negative_share"])

with tab_eval:
    st.write("Accuracy of the **rule backend** on hand-labelled reviews (50 dev set, 20 holdout written after tuning).")
    for name, path in [("Dev set (50, rules were tuned on this)", "data/eval_labelled.csv"), ("Holdout (20, not tuned on)", "data/holdout_labelled.csv")]:
        out, errs = ev.run(path)
        st.subheader(name)
        a, b, c, d = st.columns(4)
        a.metric("Overall sentiment acc.", f"{out['overall_accuracy']:.0%}")
        b.metric("Aspect F1", f"{out['aspect_detect_f1']:.2f}")
        c.metric("Aspect polarity acc.", f"{out['aspect_polarity_accuracy_on_detected']:.0%}")
        d.metric("Crisis P / R", f"{out['crisis_precision']:.2f} / {out['crisis_recall']:.2f}")
        if name.startswith("Dev"):
            st.write("Reply safety checks:", out["reply_safety"])
        with st.expander(f"{len(errs)} reviews with at least one miss"):
            st.dataframe(pd.DataFrame(errs, columns=["id", "text", "gold_overall", "pred_overall", "gold_aspects", "pred_aspects", "gold_crisis", "pred_crisis"]).astype(str))
