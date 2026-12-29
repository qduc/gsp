"""Run the shared reader vectors on an explicitly selected local reader."""

import argparse
import collections
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "conformance"
STATUS = {0: "valid", 1: "invalid", 3: "unsupported", 4: "unreadable"}


def cases():
    data = json.loads((FIXTURES / "reader.json").read_text(encoding="utf-8"))
    if not data or len({case["id"] for case in data}) != len(data):
        raise ValueError("empty vector set or duplicate case ID")
    for case in data:
        if case["expect"] not in STATUS.values() or not re.fullmatch("[a-z0-9-]+", case["id"]):
            raise ValueError(f"invalid reader vector {case['id']!r}")
    return data


def materialize(case, root):
    # Operate only on a fresh directory and literal, relative fixture paths.
    shutil.copytree(FIXTURES / "minimal", root)
    for change in case["changes"]:
        parts = change["path"].split("/")
        if any(p in (".", "..") or not re.fullmatch("[A-Za-z0-9_.-]+", p) for p in parts):
            raise ValueError("unsafe fixture path")
        path = root.joinpath(*parts)
        if "write" in change:
            new = change["write"].encode("utf-8")
        else:
            old = path.read_bytes()
            find = change["find"].encode("utf-8")
            if not find or old.count(find) != 1:
                raise ValueError(f"expected exactly one match in {case['id']}")
            new = old.replace(find, change["replace"].encode("utf-8"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(new)


def run(reader):
    totals = collections.Counter()
    failures = []
    for case in cases():
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory) / "package"
            materialize(case, package)
            got, details = reader(package)
            totals[got] += 1
            if got != case["expect"]:
                failures.append(f"{case['id']}: expected {case['expect']}, got {got} {details!a}")
    return totals, failures


def external(command):
    def check(package):
        try:
            result = subprocess.run([*command, str(package)], capture_output=True, timeout=15)
        except subprocess.TimeoutExpired:
            return "timeout", ""
        return STATUS.get(result.returncode, f"exit {result.returncode}"), result.stderr[:240]
    return check


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- READER [ARG ...]")
    command = parser.parse_args().command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        parser.error("supply a reader command after --")
    totals, failures = run(external(command))
    for failure in failures:
        print(failure, file=sys.stderr)
    print(f"{sum(totals.values())} reader cases, {len(failures)} disagreements", dict(totals))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
