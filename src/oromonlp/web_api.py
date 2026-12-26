"""JSON-in, JSON-out functions used by the web demo (run in the browser with Pyodide)."""
from __future__ import annotations

import json

from .analytics import analyze, compare
from .context import BigramModel, ContextChecker
from .langid import CharNgramNB
from .preprocessing import RULES, find_issues, normalize
from .preprocessing import clean as clean_text
from .spelling import LengthChecker
from .tokenization import sentences, tokenize
from .translation import check_translation

MAX_CHARS = 100_000
_checker: ContextChecker | None = None
_langid: CharNgramNB | None = None
_english: set = set()


def _dump(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def _check(text: str) -> str:
    if not text.strip():
        raise ValueError("Please enter some text first.")
    if len(text) > MAX_CHARS:
        raise ValueError(f"The demo accepts up to {MAX_CHARS:,} characters.")
    return text


def load_models(lexicon_json: str, langid_json: str, context_json: str) -> None:
    global _checker, _langid
    # Settings were chosen on the development split (experiments/results/context.json).
    lexicon, context = json.loads(lexicon_json), json.loads(context_json)
    frequency = LengthChecker(lexicon, max_rare=5, min_count=2, ratio=1)
    model = BigramModel({**lexicon, **context["markers"]}, context["bigrams"], context["mu"])
    _checker = ContextChecker(frequency, model, margin=context["margin"], use_frequency_rule=False)
    _langid = CharNgramNB.from_dict(json.loads(langid_json))


def process(text: str, straight_quotes: bool = False) -> str:
    result = normalize(_check(text), straight_quotes=straight_quotes)
    return _dump({
        "text": result.text,
        "changes": [{"rule": r, "description": RULES[r], "count": n} for r, n in sorted(result.changes.items())],
        "issues": [{"kind": i.kind, "excerpt": i.excerpt} for i in find_issues(result.text)],
    })


def split_text(text: str, lowercase: bool = False, punctuation: bool = True, hyphens: bool = False) -> str:
    cleaned = normalize(_check(text)).text
    tokens = tokenize(cleaned, lowercase=lowercase, keep_punctuation=punctuation, split_hyphens=hyphens)
    return _dump({"sentences": sentences(cleaned), "tokens": [{"text": t.text, "kind": t.kind} for t in tokens]})


def statistics(text: str, other: str = "", remove_stopwords: bool = False) -> str:
    cleaned = normalize(_check(text)).text
    result = {"stats": analyze(cleaned, remove_stopwords=remove_stopwords)}
    if other.strip():
        result["comparison"] = compare(cleaned, normalize(_check(other)).text)
    return _dump(result)


def spelling(text: str) -> str:
    """The text as segments, so the browser never has to convert character offsets."""
    if _checker is None:
        raise ValueError("The word list is still loading.")
    cleaned = normalize(_check(text)).text
    segments, last = [], 0
    for start, end, finding in _checker.check_text(cleaned):
        # Capitalised words are often names, which the word list judges badly.
        skip = cleaned[start:end][:1].isupper() and finding.status == "likely_error" and start > 0 \
            and cleaned[:start].rstrip()[-1:] not in ".!?"
        segments.append({"text": cleaned[last:start]})
        segments.append({"text": cleaned[start:end], "status": "ok" if skip else finding.status,
                         "count": finding.count, "alternatives": finding.alternatives})
        last = end
    segments.append({"text": cleaned[last:]})
    return _dump({"segments": segments})


def identify(text: str) -> str:
    if _langid is None:
        raise ValueError("The language model is still loading.")
    return _dump(_langid.probabilities(_check(text)))


def load_english(english_json: str) -> None:
    global _english
    _english = set(json.loads(english_json))


def translation(source: str, target: str) -> str:
    if _checker is None or _langid is None:
        raise ValueError("The word lists are still loading.")
    source, target = _check(source), _check(target)
    findings = check_translation(source, target, oromo_words=set(_checker.frequency.counts), english_words=_english)
    language = _langid.predict(target)
    if language != "om":
        findings.insert(0, {"kind": "Translation does not look like Afaan Oromoo", "detail": language})
    likely = [(f.word, f.alternatives[0][0]) for _, _, f in _checker.check_text(clean_text(target))
              if f.status == "likely_error"]
    if likely:
        findings.append({"kind": "Check letter length", "detail": ", ".join(f"{a} → {b}?" for a, b in likely)})
    return _dump({"findings": findings})
