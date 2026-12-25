"""Slower tests with the real models (about 250 MB, downloaded once)."""

from datetime import date

import pytest

from claimproof.api import build_checker
from claimproof.check import Verdict

pytestmark = pytest.mark.models


@pytest.fixture(scope="module")
def checker():
    return build_checker()


@pytest.mark.parametrize("claim, want", [
    ("Rated 4.6 on Google Play", Verdict.BACKED),
    ("Rated 4.9 stars on Google Play", Verdict.MISMATCH),
    ("Refunds on monthly plans too", Verdict.REVIEW),
    ("Get 50% off your first year this Diwali", Verdict.EXPIRED),
    ("Get rid of back pain for good", Verdict.NO_PROOF),
])
def test_end_to_end(checker, claim, want):
    assert checker.check(claim, "IN", date(2026, 12, 25)).verdict is want
