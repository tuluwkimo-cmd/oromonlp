"""Open the built demo in a real browser, use every tool and fail on any error.

    python scripts/check_site.py            (needs: pip install playwright, and Microsoft Edge)
"""
import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT / "site"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/"


def main(url=None, shots=None):
    url = url or serve()
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        for name, size in (("desktop", (1280, 800)), ("mobile", (375, 812))):
            page = browser.new_page(viewport={"width": size[0], "height": size[1]})
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: m.type == "error" and errors.append(m.text))
            page.goto(url)
            page.wait_for_function("document.querySelector('#status').textContent.startsWith('Ready')", timeout=120000)
            for view in ("home", "process", "tokenize", "analyze", "spelling", "practice", "translation", "language",
                         "dataset", "experiments", "research", "docs", "about"):
                page.goto(url + "#" + view)
                page.wait_for_timeout(250)
                if page.locator("[data-demo]").count():
                    page.click("[data-demo]")
                    page.wait_for_selector("#out .card", timeout=20000)
                    if page.locator("#err").inner_text():
                        errors.append(f"{view}: {page.locator('#err').inner_text()}")
                    page.click("[data-clear]")
                    page.click("[data-run]")
                    if "enter some text" not in page.locator("#err").inner_text():
                        errors.append(f"{view}: no message for empty input")
                    page.click("[data-demo]")
                    page.wait_for_selector("#out .card")
                if view == "practice":
                    page.wait_for_selector("[data-choice]")
                    page.locator("[data-choice]").first.click()
                    page.wait_for_selector("[data-next]")
                    if "Score:" not in page.locator("#score").inner_text():
                        errors.append("practice: no score")
                    page.click("[data-next]")
                wide = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                if wide > 1:
                    errors.append(f"{view} ({name}) scrolls sideways by {wide}px")
                if shots:
                    page.screenshot(path=f"{shots}/{name}-{view}.png", full_page=True)
                print("checked", name, view, flush=True)
            page.close()
        browser.close()
    print("ERRORS:" if errors else "no errors", *errors, sep="\n")
    return 1 if errors else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    raise SystemExit(main(args[0] if args and args[0] else None, args[1] if len(args) > 1 else None))
