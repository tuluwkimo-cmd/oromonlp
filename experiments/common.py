"""Features and linear classifiers written with NumPy, so every step can be read."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
RESULTS = ROOT / "experiments" / "results"


def save(name: str, data: dict) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def word_features(text: str) -> list[str]:
    tokens = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", text.lower().replace("\u2019", "'"))
    return tokens + [" ".join(pair) for pair in zip(tokens, tokens[1:])]


def char_features(n_min: int, n_max: int):
    def extract(text: str) -> list[str]:
        padded = " " + " ".join(text.lower().split()) + " "
        return [padded[i:i + n] for n in range(n_min, n_max + 1) for i in range(len(padded) - n + 1)]
    return extract


class TfIdf:
    """Sublinear term frequency, smoothed inverse document frequency, L2-normalised."""

    def __init__(self, extract, max_features: int = 20000, min_df: int = 2):
        self.extract, self.max_features, self.min_df = extract, max_features, min_df

    def fit(self, texts):
        df = Counter()
        for text in texts:
            df.update(set(self.extract(text)))
        kept = [t for t, c in sorted(df.items(), key=lambda kv: (-kv[1], kv[0])) if c >= self.min_df]
        self.vocab = {t: i for i, t in enumerate(kept[: self.max_features])}
        self.idf = np.array([np.log((1 + len(texts)) / (1 + df[t])) + 1 for t in self.vocab], dtype=np.float32)
        return self

    def transform(self, texts):
        matrix = np.zeros((len(texts), len(self.vocab)), dtype=np.float32)
        for row, text in enumerate(texts):
            for term, count in Counter(self.extract(text)).items():
                column = self.vocab.get(term)
                if column is not None:
                    matrix[row, column] = 1 + np.log(count)
        matrix *= self.idf
        norm = np.linalg.norm(matrix, axis=1, keepdims=True)
        return matrix / np.maximum(norm, 1e-12)


class LinearClassifier:
    """loss='logistic' is softmax regression; loss='hinge' is a one-vs-rest linear SVM
    with squared hinge loss. Both are trained with full-batch Adam and L2 regularisation."""

    def __init__(self, loss: str = "logistic", l2: float = 1e-4, epochs: int = 150, lr: float = 0.1):
        self.loss, self.l2, self.epochs, self.lr = loss, l2, epochs, lr

    def fit(self, x, labels):
        self.labels = sorted(set(labels))
        y = np.array([self.labels.index(v) for v in labels])
        onehot = np.eye(len(self.labels), dtype=np.float32)[y]
        params = np.zeros((x.shape[1] + 1, len(self.labels)), dtype=np.float32)
        data = np.hstack([x, np.ones((len(x), 1), dtype=np.float32)])
        mean, var = np.zeros_like(params), np.zeros_like(params)
        for step in range(1, self.epochs + 1):
            scores = data @ params
            if self.loss == "logistic":
                scores -= scores.max(axis=1, keepdims=True)
                probs = np.exp(scores)
                probs /= probs.sum(axis=1, keepdims=True)
                error = probs - onehot
            else:
                sign = 2 * onehot - 1
                error = -2 * sign * np.maximum(0, 1 - sign * scores)
            grad = data.T @ error.astype(np.float32) / len(x)
            grad[:-1] += self.l2 * params[:-1]
            mean = 0.9 * mean + 0.1 * grad
            var = 0.999 * var + 0.001 * grad**2
            params -= self.lr * (mean / (1 - 0.9**step)) / (np.sqrt(var / (1 - 0.999**step)) + 1e-8)
        self.params = params
        return self

    def predict(self, x):
        data = np.hstack([x, np.ones((len(x), 1), dtype=np.float32)])
        return [self.labels[i] for i in (data @ self.params).argmax(axis=1)]
