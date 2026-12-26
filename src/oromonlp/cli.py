"""Command line: python -m oromonlp.cli tokenize "Ani barataa dha." """
from __future__ import annotations

import argparse
import json
import sys

from .analytics import analyze
from .preprocessing import find_issues, normalize
from .tokenization import sentences, tokenize


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="oromonlp", description="Afaan Oromoo text tools")
    parser.add_argument("command", choices=["clean", "sentences", "tokenize", "stats", "issues"])
    parser.add_argument("text", nargs="?", help="text; read from standard input when omitted")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    text = args.text if args.text is not None else sys.stdin.read()
    if args.command == "clean":
        print(normalize(text).text)
    elif args.command == "sentences":
        print("\n".join(sentences(text)))
    elif args.command == "tokenize":
        print("\n".join(f"{t.kind}\t{t.text}" for t in tokenize(text)))
    elif args.command == "stats":
        print(json.dumps(analyze(text), ensure_ascii=False, indent=2))
    else:
        for issue in find_issues(text):
            print(f"{issue.kind}\t{issue.excerpt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
