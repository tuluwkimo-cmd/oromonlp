"""Collect Wikipedia text (CC BY-SA 4.0) through the official MediaWiki API, politely.

    python scripts/collect_wikipedia.py om                every article (50 per request)
    python scripts/collect_wikipedia.py so --sample 300   random articles

Every record keeps its title, URL, revision id, licence and collection date.
"""
import argparse
import datetime
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UA = "OromoNLP-research/0.1 (student research project)"
PII = [(re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
       (re.compile(r"(?<!\d)(?:\+251|251|0)[79]\d{8}(?!\d)"), "[phone]")]
# Small marker lists used only to drop pages that are clearly not in Afaan Oromoo.
OM_MARKERS = set("fi kan akka irraa keessa kana keessatti jira ture jedhamu yoo garuu "
                 "isaa waan akkasumas irratti bara".split())
EN_MARKERS = set("the of and is was are in to for with that from by".split())


def api(lang, params):
    params = dict(params, format="json", formatversion="2", maxlag="5")
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(8):
        wait = 15 * (attempt + 1)
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=90) as response:
                data = json.load(response)
            if "error" not in data:
                return data
            print("api error:", data["error"].get("code"), flush=True)
        except urllib.error.HTTPError as exc:
            wait = max(wait, int(exc.headers.get("Retry-After") or 0))
            print("retry:", exc.code, "waiting", wait, flush=True)
        except Exception as exc:
            print("retry:", exc, flush=True)
        time.sleep(wait)
    raise RuntimeError("API failed: " + url)


def strip_wikitext(text):
    """Turn MediaWiki markup into plain text."""
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"<(ref|math|gallery|source|syntaxhighlight)[^>/]*?/>", " ", text)
    text = re.sub(r"<(ref|math|gallery|source|syntaxhighlight)[^>]*>.*?</\1>", " ", text, flags=re.S)
    for pattern in (r"\{\{[^{}]*\}\}", r"\{\|(?:(?!\{\||\|\}).)*\|\}"):
        previous = None
        while previous != text:  # innermost first, so nesting works
            previous, text = text, re.sub(pattern, " ", text, flags=re.S)
    link = re.compile(r"\[\[([^\[\]]*)\]\]")

    def replace_link(match):
        parts = match.group(1).split("|")
        if re.match(r"\s*(File|Image|Fayilii|Category|Ramaddii|Suuraa|[a-z]{2,3}):", parts[0], re.I):
            return " "
        return parts[-1]

    previous = None
    while previous != text:
        previous, text = text, link.sub(replace_link, text)
    text = re.sub(r"\[https?://\S+\s+([^\]]+)\]", r"\1", text)
    text = re.sub(r"\[?https?://[^\s\]]+\]?", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"'{2,}", "", text)  # bold/italic; single apostrophes (hudhaa) stay
    text = re.sub(r"^=+\s*(.*?)\s*=+\s*$", r"\1", text, flags=re.M)
    text = re.sub(r"^[*#:;]+\s*", "", text, flags=re.M)
    text = re.sub(r"__[A-Z]+__", " ", html.unescape(text))
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def looks_oromo(text):
    words = re.findall(r"[a-z']+", text.lower())
    om = sum(w in OM_MARKERS for w in words)
    en = sum(w in EN_MARKERS for w in words)
    return om >= 2 and om > en


def record(lang, page):
    revision = page["revisions"][0]
    text = strip_wikitext(revision["slots"]["main"].get("content", ""))
    for pattern, label in PII:
        text = pattern.sub(label, text)
    return {"id": f"{lang}wiki-{page['pageid']}", "language": lang, "title": page["title"],
            "source": f"{lang}.wikipedia.org", "revision_id": revision.get("revid"),
            "revision_date": revision.get("timestamp", "")[:10],
            "url": f"https://{lang}.wikipedia.org/?curid={page['pageid']}",
            "license": "CC BY-SA 4.0", "collected_on": datetime.date.today().isoformat(),
            "language_verification": "automatic marker-word filter only; not reviewed by a speaker"
            if lang == "om" else "source-site language; not reviewed",
            "n_words": len(text.split()), "text": text}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("lang")
    parser.add_argument("--sample", type=int, default=0)
    args = parser.parse_args()
    folder = "corpus" if args.lang == "om" else "external"
    out = ROOT / "data" / folder / f"{args.lang}_wikipedia.jsonl"
    records, excluded = {}, {"too_short": 0, "not_oromo": 0}
    revision_props = {"prop": "revisions", "rvprop": "content|ids|timestamp", "rvslots": "main"}
    continuation = {}
    while True:
        base = dict(action="query", **revision_props)
        if args.sample:
            base.update(generator="random", grnnamespace="0", grnfilterredir="nonredirects", grnlimit="50")
        else:
            base.update(generator="allpages", gapnamespace="0", gapfilterredir="nonredirects", gaplimit="50")
        data = api(args.lang, dict(base, **continuation))
        for page in data.get("query", {}).get("pages", []):
            if "revisions" not in page:
                continue
            rec = record(args.lang, page)
            if rec["n_words"] < 20:
                excluded["too_short"] += 1
            elif args.lang == "om" and not looks_oromo(rec["text"]):
                excluded["not_oromo"] += 1
            else:
                records[rec["id"]] = rec
        print(len(records), "kept", flush=True)
        if args.sample:
            if len(records) >= args.sample:
                break
        elif "continue" in data:
            continuation = data["continue"]
        else:
            break
        time.sleep(3)
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        for key in sorted(records, key=lambda k: int(k.split("-")[1])):
            handle.write(json.dumps(records[key], ensure_ascii=False) + "\n")
    if not args.sample:
        (out.parent / "collection_summary.json").write_text(json.dumps(
            {"collected_on": datetime.date.today().isoformat(), "kept": len(records), "excluded": excluded},
            indent=2), encoding="utf-8")
    print("done", args.lang, len(records), "records, excluded", excluded)


if __name__ == "__main__":
    main()
