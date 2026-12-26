"""Summarise filled review sheets: majority vote per row and agreement between reviewers."""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHEETS = {"tokenization_review.csv": "ok", "spelling_review.csv": "error", "practice_words_review.csv": "ok"}
result = {}
for name, positive in SHEETS.items():
    with (ROOT / "data/validation" / name).open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    columns = [c for c in rows[0] if c.startswith("reviewer_")]
    votes = [[r[c].strip().lower() for c in columns if r[c].strip()] for r in rows]
    judged = [v for v in votes if v]
    majority = sum(Counter(v)[positive] * 2 > len(v) for v in judged)
    multi = [v for v in judged if len(v) > 1]
    result[name] = {
        "rows": len(rows), "rows_judged": len(judged),
        "reviewers": sum(any(r[c].strip() for r in rows) for c in columns),
        f"percent_majority_{positive}": round(100 * majority / len(judged), 1) if judged else None,
        "percent_rows_where_reviewers_agree":
            round(100 * sum(len(set(v)) == 1 for v in multi) / len(multi), 1) if multi else None,
    }
print(json.dumps(result, indent=2))
if any(v["rows_judged"] for v in result.values()):
    (ROOT / "experiments/results/human_review.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
