"""Turns search results into a verdict. Search finds the evidence; plain, readable rules decide."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Protocol

from claimproof.evidence import Evidence


class Verdict(str, Enum):
    BACKED = "backed"
    REVIEW = "needs_person"  # related evidence exists, but it may not prove this exact wording
    MISMATCH = "mismatch"  # evidence exists, but the number or promise is different
    WRONG_MARKET = "wrong_market"
    EXPIRED = "expired"
    NO_PROOF = "no_proof"
    NO_CLAIM = "no_claim"  # a slogan or call to action; nothing to prove


@dataclass(frozen=True)
class Result:
    claim: str
    verdict: Verdict
    reason: str
    evidence: Evidence | None = None
    score: float | None = None
    proof: float | None = None  # 0 to 1: how strongly the evidence proves the claim

    @property
    def can_run(self) -> bool:
        return self.verdict in (Verdict.BACKED, Verdict.NO_CLAIM)


class Ranker(Protocol):
    def ranked(self, query: str) -> list[tuple[Evidence, float]]: ...


class Prover(Protocol):
    def proves(self, evidence: str, claim: str) -> float: ...


_WORD_NUMBERS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}
_STRONG = re.compile(r"\b(best|number (?:1|one)|no\.? ?1|guarantee\w*|proven|cure\w*|forever|instant\w*|always|safest|fastest|"
                     r"only app|doctors?|everything|free)\b|#1", re.I)
_HEALTH = re.compile(r"\b(pain|diabet\w*|anxi\w*|depress\w*|cure\w*|heal\w*|treat\w*|reverse|weight|fat|kg|calories|pregnan\w*|"
                     r"sleep\w*|disease|doctors?)\b", re.I)
_SLOGAN = re.compile(r"^(start|try|join|download|make|get (?:moving|started|going)|your (?:morning|day|year|goals?)|ready|let's|it's time|"
                     r"move|feel|meet)\b", re.I)
_NEGATIVE = re.compile(r"\b(not|no|cannot|without|never)\b", re.I)


def numbers(text: str) -> set[str]:
    text = re.sub(r"\b5k\b", "5 km", text.lower())
    text = re.sub(r"\bhalf[- ]price\b", "50%", text)
    found = {n.replace(",", "") for n in re.findall(r"\d+(?:,\d{2,3})*(?:\.\d+)?", text)}
    return found | {_WORD_NUMBERS[w] for w in re.findall(r"[a-z]+", text) if w in _WORD_NUMBERS and w not in ("one", "zero")}


def is_slogan(claim: str) -> bool:
    return bool(_SLOGAN.search(claim)) and not numbers(claim) and not _STRONG.search(claim) and not _HEALTH.search(claim)


def split_claims(ad: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+|\s*[•|]\s*", ad)
    return [p.strip(" .!") for p in parts if p.strip(" .!")]


def disagreement(claim: str, ev: Evidence) -> str | None:
    """Why this evidence does not support the claim as written, or None if it does."""
    extra = numbers(claim) - numbers(f"{ev.title} {ev.text}")
    if extra:
        return f"The evidence does not say {', '.join(sorted(extra))}"
    for word in {m.group(0).lower() for m in _STRONG.finditer(claim)}:
        if word not in ev.text.lower():
            return f"“{word}” is not in the evidence"
    return None


class Checker:
    def __init__(self, search: Ranker, prover: Prover | None = None, min_score: float = -0.5, min_proof: float = 0.6):
        self.search, self.prover, self.min_score, self.min_proof = search, prover, min_score, min_proof

    def check(self, claim: str, market: str, today: date) -> Result:
        if is_slogan(claim):
            return Result(claim, Verdict.NO_CLAIM, "A slogan or call to action, with nothing to prove")
        hits = [(e, s) for e, s in self.search.ranked(claim) if s >= self.min_score]
        if not hits:
            return Result(claim, Verdict.NO_PROOF, "No approved evidence covers this claim")
        top, score = hits[0]
        if _HEALTH.search(claim) and _NEGATIVE.search(top.text):
            return Result(claim, Verdict.NO_PROOF, "Approved evidence says this must not be claimed", top, score)
        for ev, s in hits:  # a usable, agreeing source wins even if it isn't ranked first
            if ev.usable(market, today) and disagreement(claim, ev) is None and s >= score - 3:
                proof = self.prover.proves(ev.text, claim) if self.prover else None
                if proof is not None and proof < self.min_proof:
                    return Result(claim, Verdict.REVIEW, "Related evidence found, but it may not prove this exact wording", ev, s, proof)
                return Result(claim, Verdict.BACKED, "Approved evidence proves this", ev, s, proof)
        if (why := disagreement(claim, top)) is not None:
            return Result(claim, Verdict.MISMATCH, why, top, score)
        if top.expired(today):
            return Result(claim, Verdict.EXPIRED, f"This evidence ended on {top.until:%d %b %Y}", top, score)
        return Result(claim, Verdict.WRONG_MARKET, f"Only approved for {', '.join(top.markets)}", top, score)

    def check_ad(self, ad: str, market: str, today: date) -> list[Result]:
        return [self.check(c, market, today) for c in split_claims(ad)]
