"""Playwright replay of the reviewed default Reading List. TEST-8 still needs a human."""

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ARTIFACT = Path(__file__).with_name("index.html")
REVIEWED = "4fc2347b7e1404d3690bace187714ba2a388a44f70b6fe64a1cde3228fea065e"


def exercise(browser, origin, profile):
    requests, denied, errors = [], [], []

    def intercept(route):
        url = route.request.url
        if url == origin + "/" and route.request.method == "GET":
            requests.append(url)
            route.continue_()
        else:
            denied.append(url)
            route.abort()

    def launch():
        context = browser.launch_persistent_context(
            profile, executable_path=shutil.which("chromium"), headless=True,
            service_workers="block", args=["--disable-background-networking",
                                            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
        )
        context.route("**/*", intercept)
        context.set_default_timeout(4000)
        page = context.pages[0]
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(origin)
        return context, page

    def clear():
        page.evaluate("localStorage.clear()")
        page.reload()

    def add(*titles):
        for text in titles:
            page.locator("#title").fill(text)
            page.keyboard.press("Enter")

    def rows(*expected):
        expect(page.locator(".entry-title")).to_have_text([name for name, _ in expected])
        expect(page.locator(".entry-status")).to_have_text([state for _, state in expected])

    def toggle(position):
        page.locator("[data-toggle]").nth(position).click()

    def choose(label):
        page.locator("#filters").get_by_text(label, exact=True).click()

    def answer(label):
        page.get_by_role("dialog").get_by_role("button", name=label, exact=True).click()
        expect(page.locator("dialog")).to_be_hidden()

    ctx, page = launch()
    try:
        # TEST-6 starts with an entirely new profile.
        rows()
        add("Memo", "Notes", "Draft")
        toggle(1)
        page.locator("[data-remove]").first.click()
        answer("Remove")
        page.reload()
        rows(("Notes", "Read"), ("Draft", "Unread"))
        ctx.close()
        ctx, page = launch()
        rows(("Notes", "Read"), ("Draft", "Unread"))
        print("TEST-6 pass: persisted across browser restart")

        clear()
        add("   ")
        rows()
        expect(page.locator("#title-error")).to_be_visible()
        expect(page.locator("#title-error")).to_have_text("Enter a title to add.")
        add(" Diary  ", "<em>Draft</em>", "Diary")
        rows(("Diary", "Unread"), ("<em>Draft</em>", "Unread"), ("Diary", "Unread"))
        expect(page.locator("#list em")).to_have_count(0)
        print("TEST-2 pass: empty input, trimming, literal titles and duplicates")

        clear()
        add("Diary", "Diary")
        toggle(1)
        rows(("Diary", "Unread"), ("Diary", "Read"))
        toggle(1)
        rows(("Diary", "Unread"), ("Diary", "Unread"))
        print("TEST-3 pass: targeted status changes")

        toggle(1)
        page.locator("[data-remove]").nth(1).click()
        rows(("Diary", "Unread"), ("Diary", "Read"))
        answer("Cancel")
        rows(("Diary", "Unread"), ("Diary", "Read"))
        page.locator("[data-remove]").nth(1).click()
        answer("Remove")
        rows(("Diary", "Unread"))
        print("TEST-4 pass: cancellation and confirmation")

        clear()
        add("Memo", "Notes", "Draft")
        toggle(1)
        choose("Read")
        page.reload()
        expect(page.get_by_role("radio", name="All")).to_be_checked()
        all_rows = (("Memo", "Unread"), ("Notes", "Read"), ("Draft", "Unread"))
        rows(*all_rows)
        choose("Read")
        rows(all_rows[1])
        choose("Unread")
        rows(all_rows[0], all_rows[2])
        choose("All")
        rows(*all_rows)
        choose("Unread")
        toggle(1)
        rows(all_rows[0])
        choose("Read")
        rows(all_rows[1], ("Draft", "Read"))
        toggle(1)
        rows(all_rows[1])
        choose("All")
        rows(*all_rows)
        print("TEST-5 pass: initial filter, live filtering and insertion order")

        clear()
        add("Memo", "Notes")
        baseline = (("Memo", "Unread"), ("Notes", "Unread"))
        page.evaluate("""() => {
            window.originalWrite = Storage.prototype.setItem
            Storage.prototype.setItem = () => { throw new DOMException('full', 'QuotaExceededError') }
        }""")
        toggle(0)
        rows(*baseline)
        expect(page.locator(".entry .error").first).to_be_visible()
        expect(page.locator(".entry .error").first).to_contain_text("save")
        page.locator("[data-remove]").nth(1).click()
        answer("Remove")
        rows(*baseline)
        expect(page.locator(".entry .error").nth(1)).to_be_visible()
        expect(page.locator(".entry .error").nth(1)).to_contain_text("save")
        add("Draft")
        rows(*baseline)
        expect(page.locator("#title-error")).to_be_visible()
        expect(page.locator("#title-error")).to_contain_text("save")
        expect(page.locator("#title")).to_have_value("Draft")
        page.evaluate("() => { Storage.prototype.setItem = window.originalWrite }")
        page.keyboard.press("Enter")
        rows(*baseline, ("Draft", "Unread"))
        print("TEST-7 pass: three failed writes preserved state and retry added one row")

        # Partial TEST-8 evidence only. No synthetic event is a human review.
        clear()
        add("One", "Two")
        page.keyboard.type("Three")
        for key in ("Enter", "Tab", "Tab", "ArrowRight", "Tab", "Enter"):
            page.keyboard.press(key)
        rows(("Two", "Unread"), ("Three", "Unread"))
        expect(page.get_by_role("button", name="Mark read: Two, entry 2")).to_be_focused()
        for key in ("Shift+Tab", "ArrowLeft", "Tab", "Tab", "Enter"):
            page.keyboard.press(key)
        expect(page.get_by_role("button", name="Cancel")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("dialog")).to_be_hidden()
        for key in ("Enter", "Tab", "Enter"):
            page.keyboard.press(key)
        expect(page.locator("dialog")).to_be_hidden()
        rows(("Two", "Unread"), ("Three", "Unread"))
        expect(page.get_by_role("button", name="Mark read: Two, entry 1")).to_be_focused()
        print("TEST-8 blocked: keyboard and role probes completed, human review outstanding")
        if denied or errors or not requests:
            raise RuntimeError(f"Unexpected browser conditions: {denied!r}, {errors!r}")
        print(f"TEST-1 browser portion: {len(requests)} local document requests, no others")
    finally:
        ctx.close()


def main():
    data = ARTIFACT.read_bytes()
    if hashlib.sha256(data).hexdigest() != REVIEWED:
        raise ValueError("Artifact changed since review")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as engines, tempfile.TemporaryDirectory() as profile:
                exercise(engines.chromium, f"http://127.0.0.1:{server.server_port}", profile)
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
