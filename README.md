<img src="web/logo.svg" width="72" alt="">

# OromoNLP

Open-source natural language processing tools and measured experiments for **Afaan Oromoo** (Qubee script).

**Live demo:** https://tuluwkimo-cmd.github.io/oromonlp/ · **Report:** [docs/research_report.md](docs/research_report.md) ([PDF](docs/OromoNLP_Report.pdf))

## What it does

| Tool | What you get |
|---|---|
| Spelling helper | Finds long-vowel and double-consonant mistakes by reading the neighbouring words |
| Practice quiz | Real sentences for practising long and double letters |
| Translation check | Surface problems in an English to Afaan Oromoo translation |
| Processor, tokenizer, analyzer | Cleaning that keeps hudhaa, sentences and words, text statistics |
| Language ID | Afaan Oromoo, Somali, Amharic or English |

## Main results

| Experiment | Result |
|---|---|
| Length errors, neighbouring words (5,998 cases) | 76.9% detected, 4.6% false alarms; word counts alone: 64.4% and 5.6% |
| Errors that form another real word | 78.2% detected, against 32.6% with word counts |
| Same model on news text it never saw | 71.6% detected, 4.8% false alarms |
| News topics, MasakhaNEWS test set (325) | 89.8% accuracy, macro F1 0.836 |
| Language ID, 20-character snippets | 97.0% accuracy |

The spelling errors are **synthetic**. Two Afaan Oromoo speakers have reviewed the project; their row-by-row answers are not recorded in this repository, so the figures above are not speaker-verified accuracy. See [limitations](docs/limitations.md).

## Install and reproduce

```bash
pip install -e ".[dev,experiments]"
pytest
python scripts/get_masakhanews.py     # non-commercial data, not stored here
python experiments/run_all.py
python scripts/build_site.py          # then serve the site/ folder
```

```python
from oromonlp import normalize, words
words(normalize("Har’a barnoota eegalle.").text)   # ["har'a", 'barnoota', 'eegalle']
```

## Data

1,772 Afaan Oromoo Wikipedia articles (601,675 words), CC BY-SA 4.0, with source, revision and collection date for each. See [dataset documentation](docs/dataset_documentation.md).

## Help review the language

Fluent speakers can fill the two sheets in [data/validation](data/validation), then run `python scripts/score_review.py`. To report a wrong result, open an issue.

## Licence and author

Code: MIT. Text data: CC BY-SA 4.0 (Wikipedia contributors). Author: Tulu Wario Kimo.
