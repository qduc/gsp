"""Read stable, externally staged GSP directories as data. No build or execution."""

import hashlib
import json
import os
import re
import stat
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, ValidationError, validators

SCHEMAS = Path(__file__).resolve().parents[1] / "schemas" / "0.1"
MAX_FILE = 1 << 20
MAX_TOTAL = 8 << 20
MAX_ENTRIES = 256
MAX_PATH = 16
MAX_DEPTH = 32
MAX_INTEGER = 9007199254740991
SPACE = "\t\n\v\f\r \x85\xa0\u1680" + "".join(map(chr, range(0x2000, 0x200B))) + "\u2028\u2029\u202f\u205f\u3000"
RESERVED = {"~", "null", "true", "false", "yes", "no", "on", "off", ".nan", ".inf", "+.inf", "-.inf"}


class Invalid(ValueError):
    """A known rule was broken."""


class Unsupported(Exception):
    """A different version or larger implementation limit is needed."""


def inventory(root):
    # The caller must supply an immutable, mount-free tree. Never open a path
    # from a manifest directly. Bound reads even if a file size was inaccurate.
    root = Path(root)
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise Invalid("root must be a directory, not a link")
    files = {}
    count = total = 0

    def visit(directory, parts):
        nonlocal count, total
        with os.scandir(directory) as entries:
            for entry in entries:
                count += 1
                if count > MAX_ENTRIES or len(parts) >= MAX_PATH:
                    raise Unsupported("directory entry or depth limit exceeded")
                if not re.fullmatch(r"[a-zA-Z0-9_.-]+", entry.name):
                    raise Invalid("invalid path segment")
                key = (*parts, entry.name)
                path = "/".join(key)
                meta = entry.stat(follow_symlinks=False)
                if meta.st_dev != info.st_dev:
                    raise Invalid(f"mount boundary at {path}")
                if stat.S_ISDIR(meta.st_mode):
                    visit(entry.path, key)
                    continue
                if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
                    raise Invalid(f"link or special file at {path}")
                if meta.st_size > MAX_FILE or total + meta.st_size > MAX_TOTAL:
                    raise Unsupported(f"file or total size limit exceeded at {path}")
                flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
                with os.fdopen(os.open(entry.path, flags), "rb") as stream:
                    before = os.fstat(stream.fileno())
                    if not os.path.samestat(meta, before) or not stat.S_ISREG(before.st_mode):
                        raise OSError(f"file replaced at {path}")
                    data = stream.read(meta.st_size + 1)
                    after = os.fstat(stream.fileno())
                if len(data) != meta.st_size or meta.st_ctime_ns != after.st_ctime_ns:
                    raise OSError(f"size changed while reading {path}")
                total += len(data)
                files[path] = data

    visit(root, ())
    return files


def snapshot(files):
    digest = hashlib.sha256(b"gsp/0.1\n")
    for path, data in sorted(files.items()):
        digest.update(path.encode("ascii") + b"\0" + str(len(data)).encode("ascii") + b"\n")
        digest.update(data)
    return "sha256:" + digest.hexdigest()


def string(value):
    if not isinstance(value, str) or not value.strip(SPACE):
        raise Invalid("expected a nonblank string")
    if "\0" in value or re.search(r"[\ud800-\udfff]", value):
        raise Invalid("NUL or surrogate in string")
    return value


def integer(raw):
    if len(raw.lstrip("+-")) > 16 or abs(int(raw)) > MAX_INTEGER:
        raise Invalid("integer outside the interoperable range")
    return int(raw)


def scalar(event):
    raw = event.value
    if event.style:
        return string(raw)
    if raw in ("true", "false"):
        return raw == "true"
    if re.fullmatch(r"[+-]?(0|[1-9][0-9]*)", raw):
        return integer(raw)
    if (raw.isascii() and raw.lower() in RESERVED) or re.match(r"[+-]?[.]?[0-9]", raw):
        raise Invalid("ambiguous scalar, quote it to use a string")
    return string(raw)


def identity(value):
    """Hashable Core equality, including maps in unknown versions."""
    if isinstance(value, dict):
        return frozenset((key, identity(child)) for key, child in value.items())
    if isinstance(value, list):
        return tuple(identity(child) for child in value)
    return (type(value), value)


def decode(data):
    text = data.decode("utf-8")
    if text.startswith("\ufeff") or re.search(r"(?:^|\r)%|[\x85\u2028\u2029]", text, re.MULTILINE):
        raise Invalid("BOM, directive or unsupported line separator")
    # Read only syntax events. Construction would discard duplicate keys and
    # resolve ambiguous YAML 1.1 scalars before the Core rules can apply.
    if not hasattr(yaml, "CSafeLoader"):
        raise Unsupported("PyYAML with LibYAML is required")
    events = iter(yaml.parse(text, Loader=yaml.CSafeLoader))

    def item(event, depth):
        if getattr(event, "anchor", None) is not None or getattr(event, "tag", None) is not None:
            raise Invalid("anchor, alias or tag")
        if isinstance(event, yaml.ScalarEvent):
            return scalar(event)
        if depth >= MAX_DEPTH:
            raise Unsupported("YAML nesting limit exceeded")
        if isinstance(event, yaml.MappingStartEvent):
            result = {}
            while not isinstance(key := next(events), yaml.MappingEndEvent):
                name = string(item(key, depth + 1))
                if name == "<<" or name in result:
                    raise Invalid("merge or duplicate key")
                result[name] = item(next(events), depth + 1)
            return result
        if isinstance(event, yaml.SequenceStartEvent):
            values = []
            seen = set()
            while not isinstance(child := next(events), yaml.SequenceEndEvent):
                value = item(child, depth + 1)
                key = identity(value)
                if key in seen:
                    raise Invalid("duplicate sequence entry")
                seen.add(key)
                values.append(value)
            return values
        raise Invalid("unexpected YAML node")

    try:
        next(events)  # stream start
        if not isinstance(next(events), yaml.DocumentStartEvent):
            raise Invalid("missing YAML document")
        result = item(next(events), 0)
        if not isinstance(next(events), yaml.DocumentEndEvent) or not isinstance(next(events), yaml.StreamEndEvent):
            raise Invalid("expected exactly one YAML document")
        return result
    except Invalid:
        raise
    except (yaml.YAMLError, StopIteration, OverflowError, ValueError, IndexError) as exc:
        raise Invalid("malformed YAML") from exc
    finally:
        events.close()


def unique_items(_validator, required, instance, _schema):
    # Avoid quadratic pairwise comparisons for arrays of report findings.
    if required and isinstance(instance, list):
        if len({identity(item) for item in instance}) != len(instance):
            yield ValidationError("duplicate entry")


CoreValidator = validators.extend(Draft202012Validator, {"uniqueItems": unique_items})


@lru_cache(maxsize=5)
def validator(name):
    document = json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))
    return CoreValidator(document)


def validate(value, kind, spec=None):
    if spec and isinstance(value, dict) and "spec" in value and string(value["spec"]) != spec:
        raise Unsupported("unrecognized specification version")
    error = next(validator(kind).iter_errors(value), None)
    if error:
        location = "/".join(map(str, error.absolute_path)) or "root"
        raise Invalid(f"{kind}/{location}: {error.message[:180]}")
    return value


def same_choice(left, right):
    # Python otherwise treats 1 as equal to True.
    return type(left) is type(right) and left == right


@dataclass
class Package:
    manifest: dict
    parameters: dict
    requirements: list
    checks: list
    snapshot: str

    def resolve(self, selections, *, complete=False):
        if not isinstance(selections, dict) or selections.keys() - self.parameters.keys():
            raise Invalid("expected a map of declared choices")
        if complete and self.parameters.keys() != selections.keys():
            raise Invalid("incomplete configuration")
        resolved = {}
        for name, param in self.parameters.items():
            selected = selections.get(name, param["default"])
            if not any(same_choice(selected, option) for option in param["choices"]):
                raise Invalid(f"unknown choice for {name}")
            resolved[name] = selected
        return resolved


def read_package(root):
    files = inventory(root)

    def document(path, kind, spec=None):
        if path not in files:
            raise Invalid(f"missing file {path}")
        try:
            return validate(decode(files[path]), kind, spec)
        except (Invalid, UnicodeError) as exc:
            raise Invalid(f"{path}: {exc}") from exc

    manifest = document("gsp.yaml", "manifest", "gsp/0.1")
    paths = ["gsp.yaml"] + [manifest[k] for k in ("requirements", "verification", "configuration", "guide") if k in manifest]
    if any(path.count("/") >= MAX_PATH for path in paths):
        raise Unsupported("reference path depth limit exceeded")
    if len(set(paths)) != len(paths):
        raise Invalid("file roles must be distinct")
    if "guide" in manifest:
        if manifest["guide"] not in files:
            raise Invalid("missing guide")
        try:
            files[manifest["guide"]].decode("utf-8")
        except UnicodeError as exc:
            raise Invalid("guide must be UTF-8") from exc

    parameters = {}
    if "configuration" in manifest:
        parameters = document(manifest["configuration"], "configuration")["parameters"]
    requirements = document(manifest["requirements"], "requirements")["requirements"]
    checks = document(manifest["verification"], "verification")["checks"]
    ids = {r["id"] for r in requirements + checks}
    if len(ids) != len(requirements) + len(checks):
        raise Invalid("duplicate requirement or check ID")
    covered = {key for check in checks for key in check["covers"]}
    if covered != {r["id"] for r in requirements}:
        raise Invalid("unknown or uncovered requirement")
    package = Package(manifest, parameters, requirements, checks, snapshot(files))
    package.resolve({})  # Every default must belong to its typed choices.
    return package
