"""HTTP API: send ad copy, get a verdict and a receipt for every claim.

    uvicorn claimproof.api:create_app --factory
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from claimproof.check import Checker, Result, split_claims
from claimproof.evidence import load_evidence


class AdIn(BaseModel):
    ad: str = Field(min_length=3, max_length=2_000)
    market: Literal["IN", "US"] = "IN"


def as_dict(r: Result) -> dict:
    return {"claim": r.claim, "verdict": r.verdict.value, "can_run": r.can_run, "reason": r.reason,
            "evidence": {"id": r.evidence.id, "text": r.evidence.text} if r.evidence else None}


def build_checker() -> Checker:
    from claimproof.entail import Entailment
    from claimproof.search import Search

    return Checker(Search(load_evidence()), Entailment())


def create_app(checker: Checker | None = None) -> FastAPI:
    checker = checker or build_checker()
    app = FastAPI(title="ClaimProof", version="1.0.0")

    @app.post("/v1/check")
    def check(body: AdIn) -> dict:
        claims = split_claims(body.ad)
        results = [checker.check(c, body.market, date.today()) for c in claims]
        return {"can_run": bool(results) and all(r.can_run for r in results), "claims": [as_dict(r) for r in results]}

    return app
