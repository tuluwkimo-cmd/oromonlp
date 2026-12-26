"""Character n-gram Naive Bayes language identifier, in plain Python."""
from __future__ import annotations

import math
import re
from collections import Counter


def ngrams(text: str, n_min: int, n_max: int):
    padded = " " + " ".join(re.sub(r"[\d_]+|[^\w' ]+", " ", text.lower()).split()) + " "
    for n in range(n_min, n_max + 1):
        for i in range(len(padded) - n + 1):
            yield padded[i:i + n]


class CharNgramNB:
    def __init__(self, n_min: int = 1, n_max: int = 3, alpha: float = 0.5):
        self.n_min, self.n_max, self.alpha = n_min, n_max, alpha
        self.counts: dict[str, Counter] = {}
        self.totals: dict[str, int] = {}
        self.vocab_size = 0

    def fit(self, texts: list[str], labels: list[str]) -> "CharNgramNB":
        if len(texts) != len(labels) or not texts:
            raise ValueError("texts and labels must be non-empty and the same length")
        for text, label in zip(texts, labels):
            self.counts.setdefault(label, Counter()).update(ngrams(text, self.n_min, self.n_max))
        self._finish()
        return self

    def _finish(self) -> None:
        self.totals = {label: sum(c.values()) for label, c in self.counts.items()}
        self.vocab_size = len(set().union(*self.counts.values()))

    def prune(self, keep: int) -> "CharNgramNB":
        """Keep only the most frequent n-grams of each language (smaller model)."""
        self.counts = {k: Counter(dict(c.most_common(keep))) for k, c in self.counts.items()}
        self._finish()
        return self

    def probabilities(self, text: str) -> dict[str, float]:
        """Probabilities per label, averaged per n-gram so they are not all 0 or 1."""
        grams = list(ngrams(text, self.n_min, self.n_max))
        if not any(ch.isalpha() for ch in text):
            return {}
        scores = {}
        for label, counts in self.counts.items():
            denominator = self.totals[label] + self.alpha * self.vocab_size
            scores[label] = sum(math.log((counts.get(g, 0) + self.alpha) / denominator) for g in grams)
        scale = max(1.0, len(grams) / 20)
        top = max(scores.values())
        exp = {k: math.exp((v - top) / scale) for k, v in scores.items()}
        total = sum(exp.values())
        return {k: v / total for k, v in exp.items()}

    def predict(self, text: str) -> str:
        probs = self.probabilities(text)
        return max(probs, key=probs.get) if probs else "unknown"

    def to_dict(self) -> dict:
        return {"n_min": self.n_min, "n_max": self.n_max, "alpha": self.alpha,
                "counts": {k: dict(v) for k, v in self.counts.items()}}

    @classmethod
    def from_dict(cls, data: dict) -> "CharNgramNB":
        model = cls(data["n_min"], data["n_max"], data["alpha"])
        model.counts = {k: Counter(v) for k, v in data["counts"].items()}
        model._finish()
        return model
