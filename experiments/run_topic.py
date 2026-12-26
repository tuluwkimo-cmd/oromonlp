"""Topic classification of Afaan Oromoo news (MasakhaNEWS, CC BY-NC 4.0).

The data is not redistributed here. Run scripts/get_masakhanews.py first.
Settings are chosen on the dev split; the test split is used once per model.
"""
import csv
import sys
from collections import Counter

import numpy as np

from common import ROOT, LinearClassifier, TfIdf, char_features, save, word_features
from oromonlp.evaluation import classification_report

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


def read(split):
    path = ROOT / "data/external/masakhanews" / f"{split}.tsv"
    with path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    return [f"{r.get('headline', '')}. {r['text']}" for r in rows], [r["category"] for r in rows], rows


class NaiveBayes:
    def __init__(self, alpha):
        self.alpha = alpha

    def fit(self, x, labels):
        self.labels = sorted(set(labels))
        y = np.array(labels)
        self.prior = np.log(np.array([(y == k).mean() for k in self.labels]))
        counts = np.array([x[y == k].sum(axis=0) + self.alpha for k in self.labels])
        self.logp = np.log(counts / counts.sum(axis=1, keepdims=True))
        return self

    def predict(self, x):
        return [self.labels[i] for i in (x @ self.logp.T + self.prior).argmax(axis=1)]


class Counts(TfIdf):
    def transform(self, texts):
        matrix = np.zeros((len(texts), len(self.vocab)), dtype=np.float32)
        for row, text in enumerate(texts):
            for term, count in Counter(self.extract(text)).items():
                if term in self.vocab:
                    matrix[row, self.vocab[term]] = count
        return matrix


def bootstrap(gold, predicted, rounds=2000):
    hit = np.array([g == p for g, p in zip(gold, predicted)])
    rng = np.random.default_rng(0)
    means = hit[rng.integers(0, len(hit), (rounds, len(hit)))].mean(axis=1)
    return [round(float(v), 4) for v in np.percentile(means, [2.5, 97.5])]


class Joined:
    def __init__(self, *parts):
        self.parts = parts

    def fit(self, texts):
        for part in self.parts:
            part.fit(texts)
        return self

    def transform(self, texts):
        return np.hstack([p.transform(texts) for p in self.parts]) / np.sqrt(len(self.parts))


def main():
    train_x, train_y, train_rows = read("train")
    dev_x, dev_y, dev_rows = read("dev")
    test_x, test_y, test_rows = read("test")

    leakage = {}
    for name, rows in (("dev", dev_rows), ("test", test_rows)):
        for key in ("text", "url"):
            seen = {r.get(key) for r in train_rows if r.get(key)}
            leakage[f"{name}_rows_with_a_{key}_also_in_train"] = sum(r.get(key) in seen for r in rows)

    candidates = {
        "naive_bayes_words": (lambda: Counts(word_features, 20000),
                              [lambda a=a: NaiveBayes(a) for a in (0.01, 0.1, 0.5, 1.0)]),
        "logistic_regression_word_tfidf": (lambda: TfIdf(word_features, 20000),
                                           [lambda l=l: LinearClassifier("logistic", l) for l in (1e-5, 1e-4, 1e-3)]),
        "logistic_regression_char_tfidf": (lambda: TfIdf(char_features(2, 5), 30000),
                                           [lambda l=l: LinearClassifier("logistic", l) for l in (1e-5, 1e-4, 1e-3)]),
        "linear_svm_word_and_char_tfidf": (lambda: Joined(TfIdf(word_features, 20000), TfIdf(char_features(2, 5), 30000)),
                                           [lambda l=l: LinearClassifier("hinge", l, lr=0.02) for l in (1e-5, 1e-4, 1e-3)]),
    }

    result = {"dataset": "MasakhaNEWS (orm)", "license": "CC BY-NC 4.0",
              "sizes": {"train": len(train_y), "dev": len(dev_y), "test": len(test_y)},
              "class_counts": {"train": Counter(train_y), "dev": Counter(dev_y), "test": Counter(test_y)},
              "leakage_check": leakage, "models": {}}

    majority = [Counter(train_y).most_common(1)[0][0]] * len(test_y)
    predictions = {"majority_class": (majority, None)}
    for name, (make_features, models) in candidates.items():
        features = make_features().fit(train_x)
        xtr, xdev, xte = (features.transform(t) for t in (train_x, dev_x, test_x))
        fitted = [build().fit(xtr, train_y) for build in models]
        scores = [classification_report(dev_y, m.predict(xdev))["macro_f1"] for m in fitted]
        best = int(np.argmax(scores))
        predictions[name] = (fitted[best].predict(xte), round(scores[best], 4))

    for name, (predicted, dev_f1) in predictions.items():
        report = classification_report(test_y, predicted)
        report["dev_macro_f1"] = dev_f1
        report["accuracy_95_ci"] = bootstrap(test_y, predicted)
        result["models"][name] = report
        print(name, round(report["accuracy"], 4), round(report["macro_f1"], 4))
    save("topic", result)
    print(leakage, result["sizes"])


if __name__ == "__main__":
    main()
