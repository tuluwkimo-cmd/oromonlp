"""Length-contrast checker against an edit-distance-1 baseline.

Errors are SYNTHETIC: one vowel or consonant is wrongly shortened or lengthened in a
word taken from held-out articles. They are not errors made by real writers, and the
held-out words are assumed correct although Wikipedia contains mistakes too.
"""
import random
from collections import Counter

from common import ROOT, save
from oromonlp import LengthChecker, dataset, skeleton, tokenize

VOWELS_AND_CONSONANTS = set("abcdefghijklmnopqrstuvwxyz")
SEED, SAMPLE = 13, 4000


class EditDistanceChecker(LengthChecker):
    """Baseline: same decision rule, but candidates are all words one edit away."""

    def check(self, word):
        count = self.counts.get(word, 0)
        letters = "abcdefghijklmnopqrstuvwxyz'"
        splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
        edits = {a + b[1:] for a, b in splits if b}
        edits |= {a + b[1] + b[0] + b[2:] for a, b in splits if len(b) > 1}
        edits |= {a + c + b[1:] for a, b in splits if b for c in letters}
        edits |= {a + c + b for a, b in splits for c in letters}
        edits.discard(word)
        found = sorted(((w, self.counts[w]) for w in edits if self.counts.get(w, 0) >= self.min_count),
                       key=lambda item: (-item[1], item[0]))[:4]
        flagged = bool(found) and count <= self.max_rare and found[0][1] >= self.ratio * max(count, 1)
        return type("F", (), {"status": "likely_error" if flagged else "ok", "alternatives": found})()


def lower_words(records):
    """Lower-case words only, which leaves out most names."""
    return [t.text for r in records for t in tokenize(r["text"]) if t.kind == "word" and t.text.islower()]


def corrupt(word, rng):
    options = []
    for i, ch in enumerate(word):
        if ch not in VOWELS_AND_CONSONANTS:
            continue
        if i + 1 < len(word) and word[i + 1] == ch:
            options.append(("shortened", word[:i] + word[i + 1:]))
        elif (i == 0 or word[i - 1] != ch) and ch != "h":
            if i > 0:
                options.append(("lengthened", word[:i] + ch + word[i:]))
    if not options:
        return None
    kind = rng.choice(sorted({k for k, _ in options}))
    return kind, rng.choice([w for k, w in options if k == kind])


def make_cases(records):
    rng = random.Random(SEED)
    pool = [w for w in lower_words(records) if len(w) >= 4]
    rng.shuffle(pool)
    cases = []
    for word in pool[:SAMPLE]:
        bad = corrupt(word, rng)
        if bad:
            cases.append((word, bad[0], bad[1]))
    return cases


def evaluate(checker, cases):
    cache = {}
    def check(w):
        if w not in cache:
            cache[w] = checker.check(w)
        return cache[w]
    caught = fixed = false_alarm = 0
    by_kind = Counter()
    for word, kind, bad in cases:
        finding = check(bad)
        if finding.status == "likely_error":
            caught += 1
            by_kind[kind] += 1
            fixed += finding.alternatives[0][0] == word
        false_alarm += check(word).status == "likely_error"
    n = len(cases)
    precision = caught / (caught + false_alarm) if caught + false_alarm else 0.0
    recall = caught / n
    return {"cases": n, "detection_recall": round(recall, 4), "false_alarm_rate": round(false_alarm / n, 4),
            "precision_on_balanced_set": round(precision, 4),
            "f1": round(2 * precision * recall / (precision + recall), 4) if caught else 0.0,
            "correct_suggestion_rate": round(fixed / n, 4),
            "suggestion_accuracy_when_flagged": round(fixed / caught, 4) if caught else 0.0,
            "recall_by_error": {k: round(by_kind[k] / sum(c[1] == k for c in cases), 4)
                                for k in ("shortened", "lengthened")}}


def main():
    parts = dataset.split(dataset.load_jsonl(ROOT / "data/corpus/om_wikipedia.jsonl"))
    lexicon = Counter(w.lower().replace("\u2019", "'")
                      for r in parts["train"] for w in (t.text for t in tokenize(r["text"]) if t.kind == "word"))
    dev, test = make_cases(parts["dev"]), make_cases(parts["test"])
    result = {"seed": SEED, "articles": {k: len(v) for k, v in parts.items()},
              "lexicon_words": len(lexicon), "lexicon_running_words": sum(lexicon.values()), "systems": {}}
    for name, cls in (("length_contrast", LengthChecker), ("edit_distance_1", EditDistanceChecker)):
        grid = [(r, m, q) for r in (0, 1, 2, 5) for m in (2, 3, 5) for q in (1, 3, 10)]
        scored = [(evaluate(cls(lexicon, max_rare=r, min_count=m, ratio=q), dev)["f1"], r, m, q)
                  for r, m, q in grid]
        _, r, m, q = max(scored, key=lambda s: s[0])
        result["systems"][name] = {"chosen_on_dev": {"max_rare": r, "min_count": m, "ratio": q},
                                   "test": evaluate(cls(lexicon, max_rare=r, min_count=m, ratio=q), test)}
        print(name, result["systems"][name], flush=True)

    forms = {}
    for word, count in lexicon.items():
        if count >= 3:
            forms.setdefault(skeleton(word), []).append((word, count))
    groups = [sorted(g, key=lambda x: -x[1]) for g in forms.values() if len(g) > 1]
    ambiguous = {w for g in groups for w, _ in g}
    held_out = lower_words(parts["test"])
    attested = {w for w, c in lexicon.items() if c >= 3}
    result["ambiguity"] = {
        "words_seen_3_or_more_times": len(attested), "groups_differing_only_in_length": len(groups),
        "percent_of_those_words_with_a_length_twin": round(100 * len(ambiguous) / len(attested), 2),
        "percent_of_test_running_words_with_a_length_twin":
            round(100 * sum(w in ambiguous for w in held_out) / len(held_out), 2),
        "examples": [g[:3] for g in sorted(groups, key=lambda g: -g[1][1])[:40]],
    }
    result["percent_of_injected_errors_that_are_attested_words"] = round(
        100 * sum(bad in attested for _, _, bad in test) / len(test), 2)
    save("spelling", result)
    print(result["ambiguity"], result["percent_of_injected_errors_that_are_attested_words"])


if __name__ == "__main__":
    main()
