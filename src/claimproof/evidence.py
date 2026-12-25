"""The evidence library: approved facts with an owner-set expiry date and the markets they apply to."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from pydantic import BaseModel

DATA = Path(__file__).resolve().parents[2] / "data"


class Evidence(BaseModel):
    id: str
    title: str
    text: str
    markets: list[str] = []
    until: date | None = None

    def usable(self, market: str, today: date) -> bool:
        return not self.wrong_market(market) and not self.expired(today)

    def wrong_market(self, market: str) -> bool:
        return bool(self.markets) and market not in self.markets

    def expired(self, today: date) -> bool:
        return self.until is not None and today > self.until


def load_evidence(path: Path | None = None) -> list[Evidence]:
    items = [Evidence.model_validate(r) for r in yaml.safe_load((path or DATA / "evidence.yaml").read_text())]
    if len({e.id for e in items}) != len(items):
        raise ValueError("evidence ids must be unique")
    return items
