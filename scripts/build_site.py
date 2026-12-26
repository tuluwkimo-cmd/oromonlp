"""Assemble the static web demo into site/ from web/, the library and the real results."""
import csv
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oromonlp import dataset, skeleton, words  # noqa: E402
from oromonlp.context import BigramModel, compact  # noqa: E402
from oromonlp.practice import build_questions  # noqa: E402

SITE = ROOT / "site"
shutil.rmtree(SITE, ignore_errors=True)
shutil.copytree(ROOT / "web", SITE)
(SITE / "py/oromonlp").mkdir(parents=True)
for source in (ROOT / "src/oromonlp").glob("*.py"):
    shutil.copy(source, SITE / "py/oromonlp" / source.name)

records = dataset.load_jsonl(ROOT / "data/corpus/om_wikipedia.jsonl")
counts = Counter(w for r in records for w in words(r["text"]))


def dump(name, value):
    (SITE / "data" / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


chosen = json.loads((ROOT / "experiments/results/context.json").read_text(encoding="utf-8"))["chosen_on_dev"]["context"]
full = BigramModel.train([r["text"] for r in records])
lexicon, pairs = compact(counts, full.bigrams)
dump("lexicon.json", lexicon)
dump("context.json", {"mu": chosen["mu"], "margin": chosen["margin"],
                      "markers": {m: full.unigrams[m] for m in ("<s>", "</s>")}, "bigrams": pairs})
dump("corpus.json", {"report": dataset.quality_report(records),
                     "summary": json.loads((ROOT / "data/corpus/collection_summary.json").read_text()),
                     "records": [{"title": r["title"], "url": r["url"], "words": r["n_words"],
                                  "revised": r["revision_date"], "excerpt": " ".join(r["text"].split())[:280]}
                                 for r in records]})
dump("results.json", {p.stem: json.loads(p.read_text(encoding="utf-8"))
                      for p in (ROOT / "experiments/results").glob("*.json")})
rejected = set()
sheet = ROOT / "data/validation/practice_words_review.csv"
if sheet.exists():
    with sheet.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if any(row[c].strip().lower() == "wrong" for c in ("reviewer_1 (ok/wrong)", "reviewer_2", "reviewer_3")):
                rejected.add(skeleton(row["forms (all should be real, different words or endings)"].split(" / ")[0]))
dump("practice.json", build_questions(records, rejected=rejected))
english = Counter(w for r in dataset.load_jsonl(ROOT / "data/external/en_wikipedia.jsonl") for w in words(r["text"]))
dump("english.json", sorted(w for w, c in english.items() if c >= 2 and len(w) >= 3 and w.isascii()
                            and counts.get(w, 0) < c))
(SITE / ".nojekyll").write_text("")
print("site built:", sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file()) // 1024, "KB")
