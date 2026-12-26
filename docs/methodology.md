# Methodology

## Normalization rules
| Rule | Description |
|---|---|
| N1 | Unicode NFC composition |
| N2 | Line endings become one newline |
| N3 | Invisible characters are removed |
| N4 | Apostrophe look-alikes between two letters become U+0027 |
| N5 | HTML tags are removed (optional) |
| N6 | Curly double quotes become straight (optional, off by default) |
| N7 | Repeated spaces and tabs collapse; line ends are trimmed |
| N8 | Three or more newlines become one blank line |

## Tokenization rules
- A word is letters joined by internal apostrophes or hyphens.
- A number may carry a suffix (`12ffaa`).
- `Dr. Prof. Obb. Add.` never end a sentence; `kkf. fkn.` end one only before a capital.
- Dotted initials (`A.L.I`) are one token.

These are engineering rules awaiting review by fluent speakers.

## Length-contrast method
1. Count words in the training articles.
2. Group words by *skeleton*: the word with each run of one letter collapsed.
3. Flag a word seen at most 5 times when a word in the same group is seen at least twice and at least as often.
Thresholds were chosen on the development articles from a small grid. The chosen values lie at the edge of that grid.

## Splits
Corpus experiments split by article using a hash of the article id (about 80/10/10; 70/15/15 for language ID).
Topic classification uses the published MasakhaNEWS splits; no text or URL is shared between them.
