"""Render the reviewed Markdown tree for offline reading. No server or publishing."""

import argparse
import html
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

from skill import ticket_preview

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ("spec", "rfcs", "docs", "packages", "conformance", "experiments", "schemas", "site", "tools")
NAV = {
    "Start": [("Overview", "README.md"), ("Build with an agent", "docs/build.md"),
              ("Try the tools", "tools/README.md"),
              ("Specification", "spec/0.1/README.md")],
    "Core 0.1": [("Model", "rfcs/0000-model.md"), ("Format", "rfcs/0001-format.md"),
                 ("Requirements", "rfcs/0002-requirements.md"),
                 ("Configuration", "rfcs/0003-configuration.md"),
                 ("Verification", "rfcs/0004-verification.md"), ("Trust", "rfcs/0008-trust.md")],
    "Implementation": [("Schemas", "schemas/0.1/README.md"), ("Conformance", "conformance/README.md"),
                       ("Report profile", "rfcs/0007-provenance.md"),
                       ("Reader study", "experiments/reader/README.md"),
                       ("CLI pilot", "experiments/line-tally/README.md"),
                       ("Browser pilot", "experiments/reading-list/README.md")],
    "Project": [("Review guide", "docs/review.md"), ("Review record", "docs/review-record.md"), ("Governance", "GOVERNANCE.md"),
                ("Licensing", "LICENSING.md"), ("Publication", "docs/release.md")],
}
MARK = """<svg viewBox="0 0 36 38" aria-hidden="true">
<path fill="#ac3d21" d="M18 0 35 9 18 18 1 9Z"/>
<path fill="#155347" d="m1 13 15 8v16L1 29ZM35 13l-15 8v16l15-8Z"/>
<path fill="#faf9f4" d="m26 18 3-1.7v6L26 24Z"/></svg>"""


def documents():
    yield from sorted(ROOT.glob("*.md"))
    for section in SECTIONS:
        for directory, subdirs, names in os.walk(ROOT / section):
            subdirs[:] = sorted(d for d in subdirs if d != "node_modules" and not d.startswith("."))
            for name in sorted(names):
                if name.endswith(".md"):
                    yield Path(directory) / name


def output_path(rel):
    if rel == Path("README.md"):
        return Path("overview.html")
    if rel.name == "README.md":
        return rel.with_name("index.html")
    if rel.suffix == ".md":
        return rel.with_suffix(".html")
    if rel.suffix in (".yaml", ".json", ".txt", ".css"):
        return rel
    if rel.suffix in (".py", ".rb", ".html", ".cjs", ".js"):
        return Path(str(rel) + ".txt")
    raise ValueError(f"Unsupported source link {rel}")


def source_revision():
    # Git substitutes the marker in source archives. A development build with
    # pending changes must not attribute them to the previous commit.
    marker = (ROOT / "site/revision.txt").read_text(encoding="ascii").strip()
    if re.fullmatch("[0-9a-f]{40,64}", marker):
        return marker
    if (ROOT / ".git").exists():
        if not subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT):
            return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    return "unversioned preview"


def frame(title, prefix, body, revision):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{html.escape(title)} · GSP 0.1</title>
<link rel="stylesheet" href="{prefix}site/style.css"></head><body>
<a class="skip" href="#main">Skip to content</a>
<header><div class="wrap top">
<a class="brand" href="{prefix}index.html" aria-label="GSP draft home">{MARK}GSP <span>Draft 0.1</span></a>
<nav class="nav" aria-label="Main">
<a href="{prefix}spec/0.1/index.html">Specification</a>
<a href="{prefix}index.html#examples">Examples</a>
<a href="{prefix}index.html#evidence">Evidence</a>
<a href="https://github.com/qduc/gsp">GitHub →</a></nav></div></header>
{body}
<footer class="doc-foot"><div class="wrap foot"><span>Generative Software Package · Draft 0.1 · <a href="{prefix}REVISION.txt">{revision[:12] if len(revision) >= 40 else revision}</a></span>
<a href="{prefix}GOVERNANCE.html">Governance</a><a href="{prefix}LICENSING.html">Licensing</a>
<a href="{prefix}SECURITY.html">Security</a><a href="{prefix}docs/review.html">Review</a></div></footer>
</body></html>
"""


def sidebar(source, prefix):
    groups = []
    for group, pages in NAV.items():
        rows = []
        for title, link in pages:
            current = ' aria-current="page"' if Path(link) == source else ''
            rows.append(f'<a{current} href="{prefix}{output_path(Path(link))}">{title}</a>')
        groups.append(f'<section><h2>{group}</h2>{"".join(rows)}</section>')
    return '<nav class="sidebar" aria-label="Documentation">' + "".join(groups) + "</nav>"


def render(path, dst, revision):
    source = path.relative_to(ROOT)
    output = output_path(source)
    prefix = "../" * (len(output.parts) - 1)
    parser = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = parser.parse(path.read_text(encoding="utf-8"))
    title = None
    anchors = set()
    toc = []
    for idx, token in enumerate(tokens):
        if token.type == "heading_open":
            label = tokens[idx + 1].content
            slug = re.sub(r"[^\w -]", "", label.lower()).replace(" ", "-")
            if not slug or slug in anchors:
                raise ValueError(f"{source}: missing or duplicate heading {slug}")
            anchors.add(slug)
            token.attrSet("id", slug)
            if token.tag == "h1":
                if title:
                    raise ValueError(f"{source}: more than one title")
                title = label
            if token.tag == "h2":
                toc.append(f'<a href="#{slug}">{html.escape(label)}</a>')
        for child in token.children or []:
            if child.type != "link_open":
                continue
            target = urlsplit(child.attrGet("href"))
            if target.scheme in ("https", "http"):
                continue
            if target.scheme or target.netloc or target.query:
                raise ValueError(f"{source}: unsupported link {target}")
            if not target.path:
                continue
            file = (path.parent / unquote(target.path)).resolve(strict=True)
            rel = file.relative_to(ROOT)
            if not file.is_file() or any(p.startswith(".") or p == "node_modules" for p in rel.parts):
                raise ValueError(f"{source}: unexpected file {rel}")
            linked = output_path(rel)
            if rel.suffix != ".md":
                (dst / linked).parent.mkdir(exist_ok=True, parents=True)
                (dst / linked).write_bytes(file.read_bytes())
            link = os.path.relpath(linked, output.parent).replace(os.sep, "/")
            if target.fragment:
                link += "#" + target.fragment
            child.attrSet("href", link)

    if not title:
        raise ValueError(f"{source}: no title")
    content = parser.renderer.render(tokens, parser.options, {})
    content = content.replace("<table>", '<div class="table-wrap" tabindex="0"><table>').replace("</table>", "</table></div>")
    links = '<h2>On this page</h2>' + "".join(toc) if toc else ""
    body = f"""<div class="doc">{sidebar(source, prefix)}
<main id="main"><article><div class="label">GSP / CANDIDATE DRAFT</div>{content}</article></main>
<aside class="toc">{links}</aside></div>"""
    (dst / output).parent.mkdir(exist_ok=True, parents=True)
    (dst / output).write_text(frame(title, prefix, body, revision), encoding="utf-8")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError(f"duplicate HTML id {attrs['id']}")
            self.ids.add(attrs["id"])
        if "href" in attrs:
            self.targets.append(attrs["href"])


def verify(dst):
    pages = {}
    for page in dst.rglob("*.html"):
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        parser.close()
        pages[page.resolve()] = parser
    count = 0
    for page, parser in pages.items():
        for href in parser.targets:
            url = urlsplit(href)
            if url.scheme in ("https", "http"):
                continue
            target = (page.parent / unquote(url.path)).resolve() if url.path else page
            if not target.is_relative_to(dst.resolve()) or not target.is_file():
                raise ValueError(f"missing link {page.name}: {href}")
            if url.fragment and (target not in pages or unquote(url.fragment) not in pages[target].ids):
                raise ValueError(f"missing anchor {page.name}: {href}")
            count += 1
    print(f"Checked {len(pages)} pages and {count} local links")


def build(dst):
    dst.mkdir(parents=True, exist_ok=True)
    if any(dst.iterdir()):
        raise ValueError(f"Choose an empty output folder: {dst}")
    revision = source_revision()
    (dst / "REVISION.txt").write_text(revision + "\n", encoding="ascii")
    (dst / "site").mkdir()
    (dst / "site/style.css").write_bytes((ROOT / "site/style.css").read_bytes())
    home = (ROOT / "site/home.html").read_text(encoding="utf-8")
    (dst / "index.html").write_text(frame("Generative Software Package", "", home, revision), encoding="utf-8")
    (dst / "show-me.html").write_bytes(ticket_preview())
    for path in documents():
        render(path, dst, revision)
    verify(dst)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        with tempfile.TemporaryDirectory() as folder:
            build(Path(folder))
    else:
        build(args.output)
