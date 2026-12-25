"""Hybrid search: exact words (BM25) + meaning (embeddings), merged by rank, then re-scored by a cross-encoder."""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

from claimproof.evidence import Evidence

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
_STOP = set("a an and are as at be by for from get in is it of on or that the this to with you your".split())


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z]+|\d+(?:[.,]\d+)*", text.lower().replace(",", ""))
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in _STOP]


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.docs = [Counter(tokens(d)) for d in docs]
        self.len = [sum(d.values()) for d in self.docs]
        self.avg, self.k1, self.b = sum(self.len) / len(docs), k1, b
        df = Counter(w for d in self.docs for w in d)
        self.idf = {w: math.log(1 + (len(docs) - n + 0.5) / (n + 0.5)) for w, n in df.items()}

    def scores(self, query: str) -> np.ndarray:
        out = []
        for d, n in zip(self.docs, self.len, strict=True):
            norm = self.k1 * (1 - self.b + self.b * n / self.avg)
            out.append(sum(self.idf[w] * d[w] * (self.k1 + 1) / (d[w] + norm) for w in set(tokens(query)) if w in d))
        return np.array(out)


class Search:
    def __init__(self, items: list[Evidence]):
        from fastembed import TextEmbedding
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        self.items = items
        self.texts = [f"{e.title}. {e.text}" for e in items]
        self.bm25 = BM25(self.texts)
        self._embed, self._rerank = TextEmbedding(EMBED_MODEL), TextCrossEncoder(RERANK_MODEL)
        self._cache: dict[str, list[tuple[Evidence, float]]] = {}
        self.matrix = np.array(list(self._embed.embed(self.texts)))

    def words(self, query: str) -> list[int]:
        s = self.bm25.scores(query)
        return [int(i) for i in np.argsort(-s, kind="stable") if s[i] > 0]

    def meaning(self, query: str) -> list[int]:
        q = next(iter(self._embed.query_embed(query)))
        return [int(i) for i in np.argsort(-(self.matrix @ q), kind="stable")]

    def hybrid(self, query: str, k: int = 60) -> list[int]:
        """Reciprocal rank fusion: an item high on either list does well, with no score scales to reconcile."""
        score: Counter[int] = Counter()
        for ranking in (self.words(query)[:20], self.meaning(query)[:20]):
            for rank, i in enumerate(ranking):
                score[i] += 1 / (k + rank + 1)
        return [i for i, _ in score.most_common()]

    def ranked(self, query: str, pool: int = 8) -> list[tuple[Evidence, float]]:
        """Best evidence first, with the cross-encoder's score. Cached: ad variants repeat the same claims a lot."""
        if query not in self._cache:
            if len(self._cache) >= 5_000:
                self._cache.clear()
            ids = self.hybrid(query)[:pool]
            scores = self._rerank.rerank(query, [self.texts[i] for i in ids])
            self._cache[query] = sorted(((self.items[i], float(s)) for i, s in zip(ids, scores, strict=True)), key=lambda x: -x[1])
        return self._cache[query]
