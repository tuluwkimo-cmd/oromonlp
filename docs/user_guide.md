# User guide

## Web demo
Open the demo, wait for "Ready", choose a tool, type or paste text, and press **Run**.
*Example text* and *Wikipedia sample* fill the box for you. *Copy result* and *Export* save the output.

In **Spelling**, red marks a likely mistake; tick the box to also see words that have a longer or shorter twin. Select a word to see counts.

In **Practice**, choose the form that completes each sentence. In **Translation check**, paste the English text and the
translation. Neither replaces a teacher or a translator.

## Command line
```bash
pip install -e .
oromonlp tokenize "Har'a barnoota eegalle."
oromonlp stats "Ani barataa dha. Inni barsiisaa dha."
```
Commands: `clean`, `sentences`, `tokenize`, `stats`, `issues`.

## Run the demo locally
```bash
python scripts/build_site.py
python -m http.server -d site 8000
```
