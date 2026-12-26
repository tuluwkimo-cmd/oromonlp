"""A checklist for spotting surface problems in an English to Afaan Oromoo translation.

It cannot judge meaning. A translation with no findings may still be wrong.
"""
from __future__ import annotations

import re
from collections import Counter

from .preprocessing import clean
from .tokenization import tokenize, words


def numbers(text: str) -> Counter:
    """Numbers with thousands separators removed; suffixes such as 'ffaa' or 'th' dropped."""
    return Counter(re.sub(r"(?<=\d),(?=\d{3}\b)", "", m) for m in re.findall(r"\d+(?:[.,]\d+)*", text))


def repeated_phrases(tokens: list[str]) -> list[str]:
    found = []
    for i in range(len(tokens) - 2):
        if tokens[i] == tokens[i + 1] == tokens[i + 2]:
            found.append(tokens[i])
    for size in (3, 4):
        grams = Counter(" ".join(tokens[i:i + size]) for i in range(len(tokens) - size + 1))
        found += [g for g, c in grams.items() if c > 1 and len(set(g.split())) > 1]
    return sorted(set(found))


def check_translation(source: str, target: str, *, oromo_words: set, english_words: set) -> list[dict]:
    source, target = clean(source), clean(target)
    if not source or not target:
        raise ValueError("Please enter both the English text and the translation.")
    findings = []

    def add(kind: str, detail: str):
        findings.append({"kind": kind, "detail": detail})

    wanted, given = numbers(source), numbers(target)
    if wanted - given:
        add("Number missing from the translation", ", ".join(sorted((wanted - given).elements())))
    if given - wanted:
        add("Number not in the English text", ", ".join(sorted((given - wanted).elements())))

    lower_in_source = {t.text for t in tokenize(source) if t.kind == "word" and t.text.islower()}
    out = words(target)
    english = sorted({w for w in out if len(w) >= 3 and w not in oromo_words
                      and (w in english_words or w in lower_in_source)})
    if english:
        add("English words left untranslated", ", ".join(english))
    for phrase in repeated_phrases(out):
        add("Repeated wording", phrase)
    ratio = len(out) / max(1, len(words(source)))
    if len(words(source)) >= 8 and not 0.5 <= ratio <= 2.0:
        add("Unusual length", f"{len(out)} words for {len(words(source))} English words; check for missing or added text")
    return findings
