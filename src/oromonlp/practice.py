"""Practice questions on long and short, single and double letters, from real sentences.

The "answer" is the form the article's writer used. It is not a teacher's judgement.
"""
from __future__ import annotations

import random
import re
from collections import Counter

from .preprocessing import clean
from .spelling import skeleton
from .tokenization import sentences, tokenize, words


def word_groups(counts: dict, minimum: int = 40, share: float = 0.25) -> dict[str, list[str]]:
    """Groups of common words that differ only in letter length (2 or 3 forms each).

    Forms far rarer than the commonest one are left out: they are often spelling mistakes."""
    groups: dict[str, list[tuple[int, str]]] = {}
    for word, count in counts.items():
        if count >= minimum and len(word) >= 4:
            groups.setdefault(skeleton(word), []).append((count, word))
    result = {}
    for key, forms in groups.items():
        forms.sort(key=lambda f: (-f[0], f[1]))
        kept = [w for c, w in forms if c >= share * forms[0][0]][:3]
        if len(kept) > 1:
            result[key] = kept
    return result


def kind_of(options: list[str]) -> str:
    """'ending' when the forms differ only in the length of the last vowel, else 'inside'."""
    return "ending" if len({re.sub(r"([aeiou])\1+$", r"\1", w) for w in options}) == 1 else "inside"


def build_questions(records: list[dict], *, per_group: int = 3, limit: int = 240, seed: int = 5,
                    rejected: set | None = None) -> list[dict]:
    """`rejected` holds skeletons that a reviewer marked wrong; they are never asked."""
    counts = Counter(w for r in records for w in words(r["text"]))
    groups = {k: v for k, v in word_groups(counts).items() if k not in (rejected or set())}
    commonest: dict[str, int] = {}
    for word, count in counts.items():
        key = skeleton(word)
        commonest[key] = max(commonest.get(key, 0), count)

    def doubtful(word: str) -> bool:
        """Seen under 3 times, or a length twin is ten times commoner: a likely slip."""
        return counts[word] < 3 or commonest[skeleton(word)] >= 10 * counts[word]

    rng = random.Random(seed)
    found: dict[str, list[dict]] = {}
    order = list(records)
    used: set[str] = set()
    rng.shuffle(order)
    for record in order:
        for sentence in sentences(clean(record["text"])):
            tokens = [t for t in tokenize(sentence) if t.kind == "word"]
            if not 6 <= len(tokens) <= 18 or len(sentence) > 160:
                continue
            if any(t.text.islower() and doubtful(t.text) for t in tokens):
                continue
            for token in tokens:
                word = token.text
                options = groups.get(skeleton(word))
                if not word.islower() or not options or word not in options:
                    continue
                bucket = found.setdefault(skeleton(word), [])
                # One blank per sentence, and no second form of the word left visible.
                if len(bucket) >= per_group or sum(skeleton(t.text) == skeleton(word) for t in tokens) > 1:
                    continue
                if sentence in used:
                    continue
                used.add(sentence)
                choices = sorted(options)
                bucket.append({"before": sentence[:token.start], "after": sentence[token.end:], "options": choices,
                               "answer": word, "kind": kind_of(choices), "title": record["title"],
                               "url": record["url"]})
                break
    questions = [q for key in sorted(found) for q in found[key]]
    rng.shuffle(questions)
    inside = [q for q in questions if q["kind"] == "inside"]
    ending = [q for q in questions if q["kind"] == "ending"]
    return inside[: limit // 2] + ending[: limit // 2]
