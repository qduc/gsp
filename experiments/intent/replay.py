"""Recreate recorded bytes. Only --browser runs the reviewed stopwatch."""

import argparse
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from artifact import materialize, verify_artifact
from intent import compile_intent
from reader import read_package
from reports import evaluate, file_digest, read_report

BRIEF = "Use GSP and build me a stopwatch"
REVIEWED = "sha256:8a7f780d6bf0ee6d9b7c19dbb95b17b312f9ab1e13adf424c315456b15e35849"


def check_browser(archive):
    """Test only the explicitly reviewed archived bytes in an offline context."""
    from playwright.sync_api import sync_playwright

    if file_digest(archive) != REVIEWED:
        raise ValueError("Unexpected bytes. Review the new app before authorizing execution.")
    with TemporaryDirectory() as extracted, sync_playwright() as pw:
        with ZipFile(archive) as bundle:
            bundle.extractall(extracted)
        origin = "http://127.0.0.1:8173/"
        allowed = {origin + name: Path(extracted) / name
                   for name in ("index.html", "stopwatch.js", "stopwatch.css")}
        unexpected = []

        def route(request):
            if request.request.url in allowed and request.request.method == "GET":
                request.fulfill(path=allowed[request.request.url])
            else:
                unexpected.append(request.request.url)
                request.abort()

        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
        try:
            context = browser.new_context(offline=True, service_workers="block")
            context.route("**/*", route)
            page = context.new_page()
            page.on("pageerror", lambda error: unexpected.append(str(error)))
            page.set_default_timeout(5000)
            # Only the monotonic clock is controlled. The app renders on real frames.
            page.add_init_script("window.testTime=0; performance.now=()=>window.testTime")
            page.goto(origin + "index.html")

            def expect_time(millis, minutes, seconds, hundredths):
                page.evaluate("t => window.testTime=t", millis)
                page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                actual = [page.locator("#" + name).inner_text() for name in ("minutes", "seconds", "hundredths")]
                if actual != [minutes, seconds, hundredths]:
                    raise ValueError(f"at {millis}ms the stopwatch showed {actual}")

            expect_time(1250, "00", "00", "00")
            page.get_by_role("button", name="Start").click()
            expect_time(3250, "00", "02", "00")
            print("TEST-1 pass. Idle at zero, then two seconds elapsed.")
            page.get_by_role("button", name="Stop").click()
            expect_time(6250, "00", "02", "00")
            print("TEST-2 pass. The stopped time held for another three seconds.")
            page.get_by_role("button", name="Resume").press("Space")
            expect_time(64320, "01", "00", "07")
            page.get_by_role("button", name="Reset").click()
            expect_time(66000, "00", "00", "00")
            if unexpected:
                raise ValueError(f"unexpected browser activity {unexpected}")
            print(f"Keyboard resume, minute rollover and reset also passed in Chromium {browser.version}.")
        finally:
            browser.close()


def replay(output, browser):
    source = [{"id": "B1", "text": BRIEF}]
    trace = compile_intent(source, read_report(HERE / "intent.json"), output)
    package = read_package(output / "package")
    if trace.get("snapshot") != package.snapshot:
        raise ValueError("the contract did not compile as recorded")
    build = output / "build"
    build.mkdir()
    metadata = materialize(build, {"entrypoint": "index.html", "launch": "Open index.html in a browser."},
                           source=HERE / "app")
    verify_artifact(build, metadata)
    archive = build / "artifact.zip"
    report = read_report(HERE / "report.json")
    verdict = evaluate(package, report, selections={}, artifact=archive)
    if verdict["required"] != "pass" or metadata["source"] != report["source"]:
        raise ValueError("the recorded source or required verdict changed")
    print(f"Package {package.snapshot}\nArtifact {metadata['artifact']}")
    print("Recorded report matched. This comparison does not run the app.")
    if browser:
        check_browser(archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="keep the package and app in a new directory")
    parser.add_argument("--browser", action="store_true", help="execute reviewed bytes in local Chromium")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(mode=0o700)
        replay(args.output, args.browser)
    else:
        with TemporaryDirectory() as tmp:
            replay(Path(tmp), args.browser)
