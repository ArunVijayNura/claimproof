"""ClaimProof demo.  streamlit run app/app.py"""

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from claimproof.api import build_checker  # noqa: E402
from claimproof.check import Verdict  # noqa: E402

st.set_page_config(page_title="ClaimProof", page_icon="🧾", layout="wide")
LABEL = {
    Verdict.BACKED: "✅ Backed", Verdict.NO_CLAIM: "⚪ Slogan", Verdict.REVIEW: "👤 Needs a person", Verdict.MISMATCH: "❌ Doesn't match",
    Verdict.WRONG_MARKET: "❌ Wrong market", Verdict.EXPIRED: "❌ Expired", Verdict.NO_PROOF: "❌ No proof",
}
checker = st.cache_resource(show_spinner="Loading the models (first visit takes about a minute)…")(build_checker)()

st.title("🧾 ClaimProof")
st.markdown("**Every claim in an ad needs a receipt.** Paste ad copy and see which claims your approved evidence proves.")
st.caption("Strideon is a made-up fitness app. Every fact, price and study here is fictional.")
one, many, scores, library = st.tabs(["Check an ad", "Check a batch", "How good is it?", "Evidence library"])


def receipt(r) -> str:
    return f"{r.evidence.id} · {r.evidence.text}" if r.evidence else "None found"


with one:
    left, right = st.columns([4, 1])
    ad = left.text_area("Ad copy", "Start your running story today. Rated 4.6 on Google Play. Get a 30-day free trial. "
                        "Refunds on monthly plans too. Get rid of back pain for good.", height=110, max_chars=2000)
    market = right.selectbox("Market", ["IN", "US"], format_func={"IN": "India", "US": "United States"}.get)
    today = right.date_input("Check as of", date(2026, 12, 25), help="Offers and studies expire. Move the date to see it happen.")
    results = checker.check_ad(ad, market, today)
    if results:
        bad = [r for r in results if not r.can_run]
        (st.success if not bad else st.error)(
            "This ad can run." if not bad else f"This ad can't run yet: {len(bad)} of {len(results)} lines need a fix or a person.")
        table = [{"Line": r.claim, "Verdict": LABEL[r.verdict], "Why": r.reason, "Receipt": receipt(r)} for r in results]
        st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch",
                     column_config={"Receipt": st.column_config.TextColumn(width="large")})

with many:
    st.markdown("Ten sample ads, checked together. AI tools write hundreds of variants, and nobody can read them all.")
    rows = []
    for a in pd.read_csv(ROOT / "data" / "sample_ads.csv").itertuples():
        res = checker.check_ad(a.ad, a.market, today)
        stop = [r for r in res if not r.can_run]
        only_review = stop and all(r.verdict is Verdict.REVIEW for r in stop)
        rows.append({"Ad": a.id, "Market": a.market, "Copy": a.ad,
                     "Decision": "✅ Can run" if not stop else "👤 Needs a person" if only_review else "❌ Fix first",
                     "Problem": " · ".join(f"“{r.claim}”: {LABEL[r.verdict][2:].strip().lower()}" for r in stop)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

with scores:
    st.markdown("Scored on **86 labelled lines that were not used for tuning**: 46 in ordinary wording and 40 written to fool the checker.")
    df = pd.read_csv(ROOT / "data" / "results.csv")
    df["set"] = df["set"].map({"test": "Ordinary wording", "final": "Tricky wording"})
    st.dataframe(df.rename(columns={"set": "Test set", "method": "Method", "risky_let_through": "Bad claims let through",
                                    "good_waiting": "Good claims made to wait", "n_risky": "Bad claims", "n_good": "Good claims"}),
                 hide_index=True, width="stretch", column_config={
                     k: st.column_config.NumberColumn(format="percent") for k in ("Bad claims let through", "Good claims made to wait")})
    st.info("**The trade-off:** the proof check stops the tricky bad claims, but more than 1 in 4 good claims then wait for a person. "
            "A bad claim can cost a rejected ad or a regulator's letter; a wait costs review time. The sets are small and "
            "written by the author, so expect worse results on real ads.")

with library:
    ev = pd.DataFrame([{"ID": e.id, "Topic": e.title, "Approved fact": e.text, "Markets": ", ".join(e.markets) or "All",
                        "Valid until": e.until} for e in checker.search.items])
    st.dataframe(ev, hide_index=True, width="stretch", column_config={"Approved fact": st.column_config.TextColumn(width="large")})
