"""Rule-based sentence and word segmentation for Afaan Oromoo.

The abbreviation list is a first draft and needs review by fluent speakers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Titles are followed by a name, so they never end a sentence.
TITLES = {"dr", "prof", "obb", "add", "mr", "mrs", "lakk"}
# These end a sentence only when the next word starts with a capital letter.
ABBREVIATIONS = {"kkf", "fkn"}

_L = r"[^\W\d_]"
TOKEN_RE = re.compile(
    rf"""
    (?P<url>https?://[^\s]+[^\s.,;:!?)\]"'] | www\.[^\s]+[^\s.,;:!?)\]"'])
  | (?P<email>[\w.+-]+@[\w-]+(?:\.[\w-]+)+)
  | (?P<abbr>(?:{_L}\.){{2,}} | (?<!\w)(?i:{'|'.join(sorted(TITLES | ABBREVIATIONS))})\.)
  | (?P<number>\d+(?:[.,:/]\d+)*(?:%|-?{_L}+(?:'{_L}+)*)?)
  | (?P<word>{_L}+(?:['\u2019-]{_L}+)*)
  | (?P<punct>\.\.\.|[^\w\s])
  | (?P<other>\S)
    """,
    re.VERBOSE,
)


@dataclass(frozen=True)
class Token:
    text: str
    kind: str
    start: int
    end: int


def tokenize(text: str, *, lowercase: bool = False, keep_punctuation: bool = True,
             keep_numbers: bool = True, split_hyphens: bool = False) -> list[Token]:
    """Split text into typed tokens that keep their position in the input."""
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    tokens: list[Token] = []
    for match in TOKEN_RE.finditer(text):
        kind, value, start = match.lastgroup, match.group(0), match.start()
        if kind == "punct" and not keep_punctuation:
            continue
        if kind == "number" and not keep_numbers:
            continue
        pieces = [(value, start)]
        if split_hyphens and kind == "word" and "-" in value:
            pieces = [(m.group(0), start + m.start()) for m in re.finditer(r"[^-]+|-", value)]
        for piece, at in pieces:
            piece_kind = "punct" if piece == "-" else kind
            if piece_kind == "punct" and not keep_punctuation:
                continue
            tokens.append(Token(piece.lower() if lowercase else piece, piece_kind, at, at + len(piece)))
    return tokens


def words(text: str, *, lowercase: bool = True) -> list[str]:
    """Only the words, with curly apostrophes unified."""
    return [t.text.replace("\u2019", "'") for t in tokenize(text, lowercase=lowercase) if t.kind == "word"]


def sentences(text: str) -> list[str]:
    """Split on . ! ? and Ethiopic marks, and on blank or new lines."""
    result: list[str] = []
    for line in re.split(r"\n+", text):
        tokens = tokenize(line)
        begin = 0
        for i, tok in enumerate(tokens):
            ends = tok.kind == "punct" and tok.text in {".", "!", "?", "...", "\u1362", "\u1367", "\u1368"}
            if tok.kind == "abbr" and tok.text[:-1].lower() in ABBREVIATIONS:
                ends = i + 1 < len(tokens) and tokens[i + 1].text[:1].isupper()
            if not ends:
                continue
            end = tok.end
            closers = i + 1
            while closers < len(tokens) and tokens[closers].start == end and tokens[closers].text in "\"')]\u201d\u2019.!?":
                end = tokens[closers].end
                closers += 1
            following = line[end:]
            if following and not following[0].isspace():
                continue
            if following.lstrip()[:1].islower() and tok.kind != "abbr":
                continue
            piece = line[begin:end].strip()
            if piece:
                result.append(piece)
            begin = end
        rest = line[begin:].strip()
        if rest:
            result.append(rest)
    return result
