"""Create CSV sheets for fluent speakers, using real sentences from held-out articles."""
import csv
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oromonlp import LengthChecker, dataset, sentences, tokenize, words  # noqa: E402
from oromonlp.practice import word_groups  # noqa: E402

rng = random.Random(21)
parts = dataset.split(dataset.load_jsonl(ROOT / "data/corpus/om_wikipedia.jsonl"))
checker = LengthChecker(Counter(w for r in parts["train"] for w in words(r["text"])), max_rare=5, min_count=2, ratio=1)

pool, flagged = [], {}
for record in parts["test"]:
    for sentence in sentences(record["text"]):
        if 6 <= len(words(sentence)) <= 22:
            pool.append((sentence, record["url"]))
            for token in tokenize(sentence):
                if token.kind == "word" and token.text.islower() and len(token.text) > 3:
                    finding = checker.check(token.text)
                    if finding.status == "likely_error":
                        flagged.setdefault(token.text, (finding.alternatives[0][0], sentence, record["url"]))
rng.shuffle(pool)
hard = [p for p in pool if "'" in p[0] or any(c.isdigit() for c in p[0])][:20]
chosen = hard + [p for p in pool if p not in hard][:10]
OUT = ROOT / "data/validation"


def write(name, header, rows):
    path = OUT / name
    if path.exists():
        print("kept existing", name)  # never overwrite a reviewer's answers
        return
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    print(name, len(rows), "rows")


write("tokenization_review.csv",
      ["id", "sentence", "our_words (separated by |)", "reviewer_1 (ok/wrong)", "reviewer_2", "reviewer_3",
       "comment", "source_url"],
      [[i, s, " | ".join(t.text for t in tokenize(s)), "", "", "", "", u] for i, (s, u) in enumerate(chosen, 1)])
items = rng.sample(sorted(flagged), min(50, len(flagged)))
write("spelling_review.csv",
      ["id", "word_as_written", "suggested", "sentence", "reviewer_1 (error/correct)", "reviewer_2", "reviewer_3",
       "comment", "source_url"],
      [[i, w, flagged[w][0], flagged[w][1], "", "", "", "", flagged[w][2]] for i, w in enumerate(items, 1)])

everything = Counter(w for part in parts.values() for r in part for w in words(r["text"]))
write("practice_words_review.csv",
      ["id", "forms (all should be real, different words or endings)", "reviewer_1 (ok/wrong)", "reviewer_2",
       "reviewer_3", "meaning or comment"],
      [[i, " / ".join(g), "", "", "", ""] for i, g in enumerate(sorted(word_groups(everything).values()), 1)])
write("translation_log.csv",
      ["id", "english_text", "machine_translation", "tool_used", "date", "what_is_wrong", "corrected_translation",
       "permission_to_publish (yes/no)"], [])
