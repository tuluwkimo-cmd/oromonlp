"""Download the Afaan Oromoo split of MasakhaNEWS (CC BY-NC 4.0, non-commercial use)."""
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/masakhane-io/masakhane-news/main/data/orm/"
OUT = Path(__file__).resolve().parents[1] / "data/external/masakhanews"
OUT.mkdir(parents=True, exist_ok=True)
for split in ("train", "dev", "test"):
    urllib.request.urlretrieve(BASE + split + ".tsv", OUT / (split + ".tsv"))
    print("saved", split)
