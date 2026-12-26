"""Does context help? Frequency rule, context rule and both, on held-out articles.

Settings are chosen on development articles. To compare fairly, every system must keep its
false-alarm rate on the development words at or below that of the frequency rule.
Errors are synthetic (see run_spelling.py).
"""
import random
from collections import Counter

import numpy as np

from common import ROOT, save
from oromonlp import LengthChecker, dataset, words
from oromonlp.context import BigramModel, ContextChecker, compact, sentence_words
from run_spelling import SEED, corrupt
from run_topic import read

SAMPLE = 6000


def triples(documents):
    """(document number, previous, word, following) for every lower-case word of 4+ letters."""
    found = []
    for number, text in enumerate(documents):
        lower = {w for w in text.split() if w[:1].islower()}
        lower = {w for chunk in lower for w in words(chunk)}
        for sentence in sentence_words(text):
            for prev, word, nxt in zip(sentence, sentence[1:], sentence[2:]):
                if len(word) >= 4 and word in lower:
                    found.append((number, prev, word, nxt))
    return found


def cases(documents, sample=SAMPLE):
    rng = random.Random(SEED)
    pool = triples(documents)
    rng.shuffle(pool)
    out = []
    for number, prev, word, nxt in pool[:sample]:
        bad = corrupt(word, rng)
        if bad:
            out.append((number, prev, word, nxt, bad[0], bad[1]))
    return out


def position(word, bad):
    """Where the error is (end of word or inside) and whether it hit a vowel or a consonant."""
    i = next((k for k in range(min(len(word), len(bad))) if word[k] != bad[k]), min(len(word), len(bad)))
    letter = (word if len(word) > len(bad) else bad)[min(i, max(len(word), len(bad)) - 1)]
    end = i >= min(len(word), len(bad))
    return ("final " if end else "inside ") + ("vowel" if letter in "aeiou" else "consonant")


class Scored:
    """Pre-computes, per case, what each rule says, so thresholds can be searched quickly."""

    def __init__(self, items, frequency, context):
        self.items = items
        self.bad, self.good = [], []
        for _, prev, word, nxt, _, bad in items:
            for store, written in ((self.bad, bad), (self.good, word)):
                by_frequency = frequency.check(written)
                gain, finding = context.best(written, prev, nxt)
                store.append((by_frequency.status == "likely_error",
                              by_frequency.alternatives[0][0] if by_frequency.alternatives else None,
                              gain, finding.alternatives[0][0] if finding.alternatives else None))

    def run(self, system, margin):
        def decide(row):
            freq, freq_top, gain, ctx_top = row
            ctx = gain > margin
            if system == "frequency":
                return freq, freq_top
            if system == "context":
                return ctx, ctx_top
            return freq or ctx, ctx_top
        flagged = [decide(r) for r in self.bad]
        false = [decide(r)[0] for r in self.good]
        hit = np.array([f for f, _ in flagged])
        right = np.array([f and top == item[2] for (f, top), item in zip(flagged, self.items)])
        return hit, right, np.array(false)


def metrics(hit, right, false, subset=None):
    if subset is not None:
        hit, right = hit[subset], right[subset]
    recall, alarms = hit.mean(), false.mean()
    precision = recall / (recall + alarms) if recall + alarms else 0.0
    return {"detection_recall": round(float(recall), 4), "false_alarm_rate": round(float(alarms), 4),
            "f1": round(float(2 * precision * recall / (precision + recall)), 4) if recall else 0.0,
            "correct_suggestion_rate": round(float(right.mean()), 4)}


def interval(values_a, values_b, documents, rounds=2000):
    """95% bootstrap interval of the difference a - b, resampling whole articles."""
    groups = {}
    for a, b, d in zip(values_a, values_b, documents):
        total = groups.setdefault(d, [0.0, 0.0])
        total[0] += float(a) - float(b)
        total[1] += 1
    sums = np.array(list(groups.values()))
    rng = np.random.default_rng(0)
    pick = rng.integers(0, len(sums), (rounds, len(sums)))
    means = sums[pick, 0].sum(axis=1) / sums[pick, 1].sum(axis=1)
    return [round(float(v), 4) for v in np.percentile(means, [2.5, 97.5])]


def lexicon(texts):
    return Counter(w for t in texts for w in words(t))


def build(train_texts, mu):
    frequency = LengthChecker(lexicon(train_texts), max_rare=5, min_count=2, ratio=1)
    return frequency, ContextChecker(frequency, BigramModel.train(train_texts, mu))


def main():
    parts = dataset.split(dataset.load_jsonl(ROOT / "data/corpus/om_wikipedia.jsonl"))
    train = [r["text"] for r in parts["train"]]
    dev_cases, test_cases = cases([r["text"] for r in parts["dev"]]), cases([r["text"] for r in parts["test"]])

    best = None
    margins = [x / 2 for x in range(0, 21)]
    frequency_only = None
    dev = {}
    for mu in (10.0, 50.0, 200.0, 1000.0, 5000.0):
        frequency, context = build(train, mu)
        scored = Scored(dev_cases, frequency, context)
        frequency_only = metrics(*scored.run("frequency", 0))
        budget = frequency_only["false_alarm_rate"]
        for system in ("context", "combined"):
            limit = budget if system == "context" else budget + 0.01
            for margin in margins:
                result = metrics(*scored.run(system, margin))
                if result["false_alarm_rate"] <= limit:
                    key = (system, result["detection_recall"])
                    best = best or {}
                    if system not in best or key[1] > best[system][0]:
                        best[system] = (key[1], mu, margin)
                        dev[system] = result

    result = {"seed": SEED, "cases": len(test_cases), "dev_cases": len(dev_cases),
              "rule": "context must not exceed the frequency rule's dev false alarms; combined may add 1 point; "
              "the main system is the best one that adds no dev false alarms",
              "chosen_on_dev": {k: {"mu": v[1], "margin": v[2], "dev": dev[k]} for k, v in best.items()},
              "dev_frequency": frequency_only, "systems": {}}
    # A writing tool should not add false alarms, so only systems within the frequency rule's dev rate qualify.
    primary = max((k for k in dev if dev[k]["false_alarm_rate"] <= frequency_only["false_alarm_rate"]),
                  key=lambda k: dev[k]["detection_recall"])
    result["primary_system"] = primary

    frequency, context = build(train, best[primary][1])
    attested = {w for w, c in frequency.counts.items() if c >= 2}
    real = np.array([c[5] in attested for c in test_cases])
    documents = [c[0] for c in test_cases]
    outputs = {}
    for system in ("frequency", "context", "combined"):
        mu, margin = (best[system][1], best[system][2]) if system != "frequency" else (best[primary][1], 0)
        f, c = build(train, mu)
        outputs[system] = Scored(test_cases, f, c).run(system, margin)
        hit, right, false = outputs[system]
        result["systems"][system] = {"all": metrics(hit, right, false),
                                     "real_word_errors": metrics(hit, right, false, real),
                                     "non_word_errors": metrics(hit, right, false, ~real)}
        print(system, result["systems"][system]["all"], "real:", result["systems"][system]["real_word_errors"], flush=True)
    result["real_word_error_share"] = round(float(real.mean()), 4)
    result["primary_minus_frequency_95ci"] = {
        "detection_recall": interval(outputs[primary][0], outputs["frequency"][0], documents),
        "false_alarm_rate": interval(outputs[primary][2], outputs["frequency"][2], documents),
        "correct_suggestion_rate": interval(outputs[primary][1], outputs["frequency"][1], documents)}

    kinds = [f"{c[4]} {position(c[2], c[5])}" for c in test_cases]
    result["by_error_type"] = {}
    for kind in sorted(set(kinds)):
        subset = np.array([k == kind for k in kinds])
        result["by_error_type"][kind] = {
            "cases": int(subset.sum()),
            **{s: round(float(outputs[s][0][subset].mean()), 4) for s in outputs}}

    # Are results inflated by sentences that also occur in the training articles?
    seen = {" ".join(x) for t in train for x in sentence_words(t)}
    held = {}
    for number, record in enumerate(parts["test"]):
        for x in sentence_words(record["text"]):
            joined = f" {' '.join(x)} "
            held.setdefault(number, []).append((joined, " ".join(x) in seen))
    repeated = np.array([any(f" {c[1]} {c[2]} {c[3]} " in j and old for j, old in held[c[0]]) for c in test_cases])
    result["test_cases_from_sentences_also_in_training"] = int(repeated.sum())
    result["without_those_cases"] = {s: metrics(*outputs[s], ~repeated) for s in outputs}

    mu, margin = best[primary][1], best[primary][2]
    news = cases(read("test")[0])
    f, c = build(train, mu)
    scored = Scored(news, f, c)
    result["news_domain"] = {"cases": len(news), "source": "MasakhaNEWS test articles; word list and model from Wikipedia",
                             **{s: metrics(*scored.run(s, margin)) for s in ("frequency", primary)}}

    full = BigramModel.train(train, mu)
    small_words, small_pairs = compact(frequency_counts := lexicon(train), full.bigrams)
    unigrams = {**small_words, "<s>": full.unigrams["<s>"], "</s>": full.unigrams["</s>"]}
    small = LengthChecker(small_words, max_rare=5, min_count=2, ratio=1)
    small_context = ContextChecker(small, BigramModel(unigrams, small_pairs, mu), margin=margin,
                                   use_frequency_rule=False)
    result["demo_model"] = {"word_pairs": len(small_pairs), "word_pairs_full": len(full.bigrams),
                            **metrics(*Scored(test_cases, small, small_context).run(primary, margin))}
    print("demo", result["demo_model"], flush=True)

    order = list(range(len(train)))
    random.Random(SEED).shuffle(order)
    result["learning_curve"] = []
    for share in (0.1, 0.25, 0.5, 0.75, 1.0):
        texts = [train[i] for i in order[: int(len(train) * share)]]
        f, c = build(texts, mu)
        scored = Scored(test_cases, f, c)
        result["learning_curve"].append({"share": share, "running_words": sum(f.counts.values()),
                                         "frequency": metrics(*scored.run("frequency", 0)),
                                         primary: metrics(*scored.run(primary, margin))})
        print("curve", share, result["learning_curve"][-1][primary], flush=True)
    save("context", result)
    print(primary, result["chosen_on_dev"], result["primary_minus_frequency_95ci"])
    print("repeated", result["test_cases_from_sentences_also_in_training"], result["without_those_cases"])
    print(result["by_error_type"])
    print(result["news_domain"])


if __name__ == "__main__":
    main()
