"""Run local, data-only tests. No build, web requests, or generated app execution."""

import contextlib
import io
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from jsonschema import Draft202012Validator

import conformance
import gsp
from reader import (
    Invalid, Unsupported, Package, MAX_ENTRIES, MAX_PATH, MAX_DEPTH, MAX_FILE, SCHEMAS,
    decode, read_package, snapshot, validator,
)
from reports import aggregate, evaluate, parse_json, read_report

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "conformance"
MINIMAL = SUITE / "minimal"
LINE = ROOT / "packages/line-tally"
PILOT = ROOT / "experiments/line-tally"


def classify(path):
    try:
        read_package(path)
        return "valid", ""
    except Invalid as exc:
        return "invalid", str(exc)
    except Unsupported as exc:
        return "unsupported", str(exc)
    except OSError as exc:
        return "unreadable", str(exc)


def vector(name):
    return json.loads((SUITE / f"{name}.json").read_text(encoding="utf-8"))


class ReaderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "case"
        shutil.copytree(MINIMAL, self.root)

    def test_shared_reader_suite(self):
        totals, failures = conformance.run(classify)
        self.assertEqual(failures, [])
        self.assertTrue(all(totals[key] for key in ("valid", "invalid", "unsupported")))
        print(f"Reader cases: {sum(totals.values())} {dict(totals)}")

    def test_malformed_and_unsupported(self):
        for extra in [b"\xff", b"license: *alias", b"%\n", b'license: "\\U00110000"',
                      b"license: false", b"license: ! label", b'license: "\\0text"']:
            with self.subTest(extra=extra):
                data = (MINIMAL / "gsp.yaml").read_bytes()
                (self.root / "gsp.yaml").write_bytes(data + extra)
                self.assertEqual(classify(self.root)[0], "invalid")
        for data in [b'\xef\xbb\xbf' + (MINIMAL / "gsp.yaml").read_bytes(),
                     b"spec: gsp/0.2\nother: null\n", b"spec: gsp/0.1\nspec: gsp/0.2",
                     b"spec: gsp/0.1\nname: '   '"]:
            (self.root / "gsp.yaml").write_bytes(data)
            self.assertEqual(classify(self.root)[0], "invalid")
        (self.root / "gsp.yaml").write_bytes(b"spec: gsp/0.2\n")
        self.assertEqual(classify(self.root)[0], "unsupported")

    def test_binary_unreferenced_and_utf8_guide(self):
        (self.root / "notes").write_bytes(b"\xff")
        read_package(self.root)
        with (self.root / "gsp.yaml").open("ab") as stream:
            stream.write(b"guide: notes\n")
        self.assertRaises(Invalid, read_package, self.root)

    def test_nesting(self):
        def nested(n):
            return b"[" * n + b"a" + b"]" * n
        self.assertTrue(decode(nested(MAX_DEPTH)))
        self.assertRaises(Unsupported, decode, nested(MAX_DEPTH + 1))

    def test_entry_limit(self):
        for i in range(MAX_ENTRIES - 3):
            (self.root / f"file-{i}").touch()
        read_package(self.root)
        (self.root / "extra").touch()
        self.assertRaises(Unsupported, read_package, self.root)

    def test_file_bytes(self):
        large = self.root / "binary"
        large.write_bytes(b"\0" * MAX_FILE)
        read_package(self.root)
        with large.open("ab") as stream:
            stream.write(b"x")
        self.assertRaises(Unsupported, read_package, self.root)
        large.unlink()
        for i in range(8):
            (self.root / str(i)).write_bytes(b"\0" * MAX_FILE)
        self.assertRaises(Unsupported, read_package, self.root)

    def test_path_limit(self):
        folder = self.root.joinpath(*(["d"] * MAX_PATH))
        folder.mkdir(parents=True)
        read_package(self.root)
        (folder / "too-deep").touch()
        self.assertRaises(Unsupported, read_package, self.root)

    def test_links(self):
        link = self.root.parent / "link"
        link.symlink_to(self.root, target_is_directory=True)
        self.assertRaises(Invalid, read_package, link)
        (self.root / "link").symlink_to("requirements.yaml")
        self.assertRaises(Invalid, read_package, self.root)
        (self.root / "link").unlink()
        os.link(self.root / "gsp.yaml", self.root / "alias")
        self.assertRaises(Invalid, read_package, self.root)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX only")
    def test_fifo(self):
        os.mkfifo(self.root / "pipe")
        self.assertRaises(Invalid, read_package, self.root)

    def test_digest(self):
        expected = vector("blocked")["package"]["snapshot"]
        self.assertEqual(read_package(self.root).snapshot, expected)
        (self.root / "empty").mkdir()
        self.assertEqual(read_package(self.root).snapshot, expected)
        (self.root / "z").write_bytes(b"extra")
        self.assertNotEqual(read_package(self.root).snapshot, expected)
        self.assertEqual(snapshot({"a": b"", "b": b"0"}), snapshot({"b": b"0", "a": b""}))
        self.assertNotEqual(snapshot({"a": b"bc"}), snapshot({"ab": b"c"}))

    def test_schema_validity_and_examples(self):
        for name in ("manifest", "requirements", "configuration", "verification", "report"):
            schema = validator(name).schema
            Draft202012Validator.check_schema(schema)
            self.assertEqual(schema, json.loads((SCHEMAS / f"{name}.schema.json").read_bytes()))
            self.assertTrue(all(ref.startswith("#") for ref in re.findall(r'"\$ref": "([^"]+)"', json.dumps(schema))))
        for name in ("line-tally", "window-taskbar", "reading-list"):
            read_package(ROOT / "packages" / name)

    def test_embedded_intent_compiler_example(self):
        text = (ROOT / "rfcs/0011-intent-compiler.md").read_text(encoding="utf-8")
        files = re.findall(r"\*\*([\w.-]+)\*\*\n\n```(?:yaml|text)\n(.*?)```", text, re.S)
        self.assertEqual(len(files), 4)
        for name, body in files:
            (self.root / name).write_text(body, encoding="utf-8")
        package = read_package(self.root)
        self.assertEqual(package.manifest["id"], "example/window-click")
        record = parse_json(re.search(r"```json\n(.*?)```", text, re.S).group(1))
        destinations = {row["id"] for row in package.requirements + package.checks}
        destinations.add(package.manifest["guide"])
        self.assertEqual({item for c in record["claims"] for item in c["outputs"]}, destinations)
        self.assertEqual({c["source"].split(",")[0] for c in record["claims"]}, {"B1", "A1"})
        for diag in record["diagnostics"]:
            self.assertTrue({"code", "severity", "claim", "consequence", "resolution"} <= diag.keys())
            self.assertIn(diag["claim"], {c["id"] for c in record["claims"]})
        self.assertEqual({f.name for f in self.root.iterdir()}, {name for name, _ in files})

    def test_configuration_vectors(self):
        for row in vector("choices"):
            with self.subTest(case=row["id"]):
                path = MINIMAL if row["package"] == "minimal" else ROOT / "packages" / row["package"]
                package = read_package(path)
                if row.get("invalid"):
                    self.assertRaises(Invalid, package.resolve, row["input"])
                else:
                    self.assertEqual(package.resolve(row["input"]), row["resolved"])
        for path in (LINE, ROOT / "packages/reading-list", ROOT / "packages/window-taskbar"):
            package = read_package(path)
            for values in itertools.product(*(p["choices"] for p in package.parameters.values())):
                options = dict(zip(package.parameters, values))
                self.assertEqual(package.resolve(options, complete=True), options)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.package = read_package(LINE)
        self.report = read_report(PILOT / "reports/python-default.json")
        self.artifact = PILOT / "python/default.py"

    def test_verdict_vectors(self):
        v = vector("verdict")
        for case in v["cases"]:
            with self.subTest(case=case["id"]):
                priorities = v["requirements"] | case.get("replace_priorities", {})
                package = Package({}, {}, [{"id": k, "priority": p} for k, p in priorities.items()],
                                  [{"id": k, "covers": c} for k, c in v["covers"].items()], "")
                checks = [{"id": k, "result": r} for k, r in case["checks"].items()]
                findings = [{"id": k, "result": r} for k, r in case.get("findings", [])]
                result = aggregate(package, checks, findings)
                self.assertEqual(result["required"], case["required"])
                for key, expected in case.get("expect", {}).items():
                    self.assertEqual(result["requirements"][priorities[key]][key], expected)

    def test_report_bindings(self):
        for key, value in [
            ("spec", "gsp-report/5"), ("extra", 1), ("target", {"os": "macos"}),
            ("configuration", {"fold_ascii": False}), ("configuration", {"fold_ascii": 0, "minimum": 1}),
            ("artifact", "sha256:" + "F" * 64), ("source", None), ("artifact", None),
        ]:
            updated = self.report | {key: value}
            updated.pop("limitations", None)
            with self.subTest(key=key, value=value):
                self.assertRaises(Unsupported if key == "spec" else Invalid, evaluate, self.package, updated)
        for key, value in [("id", "other/package"), ("version", "0.0.0"), ("snapshot", "sha256:" + "0"*64)]:
            bad = self.report | {"package": self.report["package"] | {key: value}}
            self.assertRaises(Invalid, evaluate, self.package, bad)
        self.assertRaises(Invalid, evaluate, self.package, self.report, selections={"minimum": 2})
        self.assertRaises(Invalid, evaluate, self.package, self.report, artifact=PILOT / "python/custom.py")

    def test_all_pilot_reports(self):
        runs = set()
        for lang, ext in [("python", "py"), ("node", "cjs")]:
            for variant in ("default", "custom"):
                report = read_report(PILOT / f"reports/{lang}-{variant}.json")
                artifact = PILOT / f"{lang}/{variant}.{ext}"
                choices = {} if variant == "default" else {"fold_ascii": True, "minimum": 2}
                verdict = evaluate(self.package, report, artifact=artifact, selections=choices)
                self.assertEqual(verdict["required"], "pass")
                self.assertEqual(verdict["artifact"], "matched")
                self.assertEqual(verdict["missing"], [])
                self.assertEqual(report["source"], report["artifact"])
                self.assertTrue(all(c["relationship"] == "associated" for c in report["checks"]))
                runs.add(report["run"])
        self.assertEqual(len(runs), 4)

    def test_browser_report_retains_human_block(self):
        folder = ROOT / "experiments/reading-list"
        report = read_report(folder / "report.json")
        result = evaluate(read_package(ROOT / "packages/reading-list"), report,
                          artifact=folder / "index.html", selections={})
        self.assertEqual(result["required"], "blocked")
        self.assertEqual(result["checks"]["TEST-8"], "blocked")
        self.assertEqual(list(result["checks"].values()).count("pass"), 7)

    def test_incomplete_report(self):
        example = vector("blocked")
        minimal = read_package(MINIMAL)
        self.assertEqual(evaluate(minimal, example)["required"], "blocked")
        self.assertRaises(Invalid, evaluate, minimal, example, artifact=self.artifact)
        for status in ["pass", "fail"]:
            example["checks"][0]["result"] = status
            self.assertRaises(Invalid, evaluate, minimal, example)
        example["checks"] = []
        outcome = evaluate(minimal, example)
        self.assertEqual(outcome["required"], "unrun")
        self.assertEqual(outcome["missing"], ["TEST-1"])

    def test_evidence_is_data(self):
        self.report["checks"][0]["evidence"] = "file:///definitely-missing"
        result = evaluate(self.package, self.report)
        self.assertEqual(result["artifact"], "unchecked")
        self.assertIn("unverified", result["scope"])

    def test_invalid_observations(self):
        entry = self.report["checks"][0]
        for change in [{"id": "X-1"}, {"result": "ok"}, {"relationship": "other"},
                       {"observation": "  "}, {"unknown": True}]:
            record = self.report | {"checks": [entry | change]}
            self.assertRaises(Invalid, evaluate, self.package, record)
        record = self.report | {"checks": [entry, entry | {"result": "blocked"}]}
        self.assertRaises(Invalid, evaluate, self.package, record)

    def test_findings(self):
        finding = self.report["checks"][0] | {"id": "OUT-1", "result": "fail",
                                               "observation": "Out-of-order result on an additional case."}
        for entries in [[finding | {"id": "X-1"}], [finding | {"result": "pass"}], [finding, finding]]:
            self.assertRaises(Invalid, evaluate, self.package, self.report | {"findings": entries})
        self.assertEqual(evaluate(self.package, self.report | {"findings": [finding]})["required"], "fail")
        empty = vector("blocked") | {"findings": [finding | {"id": "UI-1"}]}
        self.assertRaises(Invalid, evaluate, read_package(MINIMAL), empty)

    def test_strict_json(self):
        for doc in ['{"a":1,"a":1}', '{"a":{"z":0,"\\u007a":1}}', '1.0', '1e0', 'NaN', 'Infinity',
                    '9007199254740992', '"\\ud800"', '"\\u0000x"', '"\\u2000"', '\ufeff{}', '[]{}']:
            with self.subTest(doc=doc):
                self.assertRaises(Invalid, parse_json, doc)
        self.assertRaises(Unsupported, parse_json, "[" * 33 + "]" * 33)
        self.assertRaises(Unsupported, parse_json, " " * (MAX_FILE + 1))
        self.assertEqual(parse_json('"[[' + '[' * 40 + ']"'), '[' * 42 + ']')

    def test_cli(self):
        def command(*args):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return gsp.main(list(map(str, args)))
        self.assertEqual(command("validate", LINE), 0)
        self.assertEqual(command("validate", ROOT / "missing"), 4)
        self.assertEqual(command("inspect", LINE, "--choices", "null"), 1)
        self.assertEqual(command("inspect", LINE, "--choices", '{"minimum":2}'), 0)
        self.assertEqual(command("report", MINIMAL, SUITE / "blocked.json"), 0)
        self.assertEqual(command("report", MINIMAL, SUITE / "blocked.json", "--require-pass"), 5)


if __name__ == "__main__":
    unittest.main()
