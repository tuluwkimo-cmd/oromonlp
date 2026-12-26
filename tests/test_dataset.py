import json
from pathlib import Path

import pytest

from oromonlp import dataset

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "corpus" / "om_wikipedia.jsonl"


def row(**changes):
    base = {key: "x" for key in dataset.REQUIRED}
    base.update(changes)
    return base


def test_load_and_reject(tmp_path):
    path = tmp_path / "a.jsonl"
    path.write_text(json.dumps(row()) + "\n\n", encoding="utf-8")
    assert len(dataset.load_jsonl(path)) == 1
    path.write_text(json.dumps(row(license="")), encoding="utf-8")
    with pytest.raises(dataset.DatasetError, match="license"):
        dataset.load_jsonl(path)
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(dataset.DatasetError, match="invalid JSON"):
        dataset.load_jsonl(path)


def test_split_is_stable_and_disjoint():
    records = [row(id=f"doc-{i}") for i in range(500)]
    parts = dataset.split(records)
    ids = [r["id"] for part in parts.values() for r in part]
    assert sorted(ids) == sorted(r["id"] for r in records)
    assert parts == dataset.split(records)
    assert 25 < len(parts["test"]) < 80


@pytest.mark.skipif(not CORPUS.exists(), reason="corpus not collected")
def test_shipped_corpus_is_valid():
    report = dataset.quality_report(dataset.load_jsonl(CORPUS))
    assert report["records"] > 500 and report["duplicate_ids"] == 0
    assert report["duplicate_texts"] == 0
    assert set(report["licenses"]) == {"CC BY-SA 4.0"}
