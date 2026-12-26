"""Remove records whose text repeats another's, so no text can be in both train and test."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oromonlp import dataset  # noqa: E402

for path in [*(ROOT / "data/corpus").glob("*.jsonl"), *(ROOT / "data/external").glob("*.jsonl")]:
    seen, kept = set(), []
    records = dataset.load_jsonl(path)
    for record in records:
        key = dataset.fingerprint(record["text"])
        if key not in seen:
            seen.add(key)
            kept.append(record)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in kept)
    removed = len(records) - len(kept)
    summary = path.parent / "collection_summary.json"
    if summary.exists() and removed:
        data = json.loads(summary.read_text(encoding="utf-8"))
        data["kept"] = len(kept)
        data["excluded"]["duplicate_text"] = data["excluded"].get("duplicate_text", 0) + removed
        summary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(path.name, "removed", removed, "kept", len(kept))
