"""How often does a language-agnostic tokenizer damage Afaan Oromoo words?

This counts differences between tokenizers on the corpus. It is not an accuracy
score: that needs a reference annotated by fluent speakers (data/validation).
"""
import re

from common import ROOT, save
from oromonlp import dataset, sentences, tokenize, words

records = dataset.load_jsonl(ROOT / "data/corpus/om_wikipedia.jsonl")
total = broken = chunks = dirty = n_sentences = tokens = 0
types, broken_types = set(), set()
for record in records:
    text = record["text"]
    for word in words(text):
        total += 1
        types.add(word)
        if len(re.findall(r"\w+", word)) > 1 and "'" in word:
            broken += 1
            broken_types.add(word)
    for chunk in text.split():
        chunks += 1
        dirty += bool(re.search(r"^[^\w'\u2019]|[^\w'\u2019]$", chunk))
    n_sentences += len(sentences(text))
    tokens += len(tokenize(text))

result = {
    "documents": len(records), "tokens": tokens, "words": total, "unique_words": len(types),
    "sentences": n_sentences,
    "words_with_hudhaa": broken, "words_with_hudhaa_percent": round(100 * broken / total, 2),
    "unique_words_with_hudhaa": len(broken_types),
    "regex_w_plus_breaks": "every word with hudhaa is split into pieces by the pattern \\w+",
    "whitespace_chunks": chunks,
    "whitespace_split_punctuation_attached_percent": round(100 * dirty / chunks, 2),
}
save("tokenization", result)
print(result)
