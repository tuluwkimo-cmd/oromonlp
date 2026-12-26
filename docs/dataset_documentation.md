# Dataset: OromoNLP Wikipedia corpus 0.1

| Property | Value |
|---|---|
| Records | 1,772 articles |
| Words | 601,675 (median 120 per article) |
| Source | om.wikipedia.org, official MediaWiki API |
| Collected | 2026-12-26 |
| Licence | CC BY-SA 4.0 |
| Format | UTF-8 JSON Lines |

## Fields
`id, language, title, source, revision_id, revision_date, url, license, collected_on, language_verification, n_words, text`

## Collection and quality control
1. All non-redirect articles were listed and fetched in batches of 50.
2. Wiki markup was converted to plain text.
3. E-mail addresses and Ethiopian mobile numbers were replaced by placeholders.
4. Excluded: 519 pages under 20 words, 116 that failed a marker-word language filter, 22 duplicates.

## Intended uses
Research on Afaan Oromoo tokenization, spelling and vocabulary; teaching.

## Limitations
- One source and one style (encyclopedia).
- Not reviewed by speakers; contains spelling errors, markup leftovers and some English.
- No dialect labels, and no claim about language varieties.
- The language filter is a heuristic.
- `n_words` counts whitespace-separated chunks, so it differs slightly from tokenizer word counts.
