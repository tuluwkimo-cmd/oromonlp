"""Build the report PDF from Markdown and the A1 poster from the result files (needs Edge)."""
import html
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
R = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "experiments/results").glob("*.json")}


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)
    return re.sub(r"(https://[^\s<)]+)", r'<a href="\1">\1</a>', text)


def markdown(source):
    out, block = [], None

    def close():
        nonlocal block
        if block:
            out.append(f"</{block}>")
        block = None

    for line in source.splitlines():
        if line.startswith("|"):
            if set(line) <= set("|-: "):
                continue
            tag = "td" if block == "table" else "th"
            if block != "table":
                close()
                out.append("<table>")
                block = "table"
            out.append("<tr>" + "".join(f"<{tag}>{inline(c.strip())}</{tag}>" for c in line.strip("|").split("|")) + "</tr>")
            continue
        item = re.match(r"(-|\d+\.) (.*)", line)
        if item:
            kind = "ul" if item.group(1) == "-" else "ol"
            if block != kind:
                close()
                out.append(f"<{kind}>")
                block = kind
            out.append(f"<li>{inline(item.group(2))}</li>")
            continue
        close()
        heading = re.match(r"(#+) (.*)", line)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    close()
    return "\n".join(out)


REPORT_CSS = """body{font:10.5pt/1.5 Georgia,serif;color:#14232a}h1{font-size:18pt;color:#0f4c5c;line-height:1.25}
h2{font-size:12.5pt;color:#0f4c5c;margin:16px 0 4px;break-after:avoid}h3{font-size:11pt;break-after:avoid}
table{border-collapse:collapse;width:100%;margin:8px 0;break-inside:avoid;font-size:9.5pt}
th,td{border-bottom:1px solid #ccc;padding:4px 6px;text-align:left}th{border-bottom:2px solid #0f4c5c}
code{font-size:9.5pt}p{margin:6px 0;text-align:left}"""


def pct(value):
    return f"{100 * value:.1f}%"


def bars(rows, top):
    return "".join(f'<div class="bar"><span>{a}</span><i style="width:{360 * v / top:.0f}px;background:{c}"></i><b>{t}</b></div>'
                   for a, v, t, c in rows)


def poster():
    s, t, p, l = R["spelling"], R["tokenization"], R["topic"], R["langid"]
    ours = s["systems"]["length_contrast"]["test"]
    base = s["systems"]["edit_distance_1"]["test"]
    logo = (ROOT / "web/logo.svg").read_text(encoding="utf-8")
    names = {"majority_class": "Majority class", "naive_bayes_words": "Naive Bayes",
             "logistic_regression_word_tfidf": "Logistic reg., words",
             "logistic_regression_char_tfidf": "Logistic reg., characters",
             "linear_svm_word_and_char_tfidf": "Linear SVM"}
    topic = bars([(names[k], m["macro_f1"], f'{m["macro_f1"]:.3f}', "#0f4c5c") for k, m in p["models"].items()], 1)
    alarms = bars([("Length contrast", ours["false_alarm_rate"], pct(ours["false_alarm_rate"]), "#0f4c5c"),
                   ("Edit distance", base["false_alarm_rate"], pct(base["false_alarm_rate"]), "#9aa5a9")], .14)
    c = R["context"]
    cf, cc = c["systems"]["frequency"], c["systems"]["context"]
    found = bars([("Neighbouring words", cc["all"]["detection_recall"], pct(cc["all"]["detection_recall"]), "#0f4c5c"),
                  ("Word counts", cf["all"]["detection_recall"], pct(cf["all"]["detection_recall"]), "#9aa5a9")], 1)
    quiet = bars([("Neighbouring words", cc["all"]["false_alarm_rate"], pct(cc["all"]["false_alarm_rate"]), "#0f4c5c"),
                  ("Word counts", cf["all"]["false_alarm_rate"], pct(cf["all"]["false_alarm_rate"]), "#9aa5a9")], .14)
    real = bars([("Neighbouring words", cc["real_word_errors"]["detection_recall"], pct(cc["real_word_errors"]["detection_recall"]), "#0f4c5c"),
                 ("Word counts", cf["real_word_errors"]["detection_recall"], pct(cf["real_word_errors"]["detection_recall"]), "#9aa5a9")], 1)
    lang = "".join(f"<tr><td>{n}</td><td>{pct(v['naive_bayes']['accuracy'])}</td><td>{pct(v['logistic_regression']['accuracy'])}</td></tr>"
                   for n, v in l["by_snippet_length"].items())
    return f"""<!doctype html><meta charset="utf-8"><style>
@page{{size:594mm 841mm;margin:0}}*{{box-sizing:border-box}}body{{margin:0;width:594mm;height:841mm;overflow:hidden;font:23pt/1.45 'Segoe UI',sans-serif;color:#14232a;background:#f7f6f2}}
header{{background:#0f4c5c;color:#fff;padding:22mm 24mm;display:flex;gap:14mm;align-items:center}}header svg{{width:46mm;height:46mm;border:2px solid #fff;border-radius:11mm}}
h1{{font-size:76pt;margin:0;line-height:1.05}}header p{{margin:3mm 0 0;font-size:27pt}}
main{{column-count:2;column-gap:14mm;padding:14mm 24mm}}section{{background:#fff;border:1px solid #dcd9d0;border-radius:5mm;padding:8mm 9mm;margin-bottom:9mm;break-inside:avoid}}
h2{{font-size:33pt;color:#0f4c5c;margin:0 0 4mm;border-bottom:3px solid #f2a93b;padding-bottom:2mm}}p{{margin:0 0 3mm}}ul{{margin:0;padding-left:8mm}}
.big{{font-size:68pt;font-weight:700;color:#0f4c5c;line-height:1}}.bar{{display:flex;align-items:center;gap:4mm;margin:2.5mm 0;font-size:21pt}}
.bar span{{width:82mm}}.bar i{{display:block;height:8mm;border-radius:1.5mm}}table{{width:100%;border-collapse:collapse}}td,th{{border-bottom:1px solid #ddd;padding:2mm;text-align:left}}
footer{{position:absolute;bottom:0;width:100%;background:#0f4c5c;color:#fff;padding:7mm 24mm;font-size:18pt}}</style>
<header>{logo}<div><h1>OromoNLP</h1><p>An open-source natural language processing toolkit for Afaan Oromoo</p><p>Tulu Wario Kimo</p></div></header>
<main>
<section><h2>Problem</h2><p>In Qubee, letter length changes meaning: <b>lafa</b> (earth), <b>laafaa</b> (soft). Tools built for English know nothing about this, and may split the apostrophe (hudhaa) as punctuation.</p>
<p><b>Question:</b> can a light tool catch length mistakes, including those that spell another real word?</p></section>
<section><h2>Data</h2><p><span class="big">{t['words']:,}</span><br>words in {t['documents']:,} Afaan Oromoo Wikipedia articles (CC BY-SA 4.0), each traceable to its source.</p>
<p>{t['words_with_hudhaa_percent']}% of words contain hudhaa.</p></section>
<section><h2>Method</h2><ul><li>Group words that differ only in length: <b>laafaa → lafa</b></li>
<li>Score each form with the word before and after it</li><li>Split by article: train, development, test</li>
<li>Compare with word counts alone and with edit distance</li></ul></section>
<section><h2>Main result: errors detected</h2>{found}<h2 style="margin-top:6mm">False alarms (lower is better)</h2>{quiet}
<p>{c['cases']:,} <b>synthetic</b> errors in held-out articles. On unseen news text: {pct(c['news_domain']['context']['detection_recall'])} detected, {pct(c['news_domain']['context']['false_alarm_rate'])} false alarms.</p></section>
<section><h2>Mistakes that spell another real word</h2>{real}<p>A dictionary accepts these. The neighbours show they do not fit.</p></section>
<section><h2>Tools built on it</h2><p>Spelling helper · practice quiz for students · translation checklist · tokenizer, cleaner and analyzer. No server: text stays on the device.</p></section>
<section><h2>News topics (macro F1)</h2>{topic}<p>MasakhaNEWS Oromo, {p['sizes']['test']} test articles, five topics.</p></section>
<section><h2>Language identification</h2><table><tr><th>Characters</th><th>Naive Bayes</th><th>Logistic reg.</th></tr>{lang}</table><p>Afaan Oromoo, Somali, Amharic, English.</p></section>
<section><h2>Demo</h2><p>The example has one deliberate mistake, <b>barnota</b> for <b>barnoota</b>:</p><p style="background:#f7f6f2;border-radius:3mm;padding:5mm">Barattoonni mana barumsaa keenyaa har'a <span style="background:#ffd9d4;border-bottom:4px solid #b3261e">barnota</span> isaanii eegalan.</p></section>
<section><h2>Limits and next steps</h2><ul><li>Errors are synthetic; speaker review is pending</li><li>One encyclopedic source; one word of context each side</li><li>Next: real learner errors, a classroom trial, morphology</li></ul></section>
</main>
<footer>Demo: tuluwkimo-cmd.github.io/oromonlp · Code and report: github.com/tuluwkimo-cmd/oromonlp</footer>"""


def main():
    (ROOT / "deliverables").mkdir(exist_ok=True)
    report = markdown((ROOT / "docs/research_report.md").read_text(encoding="utf-8"))
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page()
        page.set_content(f"<!doctype html><meta charset='utf-8'><style>{REPORT_CSS}</style>{report}")
        page.pdf(path=str(ROOT / "docs/OromoNLP_Report.pdf"), format="A4",
                 margin={"top": "18mm", "bottom": "18mm", "left": "18mm", "right": "18mm"},
                 display_header_footer=True, header_template="<span></span>",
                 footer_template='<div style="font-size:8px;width:100%;text-align:center"><span class="pageNumber"></span></div>')
        page.set_viewport_size({"width": 2245, "height": 3179})
        page.set_content(poster())
        page.pdf(path=str(ROOT / "docs/OromoNLP_Poster.pdf"), width="594mm", height="841mm", print_background=True)
        page.screenshot(path=str(ROOT / "deliverables/poster_preview.png"), scale="css")
        browser.close()
    print("report and poster written")


if __name__ == "__main__":
    main()
