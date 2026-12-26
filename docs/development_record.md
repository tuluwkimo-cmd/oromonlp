# Development record

## Decisions
| Decision | Reason |
|---|---|
| Focus on vowel length and consonant doubling | A problem seen while tutoring; spell checkers for Afaan Oromoo already exist, so a measured, narrow question is more useful than another general one |
| Wikipedia as the corpus | Clear open licence and traceable provenance |
| Library without dependencies | The same code runs in the browser |
| Classifiers written with NumPy | Every step can be inspected; scikit-learn would not load on the development PC |
| Static demo with Pyodide | No server, and typed text stays private |

## Problems met and what changed
| Problem | Change |
|---|---|
| Fetching one article per request was rate-limited after 22 records | Fetch 50 per request and wait between requests |
| Windows Smart App Control blocked a scikit-learn library | Wrote the classifiers and metrics directly |
| Check for capitals inside words missed a final capital (`barumsaA`) | Fixed the pattern; found by a test |
| 22 duplicate article texts could leak between splits | Added deduplication and a test, then reran experiments |
| Highlighting every "twin" word made the spelling view unreadable | Made those highlights optional |
| Word counts missed most errors that form another real word | Added a neighbouring-word model and measured it |
| Quiz sentences carried spelling slips such as `kessatti` | Skip sentences containing doubtful words |
| The full word-pair model was too large for a web page | Measured a compact version before using it |

## Contributions of other people
Wikipedia contributors wrote the corpus. MasakhaNEWS was built by the Masakhane community.
Speaker reviewers: to be listed here, with their permission, after they review.
