"""Record the demo video from the real application (Edge, Playwright, ffmpeg).

    python scripts/record_video.py     -> deliverables/OromoNLP_demo.mp4 and demo_timing.json
"""
import base64
import html
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_site import ROOT, serve  # noqa: E402

OUT = ROOT / "deliverables"
SIZE = {"width": 1280, "height": 720}
OVERLAY = """(text) => { let c = document.getElementById('cap');
 if (!c) { c = document.createElement('div'); c.id = 'cap';
  c.style.cssText = 'position:fixed;left:0;right:0;bottom:0;background:rgba(10,30,38,.94);color:#fff;font:600 22px/1.4 Segoe UI,sans-serif;padding:14px 60px;text-align:center;z-index:99;border-top:4px solid #f2a93b';
  document.body.appendChild(c); document.body.style.paddingBottom = '130px'; }
 c.textContent = text; }"""


def card(title, lines, mono=False):
    body = "".join(f"<p>{html.escape(x) or '&nbsp;'}</p>" for x in lines)
    font = "20px/1.5 Consolas,monospace" if mono else "28px/1.6 Segoe UI,sans-serif"
    return (f"<!doctype html><meta charset='utf-8'><body style='margin:0;background:#0f4c5c;color:#fff;height:100vh;"
            f"display:flex;flex-direction:column;justify-content:center;padding:0 90px;font:{font}'>"
            f"<h1 style='font:700 46px Segoe UI,sans-serif;margin:0 0 24px'>{html.escape(title)}</h1>"
            f"<div style='white-space:pre-wrap'>{body.replace('<p>', '<p style=margin:4px_0>').replace('_', ' ')}</div></body>")


def main():
    OUT.mkdir(exist_ok=True)
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, capture_output=True, text=True)
    if tests.returncode:
        raise SystemExit("tests fail; fix them before recording")
    tool = subprocess.run([sys.executable, "-m", "oromonlp.cli", "tokenize", "Har'a kutaa 12ffaa barsiise."],
                          cwd=ROOT / "src", capture_output=True, text=True, encoding="utf-8").stdout.split("\n")
    context = json.loads((ROOT / "experiments/results/context.json").read_text(encoding="utf-8"))
    url = serve()
    timing = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        ctx = browser.new_context(viewport=SIZE)
        page = ctx.new_page()
        # Frames come from the browser's screencast; each arrives when the picture changes.
        raw = OUT / "raw"
        shutil.rmtree(raw, ignore_errors=True)
        raw.mkdir()
        frames = []
        cdp = ctx.new_cdp_session(page)

        def keep(event):
            path = raw / f"{len(frames):06d}.jpg"
            path.write_bytes(base64.b64decode(event["data"]))
            frames.append((path.name, event["metadata"]["timestamp"]))
            cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})

        cdp.on("Page.screencastFrame", keep)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1280, "maxHeight": 720})
        start = time.time()

        def say(text, seconds, show=True):
            timing.append({"at": round(time.time() - start), "seconds": seconds, "text": text})
            if show:
                page.evaluate(OVERLAY, text)
            page.wait_for_timeout(seconds * 1000)

        def go(view):
            page.goto(url + "#" + view)
            page.wait_for_timeout(600)

        def scroll(to, wait=1500):
            page.evaluate("y => window.scrollTo({top: y, behavior: 'smooth'})", to)
            page.wait_for_timeout(wait)

        def show_result():
            page.evaluate("document.querySelector('#out').scrollIntoView({behavior:'smooth', block:'center'})")

        page.set_content(card("OromoNLP", ["An open-source language toolkit for Afaan Oromoo", "Tulu Wario Kimo"]))
        say("OromoNLP is an open-source language toolkit for Afaan Oromoo, my home language.", 7, show=False)
        page.goto(url)
        page.wait_for_function("document.querySelector('#status').textContent.startsWith('Ready')", timeout=120000)
        say("While tutoring, I saw students confuse long vowels and doubled consonants. This project starts there.", 8)
        say("In Qubee, length changes meaning: lafa is earth, laafaa is soft.", 7)

        go("process")
        page.click("#in-process")
        page.keyboard.type("Har\u2019a   barattoonni    bu\u2019aa gaarii argatan.", delay=45)
        page.click("[data-run]")
        show_result()
        say("The processor cleans text with documented rules. The apostrophe, hudhaa, is a letter, so it is kept.", 10)
        go("tokenize")
        page.click("[data-demo]")
        show_result()
        say("The tokenizer keeps har'a whole, and knows that Dr. and A.L.I do not end a sentence.", 10)
        go("analyze")
        page.click("[data-wiki]")
        show_result()
        say("The analyzer computes words, sentences, frequencies and character distribution from your own text.", 6)
        scroll(1100)
        say("Results can be copied or exported.", 5)

        go("spelling")
        page.click("[data-demo]")
        show_result()
        say("The spelling helper finds two mistakes here. The first, barnota, is not the usual spelling.", 9)
        page.locator("mark.likely_error").last.click()
        page.evaluate("document.querySelector('#why').scrollIntoView({behavior:'smooth', block:'center'})")
        say("The second is harder. Lafaa is a real word, but before irratti the writer needs lafa.", 11)
        say("It reads the word before and after, suggests, and never rewrites your text.", 7)

        go("practice")
        page.wait_for_selector("[data-choice]")
        say("For students there is a practice quiz built from real sentences.", 6)
        page.locator("[data-choice]").first.click()
        page.locator("#feedback").scroll_into_view_if_needed()
        say("Each answer links to its source article. It is what the writer used, so learners may question it.", 8)

        go("translation")
        page.click("[data-demo]")
        show_result()
        say("I have also met bad translations. This checklist catches lost numbers, English left behind and loops.", 10)
        say("It cannot judge meaning, and it says so.", 5)

        go("language")
        page.click("#in-lang")
        page.keyboard.type("Barattoonni mana barumsaa deeman.", delay=40)
        page.click("[data-run]")
        show_result()
        say("Language identification separates Afaan Oromoo, Somali, Amharic and English.", 8)
        go("dataset")
        say("The corpus: 1,772 Wikipedia articles, about 600,000 words, each with its source and licence.", 9)
        scroll(500)

        go("experiments")
        page.wait_for_selector("table")
        r = context["systems"]
        say(f"The main result. Reading neighbouring words detects {100 * r['context']['all']['detection_recall']:.0f}% "
            f"of length errors, against {100 * r['frequency']['all']['detection_recall']:.0f}% for word counts, "
            "with fewer false alarms.", 11)
        def show(heading):
            y = page.locator("h2, h3", has_text=heading).first.evaluate("e => e.getBoundingClientRect().top + scrollY")
            scroll(y - 150)

        show("By kind of error")
        say("The biggest gain is on final vowels, which carry grammar: only the neighbours show the mistake.", 10)
        show("News text the model never saw")
        say("It also holds on news text the model never saw.", 7)
        show("More text helps")
        say("And it improves as the corpus grows.", 6)
        show("News topic classification")
        say("News topic classification reaches 89.8% accuracy with character features.", 8)

        passed = tests.stdout.strip().splitlines()[-1]
        page.set_content(card("Tested and reproducible", ["> pytest -q", passed, "",
                              "> oromonlp tokenize \"Har'a kutaa 12ffaa barsiise.\""] + tool, mono=True))
        say("Everything is tested. This is the real output of the test suite and the command line tool.", 10, show=False)
        page.set_content(card("Honest limits", ["The spelling errors in the tests were generated by a script.",
                              "Review by fluent speakers is still in progress.",
                              "The model reads one word on each side.", "",
                              "github.com/tuluwkimo-cmd/oromonlp", "tuluwkimo-cmd.github.io/oromonlp"]))
        say("Next: review by fluent speakers, real learner mistakes and a trial with students. Galatoomaa.", 12, show=False)
        finished = time.time()
        cdp.send("Page.stopScreencast")
        ctx.close()
        browser.close()
    mp4 = OUT / "OromoNLP_demo.mp4"
    listing = []
    for (name, shown), following in zip(frames, [t for _, t in frames[1:]] + [finished]):
        listing += [f"file '{name}'", f"duration {max(following - shown, 0.04):.3f}"]
    listing.append(f"file '{frames[-1][0]}'")
    (raw / "frames.txt").write_text("\n".join(listing), encoding="utf-8")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(raw / "frames.txt"), "-vf", "scale=1280:720", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "24", "-r", "25", "-movflags", "+faststart", str(mp4)], check=True)
    shutil.rmtree(OUT / "raw", ignore_errors=True)
    (OUT / "demo_timing.json").write_text(json.dumps(timing, indent=1), encoding="utf-8")
    probe = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(mp4)], capture_output=True, text=True).stderr
    print(next(x.strip() for x in probe.splitlines() if "Duration" in x), mp4.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
