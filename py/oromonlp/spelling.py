"""Length-contrast checker for long vowels and doubled consonants.

In Qubee spelling, vowel length and consonant doubling change meaning
(lafa "earth", laafaa "soft"). Words that differ only in letter length share a
"skeleton". The checker compares a word with the attested words that have the
same skeleton. It suggests; it never corrects by itself.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .tokenization import tokenize

_REPEAT = re.compile(r"(.)\1+")


def skeleton(word: str) -> str:
    """The word with every run of one letter collapsed: 'laafaa' -> 'lafa'."""
    return _REPEAT.sub(r"\1", word.lower())


@dataclass
class Finding:
    word: str
    status: str  # ok | likely_error | both_forms | unknown
    count: int = 0
    alternatives: list[tuple[str, int]] = field(default_factory=list)


class LengthChecker:
    """max_rare: a word seen at most this often may be flagged.
    min_count: an alternative needs at least this many sightings.
    ratio: and must be this many times more frequent than the word."""

    def __init__(self, counts: dict[str, int], *, max_rare: int = 2, min_count: int = 3, ratio: float = 3.0):
        self.counts = Counter(counts)
        self.max_rare, self.min_count, self.ratio = max_rare, min_count, ratio
        self.index: dict[str, list[str]] = defaultdict(list)
        for word in self.counts:
            self.index[skeleton(word)].append(word)

    def check(self, word: str) -> Finding:
        word = word.lower().replace("\u2019", "'")
        count = self.counts.get(word, 0)
        alternatives = sorted(
            ((w, self.counts[w]) for w in self.index.get(skeleton(word), ())
             if w != word and self.counts[w] >= self.min_count),
            key=lambda item: (-item[1], item[0]),
        )[:4]
        if alternatives:
            if count <= self.max_rare and alternatives[0][1] >= self.ratio * max(count, 1):
                return Finding(word, "likely_error", count, alternatives)
            return Finding(word, "both_forms", count, alternatives)
        return Finding(word, "ok" if count else "unknown", count)

    def check_text(self, text: str) -> list[tuple[int, int, Finding]]:
        return [(t.start, t.end, self.check(t.text)) for t in tokenize(text) if t.kind == "word"]
