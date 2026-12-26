"""Conservative, documented text normalization for Afaan Oromoo (Qubee script).

The apostrophe (hudhaa) is a letter of the orthography, as in "bu'aa" or "har'a",
so it is never removed. Every rule that changes text reports how often it fired.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

APOSTROPHE_VARIANTS = "\u2019\u2018\u02bc\u02bb\u2032\u00b4`\uff07"
_LETTER = r"[^\W\d_]"

RULES: dict[str, str] = {
    "N1": "Unicode NFC composition, so identical text has identical code points.",
    "N2": "Windows and old Mac line endings become a single newline.",
    "N3": "Remove invisible characters (zero-width, soft hyphen, byte-order mark, controls).",
    "N4": "Apostrophe look-alikes between two letters become U+0027 (hudhaa is kept).",
    "N5": "Remove HTML tags (optional).",
    "N6": "Curly double quotes become straight quotes (optional, off by default).",
    "N7": "Runs of spaces and tabs become one space; line ends are trimmed.",
    "N8": "Three or more newlines become one blank line.",
}


@dataclass
class Result:
    original: str
    text: str
    changes: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Issue:
    kind: str
    start: int
    end: int
    excerpt: str


def _require_text(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError(f"expected str, got {type(value).__name__}")
    return value


def normalize(text: str, *, strip_html: bool = True, straight_quotes: bool = False) -> Result:
    """Apply the documented rules and report which ones changed something."""
    original = _require_text(text)
    changes: dict[str, int] = {}

    def apply(rule: str, pattern: str, replacement, value: str, flags: int = 0) -> str:
        new, count = re.subn(pattern, replacement, value, flags=flags)
        if count and new != value:
            changes[rule] = changes.get(rule, 0) + count
        return new

    out = unicodedata.normalize("NFC", original)
    if out != original:
        changes["N1"] = 1
    out = apply("N2", r"\r\n?", "\n", out)
    out = apply("N3", "[\u200b-\u200f\u2060\ufeff\u00ad\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", out)
    out = apply("N4", rf"(?<={_LETTER})[{APOSTROPHE_VARIANTS}](?={_LETTER})", "'", out)
    if strip_html:
        out = apply("N5", r"</?[A-Za-z][^<>\n]*>", " ", out)
    if straight_quotes:
        out = apply("N6", "[\u201c\u201d\u201e]", '"', out)
    out = apply("N7", r"[^\S\n]{2,}|[^\S\n ]", " ", out)
    out = apply("N7", r" +(?=\n|$)|(?<=\n) +", "", out)
    out = apply("N8", r"\n{3,}", "\n\n", out)
    return Result(original, out.strip(), changes)


def clean(text: str) -> str:
    """Shortcut: the normalized text only."""
    return normalize(text).text


def find_issues(text: str) -> list[Issue]:
    """Report text that looks malformed. Nothing is changed automatically."""
    _require_text(text)
    checks = [
        ("broken encoding", r"\ufffd|Ã.|â€.?"),
        ("same letter three or more times", r"\b(?![IVX]+\b)\w*([^\W\d_])\1\1\w*"),
        ("Latin and Ethiopic letters in one word",
         r"\w*(?:[A-Za-z][\u1200-\u137f]|[\u1200-\u137f][A-Za-z])\w*"),
        ("capital letter inside a word", r"\b[A-Z]?[a-z]+[A-Z][a-z]*\b"),
        ("double apostrophe inside a word", rf"\w*{_LETTER}''+{_LETTER}\w*"),
    ]
    found = [Issue(kind, m.start(), m.end(), m.group(0))
             for kind, pattern in checks for m in re.finditer(pattern, text)]
    return sorted(found, key=lambda issue: issue.start)
