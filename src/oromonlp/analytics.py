"""Descriptive statistics, all computed from the text that is passed in."""
from __future__ import annotations

from collections import Counter

from .tokenization import sentences, words

# Draft list of frequent function words; needs speaker review.
STOPWORDS = frozenset("""fi kan akka irraa keessa kana keessatti irratti jira ture yoo garuu isaa isheen
inni waan akkasumas yookiin kun sun isa ishee isaan nuti ani ati keenya kanaaf immoo illee ta'e
ta'uu jedhu jedhamu ittiin biraa hunda tokko bara""".split())


def analyze(text: str, *, top: int = 20, remove_stopwords: bool = False) -> dict:
    """Counts, averages and distributions for one text."""
    tokens = words(text)
    sents = sentences(text)
    counts = Counter(tokens)
    shown = Counter({w: c for w, c in counts.items() if not (remove_stopwords and w in STOPWORDS)})
    letters = Counter(ch for ch in text.lower() if ch.isalpha())
    n, unique = len(tokens), len(counts)
    return {
        "characters": len(text),
        "words": n,
        "unique_words": unique,
        "sentences": len(sents),
        "average_sentence_length": round(n / len(sents), 2) if sents else 0.0,
        "average_word_length": round(sum(map(len, tokens)) / n, 2) if n else 0.0,
        "type_token_ratio": round(unique / n, 3) if n else 0.0,
        "words_used_once": sum(1 for c in counts.values() if c == 1),
        "words_with_hudhaa": sum(c for w, c in counts.items() if "'" in w),
        "top_words": shown.most_common(top),
        "character_distribution": letters.most_common(),
        "word_lengths": sorted(Counter(map(len, tokens)).items()),
    }


def compare(first: str, second: str, *, top: int = 10) -> dict:
    """Vocabulary overlap and the words that set each text apart."""
    a, b = Counter(words(first)), Counter(words(second))
    shared = set(a) & set(b)
    union = set(a) | set(b)
    total_a, total_b = sum(a.values()) or 1, sum(b.values()) or 1
    difference = {w: a[w] / total_a - b[w] / total_b for w in union}
    ranked = sorted(union, key=lambda w: (-difference[w], w))
    return {
        "first": analyze(first, top=top),
        "second": analyze(second, top=top),
        "shared_words": len(shared),
        "jaccard_similarity": round(len(shared) / len(union), 3) if union else 0.0,
        "more_in_first": [w for w in ranked[:top] if difference[w] > 0],
        "more_in_second": [w for w in ranked[::-1][:top] if difference[w] < 0],
    }
