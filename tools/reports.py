"""Strict JSON input and evaluation of an untrusted, non-executable GSP report."""

import hashlib
import json
import stat
from pathlib import Path

from reader import Invalid, Unsupported, MAX_FILE, MAX_DEPTH, integer, string, validate

PRECEDENCE = ("pass", "unrun", "blocked", "fail")


def _object(pairs):
    record = {}
    for key, value in pairs:
        if string(key) in record:
            raise Invalid("duplicate JSON key")
        record[key] = value
    return record


def _bad_number(_):
    raise Invalid("expected a decimal integer")


def _check_strings(value, allow_blank):
    if isinstance(value, str):
        if not allow_blank or value.strip():
            string(value)
    elif isinstance(value, (list, dict)):
        for child in value.values() if isinstance(value, dict) else value:
            _check_strings(child, allow_blank)


def parse_json(text, *, limit=MAX_FILE, allow_blank=False):
    """Strict report defaults. A builder exchange may carry larger, even empty, text files."""
    if len(text.encode("utf-8")) > limit:
        raise Unsupported("JSON size limit exceeded")
    # Limit nesting before decoding. Skip quoted content and escaped characters.
    depth = 0
    quoted = escaped = False
    for ch in text:
        if escaped:
            escaped = False
        elif quoted and ch == "\\":
            escaped = True
        elif ch == '"':
            quoted = not quoted
        elif not quoted and ch in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise Unsupported("JSON nesting limit exceeded")
        elif not quoted and ch in "]}":
            depth -= 1
            if depth < 0:
                raise Invalid("unexpected closing delimiter")
    try:
        result = json.loads(text, object_pairs_hook=_object, parse_int=integer,
                            parse_float=_bad_number, parse_constant=_bad_number)
    except json.JSONDecodeError as exc:
        raise Invalid(f"invalid JSON at line {exc.lineno}, column {exc.colno}") from exc
    _check_strings(result, allow_blank)
    return result


def read_report(path):
    path = Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise Invalid("report must be a regular file")
    with path.open("rb") as stream:
        data = stream.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise Unsupported("report size limit exceeded")
    return parse_json(data.decode("utf-8"))


def file_digest(path):
    path = Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise Invalid("artifact must be a regular file")
    with path.open("rb") as stream:
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()


def aggregate(package, checks, findings):
    """The score is conditional on observations. Missing procedures are unrun."""
    requirements = {row["id"]: row["priority"] for row in package.requirements}
    by_id = {entry["id"]: entry for entry in checks}
    known = {check["id"] for check in package.checks}
    if len(by_id) != len(checks) or by_id.keys() - known:
        raise Invalid("unknown or repeated check ID")

    results = {key: [] for key in requirements}
    conditions = {}
    for check in package.checks:
        key = check["id"]
        entry = by_id.get(key)
        conditions[key] = entry["result"] if entry else "unrun"
        for requirement in check["covers"]:
            results[requirement].append(conditions[key])
    for finding in findings:
        if finding["id"] not in requirements:
            raise Invalid("unknown requirement in finding")
        results[finding["id"]].append(finding["result"])

    grouped = {"MUST": {}, "SHOULD": {}, "MAY": {}}
    for key, outcomes in results.items():
        grouped[requirements[key]][key] = max(outcomes, key=PRECEDENCE.index)
    required = max(grouped["MUST"].values(), key=PRECEDENCE.index, default="unrated")
    return {"required": required, "requirements": grouped, "checks": conditions}


def evaluate(package, report, *, selections=None, artifact=None):
    validate(report, "report", "gsp-report/0.1")
    manifest = package.manifest
    expected = {"id": manifest["id"], "version": manifest["version"], "snapshot": package.snapshot}
    if expected != report["package"] or report["target"] != manifest.get("target", {}):
        raise Invalid("report package, snapshot or target mismatch")
    resolved = package.resolve(report["configuration"], complete=True)
    if selections is not None and resolved != package.resolve(selections):
        raise Invalid("report does not match requested configuration")
    if artifact is not None and file_digest(artifact) != report["artifact"]:
        raise Invalid("artifact digest mismatch")
    artifact_state = "matched" if artifact is not None else "unchecked"
    if report["artifact"] is None:
        artifact_state = "absent"
    verdict = aggregate(package, report["checks"], report.get("findings", []))
    return {
        "run": report["run"], "configuration": resolved, "artifact": artifact_state,
        "package": expected, "target": report["target"],
        "choices": "matched" if selections is not None else "validated against definitions only",
        "scope": "Reported assertions only. Builder, source, environment, observations and independence unverified.",
        **verdict,
        "exceptions": [
            row for row in report["checks"] + report.get("findings", []) if row["result"] != "pass"
        ],
        "missing": sorted(set(verdict["checks"]) - {row["id"] for row in report["checks"]}),
        "limitations": report.get("limitations"),
    }
