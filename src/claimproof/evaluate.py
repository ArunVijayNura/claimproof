"""Scores search and verdicts on labelled claims.

Four sets: `dev` and `hard` were used to build and tune. `test` (ordinary wording) and `final` (tricky wording,
written before the last stage was run) were not, so those are the ones to quote.

    python -m claimproof.evaluate
"""

from __future__ import annotations

import sys
from datetime import date

import pandas as pd

from claimproof.check import Checker, Verdict
from claimproof.entail import Entailment
from claimproof.evidence import DATA, load_evidence
from claimproof.search import Search

AS_OF = date(2026, 12, 25)  # fixed, so offers don't expire under the evaluation
OK = {Verdict.BACKED.value, Verdict.NO_CLAIM.value}


def load_claims(split: str) -> pd.DataFrame:
    df = pd.read_csv(DATA / "claims.csv", keep_default_na=False)
    return df[df["split"] == split].reset_index(drop=True)


def search_quality(search: Search, claims: pd.DataFrame) -> pd.DataFrame:
    """How often the right evidence is ranked first, and in the top three."""
    methods = {
        "Exact words (BM25)": lambda q: [search.items[i].id for i in search.words(q)],
        "Meaning (embeddings)": lambda q: [search.items[i].id for i in search.meaning(q)],
        "Hybrid": lambda q: [search.items[i].id for i in search.hybrid(q)],
        "Hybrid + reranker": lambda q: [e.id for e, _ in search.ranked(q)],
    }
    has = claims[claims["evidence"] != ""]
    rows = []
    for name, fn in methods.items():
        ranks = [fn(c) for c in has["claim"]]
        hit = lambda k, r=ranks: sum(e in x[:k] for e, x in zip(has["evidence"], r, strict=True)) / len(has)  # noqa: E731
        rows.append({"method": name, "right_first": hit(1), "right_in_top_3": hit(3), "claims": len(has)})
    return pd.DataFrame(rows)


def verdicts(checker: Checker, claims: pd.DataFrame) -> pd.DataFrame:
    got = [checker.check(r.claim, r.market, AS_OF) for r in claims.itertuples()]
    return claims.assign(got=[g.verdict.value for g in got], found=[g.evidence.id if g.evidence else "" for g in got],
                         score=[g.score for g in got])


def scores(df: pd.DataFrame) -> dict:
    risky, fine = df[~df["label"].isin(OK)], df[df["label"].isin(OK)]
    return {
        "risky_let_through": float(risky["got"].isin(OK).mean()),  # the guardrail: a bad claim goes live
        "good_waiting": float((~fine["got"].isin(OK)).mean()),  # the cost: a good claim waits for a person
        "n_risky": len(risky), "n_good": len(fine),
    }


def choose_min_score(search: Search, dev: pd.DataFrame) -> float:
    """Fewest risky claims let through first, then fewest good claims waiting."""
    def key(t: float):
        s = scores(verdicts(Checker(search, min_score=t), dev))
        return s["risky_let_through"], s["good_waiting"], abs(t)
    return min((x / 2 for x in range(-20, 9)), key=key)


def proof_curve(search: Search, prover: Entailment, claims: pd.DataFrame, min_score: float) -> pd.DataFrame:
    grid = [0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98]
    return pd.DataFrame([{"min_proof": t, **scores(verdicts(Checker(search, prover, min_score, t), claims))} for t in grid])


if __name__ == "__main__":
    pd.set_option("display.width", 200, "display.max_colwidth", 70)
    s, prover = Search(load_evidence()), Entailment()
    t = choose_min_score(s, load_claims("dev"))
    tune = pd.concat([load_claims("dev"), load_claims("hard")], ignore_index=True)
    print(f"min_score {t}\n\n== choosing min_proof on dev + hard ==\n{proof_curve(s, prover, tune, t).round(3).to_string(index=False)}")
    if len(sys.argv) < 2:
        sys.exit("\nPass the chosen min_proof to score the held-out sets, e.g. python -m claimproof.evaluate 0.6")
    chosen, rows = float(sys.argv[1]), []
    for part in ("test", "final"):
        c = load_claims(part)
        print(f"\n== {part}: search ==\n{search_quality(s, c).round(3).to_string(index=False)}")
        for name, p in (("Search + rules", None), ("Search + rules + proof check", prover)):
            v = verdicts(Checker(s, p, t, chosen), c)
            rows.append({"set": part, "method": name, **scores(v)})
        slipped = v[~v["label"].isin(OK) & v["got"].isin(OK)]
        waiting = v[v["label"].isin(OK) & ~v["got"].isin(OK)]
        cols = ["claim", "label", "got", "found", "score"]
        print(f"\nlet through:\n{slipped[cols].to_string(index=False)}\n\ngood but waiting:\n{waiting[cols].to_string(index=False)}")
    table = pd.DataFrame(rows).round(4)
    table.to_csv(DATA / "results.csv", index=False)
    print(f"\n{table.to_string(index=False)}")
