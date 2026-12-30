"""Intent compilation tests that require neither a model nor a provider."""

import hashlib
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from intent import compile_intent, instructions
from reader import Invalid, MAX_FILE, read_package
from reports import parse_json


class IntentTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        lines = instructions().splitlines()
        self.response = parse_json(next(line for line in lines if line.startswith('{"status"')))
        self.source = {"id": "B1", "text": "Show today's date when the page opens."}
        self.sources = [self.source]

    def test_emits_example_with_private_record_and_stable_snapshot(self):
        response = deepcopy(self.response)
        record = compile_intent(self.sources, response, self.root)
        package = read_package(self.root / "package")
        self.assertEqual(response, self.response)
        self.assertEqual(record["status"], "emitted")
        self.assertEqual(record["snapshot"], package.snapshot)
        self.assertNotIn("package", record)
        self.assertNotIn(self.source["text"], json.dumps(record))
        self.assertEqual(record["claims"][0]["source"], {
            "id": "B1", "start": 0, "end": len(self.source["text"]),
        })
        self.assertEqual(record["revisions"], {
            "B1": "sha256:" + hashlib.sha256(self.source["text"].encode("utf-8")).hexdigest(),
        })
        self.assertEqual({path.name for path in (self.root / "package").iterdir()},
                         {"gsp.yaml", "requirements.yaml", "acceptance.yaml"})
        another = self.root / "another"
        another.mkdir()
        repeat = compile_intent(self.sources, self.response, another)
        self.assertEqual(record, repeat)

    def test_blocks_on_material_question_and_preserves_diagnostic(self):
        self.source["text"] = "Click an already active window to minimize it."
        self.response = {
            "status": "blocked",
            "claims": [{
                "id": "C1", "source": {"id": "B1", "quote": "already active window"},
                "origin": "inferred", "decision": "pending", "text": "Active may mean focused.",
                "outputs": [], "reason": "The focus rule needs an author decision.",
            }],
            "diagnostics": [{
                "code": "Q001", "severity": "question", "claim": "C1",
                "message": "If windows A and B belong to the same app and B has focus, what should clicking A do?",
                "consequence": "The answer decides whether A is minimized or focused.",
                "resolution": "Say whether clicking A should minimize it or focus it.",
            }],
        }
        record = compile_intent(self.sources, self.response, self.root)
        self.assertEqual(record["status"], "blocked")
        self.assertEqual(record["diagnostics"], self.response["diagnostics"])
        self.assertNotIn("snapshot", record)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_author_answer_can_accept_an_inference(self):
        answer = "Use the viewer's local calendar date."
        self.sources.append({"id": "A1", "text": answer})
        self.response["claims"][0].update(
            origin="inferred", text="Show the viewer's local calendar date.",
            basis={"id": "A1", "quote": answer},
        )
        self.response["package"]["requirements"][0]["statement"] = (
            "Display the viewer's local calendar date when the page opens."
        )
        record = compile_intent(self.sources, self.response, self.root)
        self.assertEqual(record["claims"][0]["origin"], "inferred")
        self.assertEqual(record["claims"][0]["basis"], {
            "id": "A1", "start": 0, "end": len(answer),
        })

    def test_delegation_allows_ordinary_product_choices(self):
        delegation = "Choose reasonable formatting defaults for the date."
        claim = self.response["claims"][0]
        self.response["claims"].append({
            "id": "C2", "source": claim["source"], "origin": "proposed",
            "decision": "accepted", "text": "Use a long-form date on initial load.",
            "basis": {"id": "D1", "quote": "formatting defaults"},
            "outputs": ["DATE-1", "TEST-1"],
        })
        self.response["package"]["requirements"][0]["statement"] = (
            "Display today's date in long form when the page opens."
        )
        with self.assertRaisesRegex(Invalid, "unknown source 'D1'"):
            compile_intent(self.sources, self.response, self.root)
        record = compile_intent(self.sources, self.response, self.root, delegation=delegation)
        self.assertEqual(record["claims"][1]["basis"]["id"], "D1")
        self.assertIn("D1", record["revisions"])

    def test_inference_cannot_use_its_own_source_as_approval(self):
        claim = self.response["claims"][0]
        approval = "Use the viewer's local date."
        self.source["text"] += " " + approval
        claim.update(origin="inferred", basis=claim["source"])
        with self.assertRaisesRegex(Invalid, "distinct passage"):
            compile_intent(self.sources, self.response, self.root)
        self.assertEqual(list(self.root.iterdir()), [])
        claim["basis"] = {"id": "B1", "quote": approval}
        record = compile_intent(self.sources, self.response, self.root)
        self.assertEqual(record["claims"][0]["basis"]["id"], "B1")

    def test_only_an_excluded_proposal_can_remain_pending_on_emission(self):
        pending = {
            "id": "C2", "source": self.response["claims"][0]["source"], "origin": "inferred",
            "decision": "pending", "text": "Display the day of the week.", "outputs": [],
            "reason": "The format has yet to be chosen.",
        }
        self.response["claims"].append(pending)
        with self.assertRaisesRegex(Invalid, "needs a decision before emission"):
            compile_intent(self.sources, self.response, self.root)
        self.assertEqual(list(self.root.iterdir()), [])
        pending["origin"] = "proposed"
        record = compile_intent(self.sources, self.response, self.root)
        self.assertEqual(record["claims"][1]["decision"], "pending")

    def test_optional_metadata_preserves_unicode_and_typed_configuration(self):
        self.source["text"] = (
            "📆 Affichez la date\u2028actuelle à l’ouverture. Build for the web under the MIT license. "
            "Declare the calendar capability and read the local clock at runtime. "
            "Modes: ‘on’, ‘false’, default ‘false’. Week: true or false, default true. "
            "Offset: 0 or 2, default 0. Prefer localized formats."
        )
        claim = self.response["claims"][0]
        claim["source"]["quote"] = "Affichez la date\u2028actuelle à l’ouverture"
        trace = (
            ("Build for the web", "Target the web", "target.os"),
            ("MIT license", "License the package under MIT", "license"),
            ("Declare the calendar capability", "Declare calendar capability", "capabilities:calendar"),
            ("read the local clock at runtime", "Need runtime clock access", "permissions.runtime:clock"),
            ("Modes: ‘on’, ‘false’, default ‘false’", "Default mode to the string false", "parameters.mode"),
            ("Week: true or false, default true", "Default week display to true", "parameters.week"),
            ("Offset: 0 or 2, default 0", "Default the offset to zero", "parameters.offset"),
            ("Prefer localized formats", "Prefer locale conventions", "guide"),
        )
        for index, (quote, text, output) in enumerate(trace, start=2):
            self.response["claims"].append({
                "id": f"C{index}", "source": {"id": "B1", "quote": quote}, "origin": "explicit",
                "decision": "accepted", "text": text, "outputs": [output],
            })
        package = self.response["package"]
        package["manifest"].update(name="📆 Réglages\u2028 dates", target={"os": "web"},
                                   license="MIT", capabilities=["calendar"],
                                   permissions={"runtime": ["clock"]})
        package["parameters"] = {
            "mode": {"description": "Mode d’affichage", "choices": ["on", "false"], "default": "false"},
            "week": {"description": "Montrer la semaine", "choices": [False, True], "default": True},
            "offset": {"description": "Décalage", "choices": [0, 2], "default": 0},
        }
        package["guide"] = "Préférer les formats locaux. 📆\n"
        record = compile_intent(self.sources, self.response, self.root)
        stored = read_package(self.root / "package")
        self.assertEqual(record["claims"][0]["source"]["start"], 2)
        self.assertEqual(stored.manifest["name"], package["manifest"]["name"])
        self.assertEqual(stored.resolve({}), {"mode": "false", "week": True, "offset": 0})
        self.assertIs(type(stored.resolve({})["week"]), bool)
        self.assertIs(type(stored.resolve({})["offset"]), int)
        self.assertRaises(Invalid, stored.resolve, {"week": 1})
        self.assertEqual((self.root / "package" / "guide.md").read_text(encoding="utf-8"), package["guide"])

    def test_invalid_or_incomplete_responses_leave_staging_empty(self):
        cases = [
            ("bad JSON shape", lambda value: value.update(claims={}), "expected an array"),
            ("fabricated quote", lambda value: value["claims"][0]["source"].update(quote="invented"), "exactly once"),
            ("missing basis", lambda value: value["claims"][0].update(origin="inferred"), "author decision"),
            ("lost claim", lambda value: value["claims"][0].update(outputs=[]), "reason for exclusion"),
            ("pending output", lambda value: value["claims"][0].update(decision="pending"), "only accepted"),
            ("untraced check", lambda value: value["claims"][0].update(outputs=["DATE-1"]), "no accepted claim traces TEST-1"),
            ("invented destination", lambda value: value["claims"][0]["outputs"].append("../escape"), "unknown output"),
            ("path injection", lambda value: value["package"]["manifest"].update(verification="../escape"), "unexpected fields"),
            ("uncovered requirement", lambda value: value["package"]["checks"][0].update(covers=["OTHER-1"]), "uncovered requirement"),
            ("typed default mismatch", lambda value: value["package"].update(parameters={
                "week": {"description": "Show weekday", "choices": [False, True], "default": 1},
            }), "unknown choice for week"),
            ("unsupported payload field", lambda value: value["package"].update(files={"index.js": "command"}), "unexpected fields"),
        ]
        for label, edit, message in cases:
            with self.subTest(case=label):
                response = deepcopy(self.response)
                edit(response)
                with self.assertRaisesRegex(Invalid, message):
                    compile_intent(self.sources, response, self.root)
                self.assertEqual(list(self.root.iterdir()), [])

    def test_rejects_a_source_without_a_claim_or_decision(self):
        self.sources.append({"id": "A1", "text": "Never show the weekday."})
        with self.assertRaisesRegex(Invalid, r"no claim or decision traces source\(s\) A1"):
            compile_intent(self.sources, self.response, self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_rejects_source_or_delegation_past_the_utf8_byte_limit(self):
        oversized = "📆" * (MAX_FILE // 4 + 1)
        with self.assertRaisesRegex(Invalid, "input byte limit"):
            compile_intent(self.sources, self.response, self.root, delegation=oversized)
        self.source["text"] = oversized
        with self.assertRaisesRegex(Invalid, "input byte limit"):
            compile_intent(self.sources, self.response, self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_rejects_permission_under_general_delegation(self):
        delegation = "Choose reasonable defaults."
        self.response["claims"].append({
            "id": "C2", "source": self.response["claims"][0]["source"], "origin": "proposed",
            "decision": "accepted", "text": "Use a remote time service.",
            "basis": {"id": "D1", "quote": delegation}, "outputs": ["permissions.runtime:network"],
        })
        self.response["package"]["manifest"]["permissions"] = {"runtime": ["network"]}
        with self.assertRaisesRegex(Invalid, "needs an explicit author instruction"):
            compile_intent(self.sources, self.response, self.root, delegation=delegation)
        self.assertEqual(list(self.root.iterdir()), [])

        self.response["claims"][-1].update(text="License the package under MIT.", outputs=["license"])
        del self.response["package"]["manifest"]["permissions"]
        self.response["package"]["manifest"]["license"] = "MIT"
        with self.assertRaisesRegex(Invalid, "license needs an explicit author instruction"):
            compile_intent(self.sources, self.response, self.root, delegation=delegation)
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
