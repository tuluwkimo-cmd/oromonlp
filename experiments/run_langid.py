"""Identify Afaan Oromoo, Somali, Amharic and English from short snippets.

Amharic uses its own script and is easy; Somali shares the Latin alphabet and is the real test.
Articles, not paragraphs, are split, so no article is in both training and test.
"""
import random

import numpy as np

from common import ROOT, LinearClassifier, TfIdf, char_features, save
from oromonlp import CharNgramNB, dataset
from oromonlp.evaluation import classification_report

SEED = 7
PATHS = {"om": "data/corpus/om_wikipedia.jsonl", "so": "data/external/so_wikipedia.jsonl",
         "am": "data/external/am_wikipedia.jsonl", "en": "data/external/en_wikipedia.jsonl"}
LENGTHS = (10, 20, 40, 80)


def paragraphs(records, limit, rng):
    found = [p.strip() for r in records for p in r["text"].split("\n") if len(p.strip()) >= 80]
    rng.shuffle(found)
    return found[:limit]


def snippet(text, length, rng):
    """A window of about `length` characters that starts and ends at word boundaries."""
    parts = text.split()
    start = rng.randrange(len(parts))
    picked = []
    for word in parts[start:] + parts[:start]:
        picked.append(word)
        if len(" ".join(picked)) >= length:
            break
    return " ".join(picked)


def load():
    rng = random.Random(SEED)
    data = {name: ([], []) for name in ("train", "dev", "test")}
    for label, path in PATHS.items():
        parts = dataset.split(dataset.load_jsonl(ROOT / path), dev=15, test=15)
        for name, limit in (("train", 700), ("dev", 150), ("test", 150)):
            for text in paragraphs(parts[name], limit, rng):
                data[name][0].append(text)
                data[name][1].append(label)
    return data


def main():
    data = load()
    rng = random.Random(SEED + 1)
    cut = {name: {n: [snippet(t, n, rng) for t in data[name][0]] for n in LENGTHS} for name in ("dev", "test")}
    train_x, train_y = data["train"]

    dev_scores = {}
    for n_max in (2, 3, 4):
        model = CharNgramNB(1, n_max).fit(train_x, train_y)
        dev_scores[n_max] = np.mean([classification_report(data["dev"][1], [model.predict(t) for t in cut["dev"][n]])
                                     ["macro_f1"] for n in (10, 20)])
    n_max = max(dev_scores, key=dev_scores.get)
    nb = CharNgramNB(1, n_max).fit(train_x, train_y)
    tfidf = TfIdf(char_features(1, 3), max_features=12000).fit(train_x)
    logistic = LinearClassifier().fit(tfidf.transform(train_x), train_y)

    result = {"seed": SEED, "train_paragraphs": {k: train_y.count(k) for k in PATHS},
              "test_paragraphs": {k: data["test"][1].count(k) for k in PATHS},
              "naive_bayes_max_ngram": n_max, "by_snippet_length": {}}
    for n in LENGTHS:
        texts, gold = cut["test"][n], data["test"][1]
        row = {}
        for name, predicted in (("naive_bayes", [nb.predict(t) for t in texts]),
                                ("logistic_regression", logistic.predict(tfidf.transform(texts)))):
            report = classification_report(gold, predicted)
            row[name] = {k: report[k] for k in ("accuracy", "macro_f1", "labels", "confusion_matrix")}
        result["by_snippet_length"][n] = row
        print(n, {k: round(v["accuracy"], 4) for k, v in row.items()})
    save("langid", result)
    # A small model for the web demo, trained on the training split only.
    small = CharNgramNB(1, n_max).fit(train_x, train_y).prune(2500)
    result["demo_model_accuracy_20_chars"] = classification_report(
        data["test"][1], [small.predict(t) for t in cut["test"][20]])["accuracy"]
    save("langid", result)
    (ROOT / "web" / "data").mkdir(parents=True, exist_ok=True)
    import json
    (ROOT / "web/data/langid.json").write_text(json.dumps(small.to_dict(), ensure_ascii=False,
                                                          separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
