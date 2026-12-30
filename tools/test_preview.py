"""Data-only tests for the private comparison page."""

from base64 import b64decode, b64encode
from hashlib import sha256
from html.parser import HTMLParser
import unittest
import xml.etree.ElementTree as ET

import preview
from preview import InvalidPreview


def drawing(content='<rect width="100%" height="100%" rx="8" fill="#f8fafc"/>', box="0 0 600 300"):
    return f'<svg xmlns="{preview.SVG_NAMESPACE}" viewBox="{box}">{content}</svg>'


def comparison(svg=None):
    return {
        "question": "Which feels closer?",
        "views": [
            {"label": "Pick seats", "alt": "A map of available seats", "svg": drawing() if svg is None else svg},
            {"label": "Join a queue", "alt": "People waiting their turn",
             "svg": drawing('<circle cx="30" cy="30" r="10" fill="#b23"/>')},
        ],
    }


class Tags(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.elements = []
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        self.elements.append((tag, dict(attributes)))

    def all(self, tag):
        return [attributes for name, attributes in self.elements if tag == name]


class PreviewTests(unittest.TestCase):
    def test_renders_escaped_text_and_inert_svg_with_native_choices(self):
        svg = drawing(
            '<g transform="translate(16 5) scale(.8)" font-family="system-ui, sans-serif">'
            '<path d="M0 0L20.5-2z" fill="rgb(12 18 50 / 50%)"/>'
            '<text x="10" y="40" font-weight="700">Café &amp; tea'
            '<tspan dx="8" fill="#135">→</tspan></text></g>'
        )
        value = comparison(svg)
        value["question"] = "</legend><script>bad</script> Which?"
        value["views"][0]["label"] = "<b>Pick seats</b>"
        value["views"][0]["alt"] = 'A "map" onerror="no" & seats'
        value["views"].append({"label": "Reserve later", "alt": "A calendar", "svg": drawing()})
        page = preview.render(value).decode("utf-8")
        actual = Tags(page)

        self.assertTrue(page.startswith("<!doctype html>"))
        self.assertIn("&lt;/legend&gt;&lt;script&gt;bad&lt;/script&gt; Which?", page)
        self.assertIn("&lt;b&gt;Pick seats&lt;/b&gt;", page)
        for tag in ("script", "form", "iframe", "svg", "link", "base"):
            self.assertEqual(actual.all(tag), [])
        self.assertEqual(
            [(item["type"], item["name"], "checked" in item) for item in actual.all("input")],
            [("radio", "view", True), ("radio", "view", False), ("radio", "view", False)],
        )
        self.assertEqual(
            [item["id"] for item in actual.all("input")],
            [label["for"] for label in actual.all("label")],
        )

        images = actual.all("img")
        self.assertEqual([item["id"] for item in images], [item["aria-controls"] for item in actual.all("input")])
        self.assertEqual([p["id"] for p in actual.all("p") if p.get("aria-hidden")],
                         [item["aria-describedby"] for item in actual.all("input")])
        self.assertEqual(images[0]["alt"], value["views"][0]["alt"])
        self.assertNotIn("onerror", images[0])
        for image in images:
            prefix, data = image["src"].split(",", 1)
            self.assertEqual(prefix, "data:image/svg+xml;base64")
            root = ET.fromstring(b64decode(data, validate=True))
            self.assertEqual(root.tag, f"{{{preview.SVG_NAMESPACE}}}svg")
            self.assertEqual(root.attrib["viewBox"], "0 0 600 300")
        self.assertIn(b"Caf\xc3\xa9 &amp; tea", b64decode(images[0]["src"].split(",", 1)[1]))

    def test_policy_allows_only_the_fixed_css_and_data_images(self):
        page = preview.render(comparison()).decode("utf-8")
        css = page.split("<style>", 1)[1].split("</style>", 1)[0]
        self.assertTrue(css.startswith(":root {"))
        self.assertIn("color-scheme: light dark;", css.split("}", 1)[0])
        digest = b64encode(sha256(css.encode("utf-8")).digest()).decode("ascii")
        policies = [item["content"] for item in Tags(page).all("meta")
                    if item.get("http-equiv") == "Content-Security-Policy"]
        self.assertEqual(policies, [
            "default-src 'none'; img-src data:; "
            f"style-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'",
        ])

    def test_rejects_bad_questions_and_view_shapes(self):
        for value in (None, [], {}, dict(comparison(), extra=True), dict(comparison(), views={}),
                      dict(comparison(), views=comparison()["views"][:1]),
                      dict(comparison(), views=comparison()["views"] * 2)):
            with self.subTest(value=value), self.assertRaises(InvalidPreview):
                preview.render(value)
        for question in (None, "", "a\nb", "\ud800", "x" * (preview.MAX_QUESTION + 1)):
            with self.subTest(question=question), self.assertRaisesRegex(InvalidPreview, "question"):
                preview.render(dict(comparison(), question=question))
        for field, content in (("label", " "), ("alt", "\x00"), ("svg", 72),
                               ("alt", "x" * (preview.MAX_ALT + 1)), ("onclick", "never")):
            value = comparison()
            value["views"][1][field] = content
            with self.subTest(field=field), self.assertRaisesRegex(InvalidPreview, "view 2"):
                preview.render(value)
        value = comparison()
        value["views"][1]["label"] = " pick SEATS "
        with self.assertRaisesRegex(InvalidPreview, "distinct"):
            preview.render(value)

    def test_new_labels_or_order_do_not_make_new_drawings(self):
        same = comparison()
        same["views"][0]["svg"] = same["views"][1]["svg"]
        with self.assertRaisesRegex(InvalidPreview, "distinct drawings"):
            preview.render(same)
        repeated = comparison()
        repeated["views"].reverse()
        repeated["views"][0].update(label="New name", alt="New description")
        repeated["views"][1]["svg"] = repeated["views"][1]["svg"].replace("><", ">\n  <")
        with self.assertRaisesRegex(InvalidPreview, "different example"):
            preview.render(repeated, previous=comparison())

    def test_rejects_markup_and_external_references(self):
        for markup in (
            drawing(""),
            drawing().replace("<", "\x00<"),
            '<?xml-stylesheet href="https://example.com/test.css"?>' + drawing(),
            '<!DOCTYPE svg [<!ENTITY bad SYSTEM "file:///tmp/secret">]>' + drawing("<text>&bad;</text>"),
            drawing("<!-- comment -->"),
            drawing("<![CDATA[unexpected]]>"),
            drawing("<script>bad()</script>"),
            drawing('<rect onclick="bad()" width="60"/>'),
            drawing('<style>@import "https://example.com/test.css";</style>'),
            drawing('<rect style="fill: url(https://example.com/a)" width="60"/>'),
            drawing('<rect fill="u&#114;l(https://example.com/a)" width="60"/>'),
            drawing('<image href="https://example.com/a"/>'),
            drawing('<a href="https://example.com/a"><rect width="60"/></a>'),
            drawing('<use xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="file:///tmp/secret"/>'),
            drawing('<foreignObject><div xmlns="http://www.w3.org/1999/xhtml"/></foreignObject>'),
            drawing('<path d="M0 0L0 NaN"/>'),
            drawing('<g><text><rect width="60"/></text></g>'),
            drawing('<g><rect width="60">unexpected</rect></g>'),
            drawing('<g><rect width="60"/>unexpected</g>'),
            drawing("<g>"),
            '<svg viewBox="0 0 600 300"><rect width="60"/></svg>',
            f'<svg xmlns="{preview.SVG_NAMESPACE}"><rect width="60"/></svg>',
        ):
            with self.subTest(markup=markup), self.assertRaisesRegex(InvalidPreview, "view 1"):
                preview.render(comparison(markup))

    def test_rejects_oversized_and_pathological_drawings(self):
        for name, svg in {
            "zero viewbox": drawing(box="0 0 600 0"),
            "oversized viewbox": drawing(box=f"0 0 {preview.MAX_DIMENSION + 1} 300"),
            "length out of bounds": drawing('<line x1="1e8000" x2="0"/>'),
            "number of nodes": drawing("<rect/>" * preview.MAX_ELEMENTS),
            "deep groups": drawing("<g>" * preview.MAX_DEPTH + "<rect/>" + "</g>" * preview.MAX_DEPTH),
            "single path complexity": drawing('<path d="M ' + '1 1 ' * 1600 + '"/>'),
            "size in bytes": drawing("<text>" + "é" * (preview.MAX_SVG_BYTES // 2) + "</text>"),
        }.items():
            with self.subTest(name=name), self.assertRaisesRegex(InvalidPreview, "view 1"):
                preview.render(comparison(svg))


if __name__ == "__main__":
    unittest.main()
