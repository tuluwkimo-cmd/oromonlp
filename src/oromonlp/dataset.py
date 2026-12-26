"""Loading, validating and splitting the JSONL corpus."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from .tokenization import words

REQUIRED = ("id", "language", "title", "source", "url", "license", "collected_on",
            "language_verification", "text")


class DatasetError(ValueError):
    pass


def load_jsonl(path: str | Path) -> list[dict]:
    records = []
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise DatasetError(f"{path}:{number}: invalid JSON ({exc.msg})") from exc
            missing = [key for key in REQUIRED if not record.get(key)]
            if missing:
                raise DatasetError(f"{path}:{number}: missing fields {missing}")
            records.append(record)
    return records


def fingerprint(text: str) -> str:
    return hashlib.sha256(" ".join(text.lower().split()).encode()).hexdigest()


def quality_report(records: list[dict]) -> dict:
    ids = Counter(r["id"] for r in records)
    texts = Counter(fingerprint(r["text"]) for r in records)
    lengths = sorted(len(words(r["text"])) for r in records)
    return {
        "records": len(records),
        "words": sum(lengths),
        "median_words_per_record": lengths[len(lengths) // 2] if lengths else 0,
        "duplicate_ids": sum(c - 1 for c in ids.values() if c > 1),
        "duplicate_texts": sum(c - 1 for c in texts.values() if c > 1),
        "licenses": dict(Counter(r["license"] for r in records)),
        "sources": dict(Counter(r["source"] for r in records)),
    }


def split_of(record_id: str, dev: int = 10, test: int = 10) -> str:
    """Stable split by document id, so one article never appears in two splits."""
    bucket = int(hashlib.sha256(record_id.encode()).hexdigest(), 16) % 100
    return "test" if bucket < test else "dev" if bucket < test + dev else "train"


def split(records: list[dict], dev: int = 10, test: int = 10) -> dict[str, list[dict]]:
    parts: dict[str, list[dict]] = {"train": [], "dev": [], "test": []}
    for record in records:
        parts[split_of(record["id"], dev, test)].append(record)
    return parts
