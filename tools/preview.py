"""Render an offline visual comparison from a small subset of SVG."""

from base64 import b64encode
from hashlib import sha256
from html import escape
import re
import xml.etree.ElementTree as ET

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
SVG_PREFIX = f"{{{SVG_NAMESPACE}}}"
MAX_SVG_BYTES = 48 * 1024
MAX_ELEMENTS = 256
MAX_DEPTH = 12
MAX_DIMENSION = 2400
MAX_COORDINATE = 10000
MAX_QUESTION = 120
MAX_LABEL = 44
MAX_ALT = 180

NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
NUMBER_LIST = re.compile(rf"\s*{NUMBER}(?:[\s,]+{NUMBER})*\s*", re.ASCII)
LENGTH = re.compile(rf"({NUMBER})(?:px|%)?")
PATH_PART = re.compile(rf"{NUMBER}|[MmLlHhVvCcSsQqTtAaZz]|[\s,]+", re.ASCII)
COLOR = re.compile(r"#[0-9a-fA-F]{3,8}|[a-zA-Z]+|(?:rgba?|hsla?)\([0-9.,%/ +\-]+\)")
TRANSFORM = re.compile(r"(translate|scale|rotate|matrix|skewX|skewY)\(([^()]*)\)\s*,?\s*")
TRANSFORM_ARITY = {
    "translate": {1, 2}, "scale": {1, 2}, "rotate": {1, 3},
    "matrix": {6}, "skewX": {1}, "skewY": {1},
}

GEOMETRY = {
    "svg": {"width", "height", "viewBox"},
    "g": set(),
    "rect": {"x", "y", "width", "height", "rx", "ry"},
    "circle": {"cx", "cy", "r"},
    "ellipse": {"cx", "cy", "rx", "ry"},
    "line": {"x1", "y1", "x2", "y2"},
    "polyline": {"points"},
    "polygon": {"points"},
    "path": {"d"},
    "text": {"x", "y", "dx", "dy"},
    "tspan": {"x", "y", "dx", "dy"},
}
PAINT = {
    "fill", "stroke", "stroke-width", "opacity", "fill-opacity", "stroke-opacity",
    "fill-rule", "stroke-linecap", "stroke-linejoin", "transform",
}
FONT = {
    "font-family", "font-size", "font-weight", "font-style", "text-anchor",
    "dominant-baseline", "letter-spacing",
}
ENUMS = {
    "fill-rule": {"nonzero", "evenodd"},
    "stroke-linecap": {"butt", "round", "square"},
    "stroke-linejoin": {"miter", "round", "bevel"},
    "font-style": {"normal", "italic", "oblique"},
    "font-weight": {"normal", "bold", "bolder", "lighter", *(str(n) for n in range(100, 1000, 100))},
    "text-anchor": {"start", "middle", "end"},
    "dominant-baseline": {"auto", "middle", "central", "alphabetic", "hanging"},
}


class InvalidPreview(ValueError):
    """A sketch cannot be presented as an offline comparison."""


def instructions():
    return (
        "Keep the detailed contract in its structured fields. For a clear goal, emit it directly "
        "unless input.explore is true. "
        "When a reference could mean different products or the author is unsure, show contrasting "
        "outcomes with the same fictional data. Include a top-level preview only in a blocked reply. "
        "Ask at most one short question about the outcome in the author's language. "
        "No setup questions or personal data. "
        "Supply a preview object with question and views. Prefer 2 distinct views, at most 3, with label, alt, "
        f"and svg. Keep the question to {MAX_QUESTION} characters, distinct labels to {MAX_LABEL}, "
        f"and descriptions of what each scene shows to {MAX_ALT}. "
        'Use <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300">. '
        f"Each drawing can have up to {MAX_SVG_BYTES // 1024} KiB, {MAX_ELEMENTS} elements, "
        f"{MAX_DEPTH} levels and a {MAX_DIMENSION}×{MAX_DIMENSION} viewBox. "
        "Use g, rect, circle, ellipse, line, polyline, polygon, path and text, with tspan "
        "inside text. Use numeric geometry and attributes for fill, stroke, stroke-width, "
        "opacity, fill-opacity, stroke-opacity, fill-rule, stroke-linecap and stroke-linejoin. "
        "Colors may be named, hex, rgb or hsl. Use up to four standard transforms per element. "
        "For text, use font-family, font-size, font-weight, font-style, text-anchor, "
        "dominant-baseline and letter-spacing. "
        "Show one moment. Use a background fill, few words and large text "
        "(24px or larger for key details on a 600-wide scene). Use one short sentence "
        "per alt description, also shown on small screens. "
        "Use only these attributes. Omit SVG declarations, comments, custom entities, CSS, "
        "links, images, gradients and events."
    )


def _text(value, field, limit):
    if isinstance(value, str) and len(value) <= limit and value.strip():
        try:
            value.encode("utf-8")
        except UnicodeError:
            pass
        else:
            if not re.search(r"[\x00-\x1F\x7F-\x9F\u2028\u2029]", value):
                return value.strip()
    raise InvalidPreview(f"Preview {field} must be a single line of text up to {limit} characters.")


def _numbers(value, limit=MAX_COORDINATE):
    if NUMBER_LIST.fullmatch(value) is None:
        return []
    numbers = [float(number) for number in re.findall(NUMBER, value)]
    return numbers if all(abs(number) <= limit for number in numbers) else []


def _length(value, minimum=-MAX_COORDINATE, maximum=MAX_COORDINATE):
    match = LENGTH.fullmatch(value)
    return match is not None and minimum <= float(match[1]) <= maximum


def _transform(value):
    for _ in range(4):
        match = TRANSFORM.match(value)
        if match is None:
            return False
        name, parameters = match.groups()
        limit = 16 if name == "scale" else MAX_COORDINATE
        numbers = _numbers(parameters, limit)
        if len(numbers) not in TRANSFORM_ARITY[name]:
            return False
        if name == "matrix" and any(abs(number) > 16 for number in numbers[:4]):
            return False
        value = value[match.end():]
        if not value:
            return True
    return False


def _path(value):
    if not value or value[0] not in "Mm":
        return False
    end = 0
    for index, match in enumerate(PATH_PART.finditer(value)):
        if end != match.start() or index >= 3072:
            return False
        token = match[0]
        if token[0] in "+-.0123456789" and abs(float(token)) > MAX_COORDINATE:
            return False
        end = match.end()
    return end == len(value)


def _attribute(tag, name, value):
    if name == "viewBox":
        numbers = _numbers(value)
        return len(numbers) == 4 and all(1 <= dimension <= MAX_DIMENSION for dimension in numbers[2:])
    if name in {"width", "height"} and tag == "svg":
        return _length(value, 1, MAX_DIMENSION)
    if name in {"width", "height", "r", "rx", "ry", "stroke-width", "font-size"}:
        return _length(value, 0, MAX_DIMENSION)
    if name in {"fill", "stroke"}:
        return len(value) <= 64 and COLOR.fullmatch(value) is not None
    if name in {"opacity", "fill-opacity", "stroke-opacity"}:
        return re.fullmatch(NUMBER, value) is not None and 0 <= float(value) <= 1
    if name in ENUMS:
        return value in ENUMS[name]
    if name == "points":
        numbers = _numbers(value)
        minimum = 6 if tag == "polygon" else 4
        return minimum <= len(numbers) <= 512 and len(numbers) % 2 == 0
    if name == "d":
        return _path(value)
    if name == "transform":
        return _transform(value)
    if name == "font-family":
        return len(value) <= 100 and re.fullmatch(r"[a-zA-Z0-9 ,'\x22-]+", value) is not None
    return _length(value)


def _drawing(value, location):
    if not isinstance(value, str) or len(value) > MAX_SVG_BYTES:
        raise InvalidPreview(f"Preview {location} needs an SVG string up to {MAX_SVG_BYTES // 1024} KiB.")
    try:
        data = value.encode("utf-8")
    except UnicodeError as exc:
        raise InvalidPreview(f"Preview {location} needs UTF-8 SVG.") from exc
    if len(data) > MAX_SVG_BYTES:
        raise InvalidPreview(f"Preview {location} needs an SVG string up to {MAX_SVG_BYTES // 1024} KiB.")
    if b"\x00" in data or b"<!" in data or b"<?" in data:
        raise InvalidPreview(f"Preview {location} SVG cannot contain declarations, comments or processing instructions.")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise InvalidPreview(f"Preview {location} has malformed SVG ({exc}).") from exc
    if root.tag != SVG_PREFIX + "svg" or "viewBox" not in root.attrib:
        raise InvalidPreview(f'Preview {location} needs <svg xmlns="{SVG_NAMESPACE}" viewBox="0 0 600 300">.')
    if not len(root):
        raise InvalidPreview(f"Preview {location} SVG is empty.")

    pending = [(root, 1, None)]
    count = 0
    while pending:
        element, depth, parent = pending.pop()
        count += 1
        if depth > MAX_DEPTH or count > MAX_ELEMENTS:
            raise InvalidPreview(f"Preview {location} SVG exceeds {MAX_ELEMENTS} elements or {MAX_DEPTH} levels.")
        if not element.tag.startswith(SVG_PREFIX):
            raise InvalidPreview(f"Preview {location} must use elements in the SVG namespace.")
        tag = element.tag.removeprefix(SVG_PREFIX)
        if tag not in GEOMETRY or tag == "svg" and parent is not None:
            raise InvalidPreview(f"Preview {location} uses unsupported SVG element <{tag[:40]}>.")
        if (tag == "tspan" and parent not in {"text", "tspan"} or
                tag not in {"svg", "g", "text", "tspan"} and len(element)):
            raise InvalidPreview(f"Preview {location} has invalid SVG nesting at <{tag}>.")
        if parent in {"text", "tspan"} and tag != "tspan":
            raise InvalidPreview(f"Preview {location} should use only text and tspan inside SVG text.")
        allowed = GEOMETRY[tag] | PAINT
        if tag in {"svg", "g", "text", "tspan"}:
            allowed |= FONT
        for name, attribute in element.attrib.items():
            if name not in allowed:
                raise InvalidPreview(f"Preview {location} uses unsupported SVG attribute {name[:40]} on <{tag}>.")
            if not _attribute(tag, name, attribute.strip()):
                raise InvalidPreview(f"Preview {location} has an invalid SVG {name} value on <{tag}>.")
        if tag not in {"text", "tspan"} and (element.text or "").strip():
            raise InvalidPreview(f"Preview {location} should put drawing text inside <text>.")
        if parent not in {"text", "tspan"} and (element.tail or "").strip():
            raise InvalidPreview(f"Preview {location} should put drawing text inside <text>.")
        if tag not in {"text", "tspan"}:
            element.text = None
        if parent not in {"text", "tspan"}:
            element.tail = None
        element.attrib = dict(sorted(element.attrib.items()))
        element.tag = tag
        pending.extend((child, depth + 1, tag) for child in element)

    root.set("xmlns", SVG_NAMESPACE)
    return b64encode(ET.tostring(root, encoding="utf-8")).decode("ascii")


STYLES = """:root {
  color-scheme: light dark;
  --page: #edf1f7;
  --ink: #192940;
  --muted: #4b5c75;
  --surface: #fbfcff;
  --outline: #c4cedd;
  --selected: #183861;
  --selected-ink: #fff;
  --focus: #2563eb;
  font-family: system-ui, sans-serif;
  background: var(--page);
  color: var(--ink);
}
@media (prefers-color-scheme: dark) {
  :root {
    --page: #141d2b;
    --ink: #eef3fa;
    --muted: #adbbce;
    --surface: #202c3f;
    --outline: #52627a;
    --selected: #dbe8ff;
    --selected-ink: #132745;
    --focus: #a5c4ff;
  }
}
* { box-sizing: border-box; }
body { margin: 0; }
main { max-inline-size: 60rem; margin: auto; padding: clamp(1.1rem, 4vw, 3.4rem); }
.eyebrow { margin: 0 0 .65rem; color: var(--muted); font-size: .875rem; font-weight: 600; }
.hint { margin: 1rem 0 0; color: var(--muted); font-size: .95rem; }
fieldset { margin: 0; padding: 0; min-inline-size: 0; border: 0; }
legend {
  max-inline-size: 100%;
  padding: 0;
  font-size: clamp(1.55rem, 4vw, 2.4rem);
  font-weight: 720;
  line-height: 1.15;
  letter-spacing: -.03em;
  overflow-wrap: anywhere;
}
input {
  position: absolute;
  inline-size: 1px;
  block-size: 1px;
  clip-path: inset(50%);
  overflow: hidden;
}
.choices { display: flex; flex-wrap: wrap; gap: .55rem; margin-block: 1.1rem 1rem; }
label {
  max-inline-size: 100%;
  min-block-size: 2.75rem;
  display: grid;
  align-items: center;
  padding: .55rem .9rem;
  background: var(--surface);
  border: 1px solid var(--outline);
  border-radius: .55rem;
  cursor: pointer;
  overflow-wrap: anywhere;
  font-weight: 600;
}
#view-1:checked ~ .choices [for="view-1"],
#view-2:checked ~ .choices [for="view-2"],
#view-3:checked ~ .choices [for="view-3"] {
  color: var(--selected-ink);
  background: var(--selected);
  border-color: var(--selected);
}
#view-1:focus-visible ~ .choices [for="view-1"],
#view-2:focus-visible ~ .choices [for="view-2"],
#view-3:focus-visible ~ .choices [for="view-3"] {
  outline: 3px solid var(--focus);
  outline-offset: 2px;
}
.scenes {
  overflow: hidden;
  border: 1px solid var(--outline);
  border-radius: .85rem;
  background: var(--surface);
  box-shadow: 0 12px 36px #081d3b14;
}
.scenes img {
  display: none;
  inline-size: 100%;
  max-block-size: 68vh;
  object-fit: contain;
}
#view-1:checked ~ .scenes #scene-1,
#view-2:checked ~ .scenes #scene-2,
#view-3:checked ~ .scenes #scene-3 { display: block; }
.scenes p { display: none; margin: .85rem; line-height: 1.45; overflow-wrap: anywhere; }
@media (max-width: 32rem) {
  #view-1:checked ~ .scenes #summary-1,
  #view-2:checked ~ .scenes #summary-2,
  #view-3:checked ~ .scenes #summary-3 { display: block; }
}
@media (forced-colors: active) {
  #view-1:checked ~ .choices [for="view-1"],
  #view-2:checked ~ .choices [for="view-2"],
  #view-3:checked ~ .choices [for="view-3"] { border-color: Highlight; }
}
"""
STYLE_HASH = b64encode(sha256(STYLES.encode("utf-8")).digest()).decode("ascii")


def render(value, *, previous=None):
    if not isinstance(value, dict) or value.keys() != {"question", "views"}:
        raise InvalidPreview("Preview needs exactly a question and views.")
    question = escape(_text(value["question"], "question", MAX_QUESTION))
    if not isinstance(value["views"], list) or len(value["views"]) not in {2, 3}:
        raise InvalidPreview("Preview views must be a list of two or three alternatives.")

    inputs, labels, scenes = [], [], []
    seen, images = set(), set()
    for index, view in enumerate(value["views"], 1):
        location = f"view {index}"
        if not isinstance(view, dict) or view.keys() != {"label", "alt", "svg"}:
            raise InvalidPreview(f"Preview {location} needs exactly label, alt and svg.")
        label = _text(view["label"], f"{location} label", MAX_LABEL)
        if label.casefold() in seen:
            raise InvalidPreview("Preview view labels must be distinct.")
        seen.add(label.casefold())
        alt = escape(_text(view["alt"], f"{location} alt", MAX_ALT))
        drawing = _drawing(view["svg"], location)
        if drawing in images:
            raise InvalidPreview("Preview needs distinct drawings for the alternatives.")
        images.add(drawing)
        checked = " checked" if index == 1 else ""
        inputs.append(f'<input type="radio" name="view" id="view-{index}" aria-controls="scene-{index}" '
                      f'aria-describedby="summary-{index}"{checked}>')
        labels.append(f'<label dir="auto" for="view-{index}">{escape(label)}</label>')
        scenes.append(f'<img id="scene-{index}" alt="{alt}" src="data:image/svg+xml;base64,{drawing}">')
        scenes.append(f'<p dir="auto" id="summary-{index}" aria-hidden="true">{alt}</p>')

    if previous and images == {_drawing(v["svg"], "previous view") for v in previous["views"]}:
        raise InvalidPreview("try a different example instead of repeating the same views")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'sha256-{STYLE_HASH}'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{question}</title>
<style>{STYLES}</style>
</head>
<body>
<main>
  <p class="eyebrow">Preview</p>
  <fieldset aria-describedby="hint">
    <legend dir="auto">{question}</legend>
    {''.join(inputs)}
    <div class="choices">{''.join(labels)}</div>
    <div class="scenes">{''.join(scenes)}</div>
  </fieldset>
  <p class="hint" id="hint">Switch views, then tell your agent what to keep or change.</p>
</main>
</body>
</html>
""".encode("utf-8")
