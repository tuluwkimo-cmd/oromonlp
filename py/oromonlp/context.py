"""Use the neighbouring words to choose between words that differ only in letter length.

A bigram model with Dirichlet smoothing scores each form in its context:
    score(w) = log P(w | previous) + log P(next | w)
A form is suggested when it beats the written word by more than `margin`.
"""
from __future__ import annotations

import math
from collections import Counter

from .preprocessing import clean
from .spelling import Finding, LengthChecker, skeleton
from .tokenization import sentences, tokenize, words

START, END = "<s>", "</s>"


def sentence_words(text: str) -> list[list[str]]:
    """Lower-cased words of each sentence, with start and end markers."""
    return [[START, *found, END] for found in (words(s) for s in sentences(clean(text))) if found]


class BigramModel:
    def __init__(self, unigrams: dict, bigrams: dict, mu: float = 20.0):
        self.unigrams, self.bigrams, self.mu = Counter(unigrams), dict(bigrams), mu
        self.total = sum(self.unigrams.values())
        self.size = len(self.unigrams) + 1

    @classmethod
    def train(cls, texts, mu: float = 20.0) -> "BigramModel":
        unigrams, bigrams = Counter(), Counter()
        for text in texts:
            for sentence in sentence_words(text):
                unigrams.update(sentence)
                bigrams.update(f"{a} {b}" for a, b in zip(sentence, sentence[1:]))
        return cls(unigrams, bigrams, mu)

    def probability(self, word: str, previous: str) -> float:
        base = (self.unigrams.get(word, 0) + 0.5) / (self.total + 0.5 * self.size)
        return (self.bigrams.get(f"{previous} {word}", 0) + self.mu * base) / (self.unigrams.get(previous, 0) + self.mu)

    def score(self, word: str, previous: str, following: str) -> float:
        return math.log(self.probability(word, previous)) + math.log(self.probability(following, word))


def compact(counts: dict, bigrams: dict, minimum: int = 2) -> tuple[dict, dict]:
    """A smaller model for the browser: rare words and word pairs are dropped, and only
    pairs that touch a word with a length twin are kept (only those can change a decision)."""
    lexicon = {w: c for w, c in counts.items() if c >= minimum}
    groups = Counter(skeleton(w) for w in lexicon)
    twins = {w for w in lexicon if groups[skeleton(w)] > 1}
    kept = {pair: c for pair, c in bigrams.items()
            if c >= minimum and any(part in twins for part in pair.split())}
    return lexicon, kept


class ContextChecker:
    """The frequency rule of LengthChecker, plus a context comparison between forms."""

    def __init__(self, frequency: LengthChecker, model: BigramModel, *, margin: float = 3.0,
                 use_frequency_rule: bool = True):
        self.frequency, self.model = frequency, model
        self.margin, self.use_frequency_rule = margin, use_frequency_rule

    def best(self, word: str, previous: str, following: str) -> tuple[float, Finding]:
        """How much better the best length variant fits here, and the finding."""
        finding = self.frequency.check(word)
        if not finding.alternatives:
            return -math.inf, finding
        here = self.model.score(finding.word, previous, following)
        ranked = sorted(finding.alternatives,
                        key=lambda a: (-self.model.score(a[0], previous, following), a[0]))
        finding.alternatives = ranked
        return self.model.score(ranked[0][0], previous, following) - here, finding

    def check(self, word: str, previous: str = START, following: str = END) -> Finding:
        by_frequency = self.frequency.check(word)
        gain, finding = self.best(word, previous, following)
        if gain > self.margin:
            finding.status = "likely_error"
        elif not (self.use_frequency_rule and by_frequency.status == "likely_error"):
            finding.status = "both_forms" if finding.alternatives else finding.status
        return finding

    def check_text(self, text: str) -> list[tuple[int, int, Finding]]:
        """Check every word with its neighbours in the same sentence."""
        items, boundary = [], True
        last_end = 0
        for token in tokenize(text):
            if token.kind == "punct" and token.text in {".", "!", "?", "...", "\u1362"}:
                boundary = True
            if token.kind != "word":
                continue
            if "\n" in text[last_end:token.start]:
                boundary = True
            items.append((token, boundary))
            boundary, last_end = False, token.end
        lower = [t.text.lower().replace("\u2019", "'") for t, _ in items]
        found = []
        for i, (token, first) in enumerate(items):
            previous = START if first else lower[i - 1]
            following = END if i + 1 == len(items) or items[i + 1][1] else lower[i + 1]
            found.append((token.start, token.end, self.check(lower[i], previous, following)))
        return found
