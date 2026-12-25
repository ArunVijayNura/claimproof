"""Fast tests: a stub search and a stub proof model, so only the decision logic is under test."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from claimproof.api import create_app
from claimproof.check import Checker, Verdict, is_slogan, numbers, split_claims
from claimproof.evidence import Evidence, load_evidence

TODAY = date(2026, 12, 25)
TRIAL = Evidence(id="T", title="Trial", text="Plus has a 14-day free trial.")
PRICE_US = Evidence(id="P", title="Price", text="Plus costs $7.99 a month.", markets=["US"])
OFFER = Evidence(id="O", title="Offer", text="50% off the first year.", until=date(2026, 11, 15))
PAIN = Evidence(id="M", title="Medical", text="It does not treat back pain.")


class Stub:
    def __init__(self, *hits, proof=1.0):
        self.hits, self.proof = list(hits), proof

    def ranked(self, _):
        return self.hits

    def proves(self, *_):
        return self.proof


def verdict(claim, *hits, market="IN", proof=1.0):
    s = Stub(*hits, proof=proof)
    return Checker(s, s).check(claim, market, TODAY)


def test_backed_claim_carries_its_receipt():
    r = verdict("Try Plus free for 14 days", (TRIAL, 5.0))
    assert r.verdict is Verdict.BACKED and r.can_run and r.evidence.id == "T"


@pytest.mark.parametrize("claim, hits, market, want", [
    ("Get a 30-day free trial", [(TRIAL, 5.0)], "IN", Verdict.MISMATCH),
    ("Just $7.99 a month", [(PRICE_US, 5.0)], "IN", Verdict.WRONG_MARKET),
    ("Just $7.99 a month", [(PRICE_US, 5.0)], "US", Verdict.BACKED),
    ("50% off your first year", [(OFFER, 5.0)], "IN", Verdict.EXPIRED),
    ("Fixes back pain", [(PAIN, 5.0)], "IN", Verdict.NO_PROOF),
    ("Live classes each evening", [(TRIAL, -9.0)], "IN", Verdict.NO_PROOF),
    ("Live classes each evening", [], "IN", Verdict.NO_PROOF),
])
def test_verdicts(claim, hits, market, want):
    r = verdict(claim, *hits, market=market)
    assert r.verdict is want and r.can_run is (want is Verdict.BACKED)


def test_doubtful_proof_goes_to_a_person_and_cannot_run():
    r = verdict("A trial on every plan", (TRIAL, 5.0), proof=0.2)
    assert r.verdict is Verdict.REVIEW and not r.can_run


def test_an_offer_works_on_its_last_day_only():
    assert not OFFER.expired(date(2026, 11, 15)) and OFFER.expired(date(2026, 11, 16))


@pytest.mark.parametrize("claim, slogan", [
    ("Start your first run today", True), ("Try the best app", False), ("Start losing weight", False), ("Join 5 friends", False),
])
def test_slogans_skip_the_check_only_when_harmless(claim, slogan):
    assert is_slogan(claim) is slogan


def test_numbers_are_normalised():
    assert numbers("₹1,999 for a 5K, half-price, in two taps") == {"1999", "5", "50", "2"}


def test_split_keeps_decimals():
    assert split_claims("Rated 4.6 on Google Play. Cancel anytime!") == ["Rated 4.6 on Google Play", "Cancel anytime"]


def test_library_is_valid():
    items = load_evidence()
    assert len(items) == 32 and all(e.text.endswith(".") for e in items)


def test_api_blocks_an_ad_with_one_bad_claim():
    s = Stub((TRIAL, 5.0))
    r = TestClient(create_app(Checker(s, s))).post("/v1/check", json={"ad": "Try Plus free for 14 days. Get a 30-day free trial."}).json()
    assert [c["can_run"] for c in r["claims"]] == [True, False] and r["can_run"] is False
