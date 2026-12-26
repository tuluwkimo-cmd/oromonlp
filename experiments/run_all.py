"""Run every experiment. The topic experiment needs scripts/get_masakhanews.py first."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for name in ("tokenization", "spelling", "context", "langid", "topic"):
    print("==", name, flush=True)
    subprocess.run([sys.executable, str(HERE / f"run_{name}.py")], check=True)
