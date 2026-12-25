"""Asks a small language-inference model: does this evidence actually prove this claim?

Search finds text about the same topic. That is not proof: "Refunds on monthly plans too" sits right next to the
refund policy and is still false. The model runs on a CPU, needs no API key, and sends nothing anywhere.
"""

from __future__ import annotations

import re

import numpy as np

MODEL, REVISION = "Xenova/nli-deberta-v3-xsmall", "2a4f614a701367a02d51389039afc998faeda637"
_ENTAILS = 1  # label order: contradiction, entailment, neutral


class Entailment:
    def __init__(self) -> None:
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        def get(name: str) -> str:
            return hf_hub_download(MODEL, name, revision=REVISION)

        self._tok = Tokenizer.from_file(get("tokenizer.json"))
        self._tok.no_padding()
        self._net = ort.InferenceSession(get("onnx/model_quantized.onnx"), providers=["CPUExecutionProvider"])
        self._inputs = {i.name for i in self._net.get_inputs()}
        self._cache: dict[tuple[str, str], float] = {}

    def _one(self, premise: str, claim: str) -> float:
        enc = self._tok.encode(premise, claim)
        feed = {"input_ids": enc.ids, "attention_mask": enc.attention_mask, "token_type_ids": enc.type_ids}
        logits = self._net.run(None, {k: np.array([v], dtype=np.int64) for k, v in feed.items() if k in self._inputs})[0][0]
        p = np.exp(logits - logits.max())
        return float(p[_ENTAILS] / p.sum())

    def proves(self, evidence: str, claim: str) -> float:
        """0 to 1. Tries the whole evidence and each sentence, because one sentence is often the proof."""
        key = (evidence, claim)
        if key not in self._cache:
            if len(self._cache) >= 5_000:
                self._cache.clear()
            parts = {evidence, *re.split(r"(?<=[.!?])\s+", evidence)}
            self._cache[key] = max(self._one(p, claim) for p in parts)
        return self._cache[key]
