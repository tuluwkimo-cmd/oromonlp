"""Assemble the static web demo into site/ from web/, the library and the real results."""
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oromonlp import dataset, words  # noqa: E402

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


dump("lexicon.json", {w: c for w, c in counts.items() if c >= 2})
dump("corpus.json", {"report": dataset.quality_report(records),
                     "summary": json.loads((ROOT / "data/corpus/collection_summary.json").read_text()),
                     "records": [{"title": r["title"], "url": r["url"], "words": r["n_words"],
                                  "revised": r["revision_date"], "excerpt": " ".join(r["text"].split())[:280]}
                                 for r in records]})
dump("results.json", {p.stem: json.loads(p.read_text(encoding="utf-8"))
                      for p in (ROOT / "experiments/results").glob("*.json")})
(SITE / ".nojekyll").write_text("")
print("site built:", sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file()) // 1024, "KB")
