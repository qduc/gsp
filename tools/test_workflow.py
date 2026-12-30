"""End-to-end checks with a scripted adapter. No model, network or generated code execution."""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import gsp
import intent
import skill
from reader import Invalid, inventory, read_package
from reports import read_report
from workflow import MAX_COMPARISONS, changes, encode, start, writing

ROOT = Path(__file__).resolve().parents[1]
BRIEF = "Give my page the title Miso."
SOURCE = {"id": "B1", "quote": "the title Miso"}
TEXT = "<title>Miso</title>\n"


def translation():
    return {
        "status": "emitted", "diagnostics": [],
        "claims": [{"id": "C1", "source": SOURCE, "origin": "explicit", "decision": "accepted",
                    "text": "Use the page title Miso.", "outputs": ["WEB-1", "TEST-1"]}],
        "package": {
            "manifest": {"id": "local/miso", "version": "0.1.0", "name": "Miso"},
            "requirements": [{"id": "WEB-1", "priority": "MUST", "statement": "The page title is Miso."}],
            "checks": [{"id": "TEST-1", "covers": ["WEB-1"], "method": "static",
                        "given": "The HTML source.", "when": "Read the title element.",
                        "then": "It contains exactly Miso."}],
        },
    }


def blocked():
    return {
        "status": "blocked",
        "claims": [{"id": "C1", "source": SOURCE, "origin": "explicit", "decision": "pending",
                    "text": "The title needs a decision.", "outputs": [], "reason": "Pending."}],
        "diagnostics": [{"code": "Q001", "severity": "question", "claim": "C1",
                         "message": "What title should the page have?", "consequence": "It changes the title.",
                         "resolution": "Choose a title."}],
    }


def visual_question():
    def view(label, x):
        return {"label": label, "alt": f"Miso with a {label.lower()} title",
                "svg": ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 180">'
                        f'<text x="{x}" y="90" fill="#123456">Miso</text></svg>')}

    return {**blocked(), "preview": {"question": "Which title placement looks right?",
                                     "views": [view("Left", 40), view("Centered", 200)]}}


def files(text=TEXT):
    return {"launch": "Open index.html locally.", "entrypoint": "index.html",
            "files": [{"path": "index.html", "content": text}, {"path": "empty.css", "content": ""}]}


def evidence(result, status="pass"):
    return {"artifact": result["digest"], "environment": "Python test fixture",
            "checks": [{"id": "TEST-1", "result": status, "observation": "Checked the HTML title."}]}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "job"

    def command(self, *args, code=0):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            status = gsp.main(list(map(str, args)))
        self.assertEqual(status, code, (out.getvalue(), err.getvalue()))
        if not out.getvalue():
            return {}
        return json.loads(out.getvalue())

    def resume(self, pending, reply, code=0):
        Path(pending["reply"]).write_bytes(encode(reply))
        return self.command("resume", pending["run"], code=code)

    def build(self, *, method="static", attempts=3):
        result = self.command("make", BRIEF, "-o", self.root, "--attempts", attempts)
        document = translation()
        document["package"]["checks"][0]["method"] = method
        return self.resume(self.resume(result, document), files())

    def adapter(self, content):
        path = self.base / "agent with spaces"
        path.write_text(f"#!{sys.executable}\nimport sys, json\nrequest = json.load(sys.stdin)\n" + content,
                        encoding="utf-8")
        path.chmod(0o700)
        return path

    def test_unattended_real_process_repairs_failure_then_reports_new_bytes(self):
        adapter = self.adapter(f"""
data = request['input']
assert request['protocol'] == 'gsp-agent/1'
if request['stage'] == 'compile':
    assert data['sources'][0]['text'] == {BRIEF!r}
    result = {translation()!r}
else:
    assert 'sources' not in data and 'previous' not in data
    assert data['contract']['manifest']['id'] == 'local/miso'
    if request['stage'] == 'build':
        if 'repair' in data:
            assert data['repair'][0]['result'] == 'fail'
            assert data['files']['index.html'] == '<title>Wrong</title>'
            result = {files()!r}
        else:
            result = {files("<title>Wrong</title>")!r}
    else:
        actual = data['files']['index.html']
        result = {{'artifact': data['build']['artifact'], 'environment':'Python source review fixture',
                  'checks':[{{'id':'TEST-1', 'result':'pass' if actual == {TEXT!r} else 'fail',
                             'observation':'Actual title markup ' + actual}}]}}
print(json.dumps(result))
""")
        result = self.command("make", BRIEF, "-o", self.root, "--agent", adapter)
        self.assertEqual((result["status"], result["attempt"], result["required"]), ("delivered", 2, "pass"))
        reports = [read_report(folder / "report.json") for folder in sorted((self.root / "builds").iterdir())]
        self.assertEqual([r["checks"][0]["result"] for r in reports], ["fail", "pass"])
        self.assertNotEqual(reports[0]["artifact"], reports[1]["artifact"])
        self.assertNotEqual(reports[0]["run"], reports[1]["run"])
        self.assertIn("Source-only review", result["limitations"])
        self.command("report", result["package"], result["report"], "--artifact", result["artifact"],
                     "--choices", "{}", "--require-pass")
        self.assertEqual(self.command("status", self.root), result)
        with ZipFile(result["artifact"]) as archive:
            self.assertEqual(archive.namelist(), ["empty.css", "index.html"])
            self.assertEqual(archive.read("index.html").decode(), TEXT)

    def test_clarification_and_host_source_handoff_hide_the_original_conversation(self):
        first = self.command("make", BRIEF, "-o", self.root)
        question = self.resume(first, blocked(), code=6)
        self.assertEqual(question["status"], "question")
        self.assertFalse((self.root / "package").exists())
        self.assertEqual(self.command("resume", self.root, code=6), question)
        followup = self.command("resume", self.root, "--answer", "Miso please", "--agent", "host")
        self.assertNotIn("diagnostics", followup)
        data = read(followup["request"])["input"]
        self.assertEqual(data["previous"], blocked())
        self.assertEqual(data["sources"][-1], {"id": "A1", "text": "Miso please"})
        document = translation()
        document["claims"][0]["basis"] = {"id": "A1", "quote": "Miso please"}
        build = self.resume(followup, document)
        body = Path(build["request"]).read_text()
        self.assertNotIn(BRIEF, body)
        self.assertNotIn("Miso please", body)
        self.assertEqual(set(inventory(build["package"])), {"gsp.yaml", "requirements.yaml", "acceptance.yaml"})
        (Path(build["request"]).parent / "source/index.html").write_bytes(TEXT.encode())
        meta = files()
        del meta["files"]
        verification = self.resume(build, meta)
        result = self.resume(verification, evidence(verification))
        self.assertEqual(result["checks"], {"TEST-1": "pass"})
        self.assertEqual(read_report(result["report"])["checks"][0]["relationship"], "self")
        self.assertTrue(Path(question["record"]).exists())

    def test_unsure_can_explore_again_without_supplying_authority(self):
        first = self.command("make", BRIEF, "-o", self.root)
        self.resume(first, blocked(), code=6)
        explore = self.command("resume", self.root, "--explore")
        self.assertTrue(read(explore["request"])["input"]["explore"])
        result = self.resume(explore, visual_question(), code=6)
        self.assertEqual(result["status"], "question")
        self.assertEqual(len(read(self.root / "state.json")["sources"]), 1)
        self.assertEqual(result["question"], "Which title placement looks right?")
        self.assertTrue(Path(result["preview"]).is_file())
        self.assertNotIn("svg", result["views"][0])
        self.assertEqual(self.command("status", self.root), result)
        self.assertEqual(self.command("resume", self.root, code=6), result)
        self.command("export", self.root, code=1)
        self.assertFalse((self.root / "package").exists())

        other = self.command("resume", self.root, "--explore")
        data = read(other["request"])["input"]
        self.assertEqual(len(data["sources"]), 1)
        self.assertEqual(data["shown"]["views"][0]["label"], "Left")
        self.assertNotIn("preview", data["previous"])
        self.assertNotIn("<svg", json.dumps(data))
        repeated = self.resume(other, visual_question())
        self.assertIn("different example", repeated["correction"])
        revised = visual_question()
        revised["preview"]["views"][0].update(label="Right", alt="Right-aligned Miso")
        revised["preview"]["views"][0]["svg"] = revised["preview"]["views"][0]["svg"].replace('x="40"', 'x="360"')
        shown = self.resume(repeated, revised, code=6)
        self.assertNotEqual(shown["preview"], result["preview"])
        self.assertTrue(Path(result["preview"]).is_file())

        followup = self.command("resume", self.root, "--answer", "Keep Miso, placement is up to you.")
        data = read(followup["request"])["input"]
        self.assertEqual([s["id"] for s in data["sources"]], ["B1", "A1"])
        self.assertEqual(data["earlier"][0]["views"][0]["label"], "Left")
        self.assertEqual(data["shown"]["views"][0]["label"], "Right")
        self.assertNotIn("<svg", json.dumps(data))
        self.assertNotIn("explore", data)
        self.assertNotIn("preview", followup)
        document = translation()
        document["claims"][0]["basis"] = {"id": "A1", "quote": "Keep Miso"}
        build = self.resume(followup, document)
        self.assertEqual(build["stage"], "build")
        self.assertTrue({"shown", "earlier"}.isdisjoint(read(build["request"])["input"]))
        self.assertNotIn("comparisons", read(self.root / "state.json"))
        self.assertNotIn("Right-aligned", Path(build["request"]).read_text())
        verification = self.resume(build, files())
        delivered = self.resume(verification, evidence(verification))
        self.assertEqual(delivered["required"], "pass")
        export = self.command("export", self.root)
        with ZipFile(export["delivery"]) as archive:
            self.assertFalse(any("preview" in k for k in archive.namelist()))
            for name in archive.namelist():
                self.assertNotIn(b"Right-aligned", archive.read(name))

    def test_bounded_comparison_history_preserves_first_round_and_latest_reaction(self):
        step = self.command("compile", BRIEF, "--explore", "-o", self.root)
        for number in range(1, MAX_COMPARISONS + 3):
            if number > 1:
                step = self.command("resume", self.root, "--explore")
            reply = visual_question()
            view = reply["preview"]["views"][0]
            view["svg"] = view["svg"].replace('x="40"', f'x="{number}"')
            self.resume(step, reply, code=6)
        answer = "I don't know, but keep the second one from the first pair."
        step = self.command("resume", self.root, "--answer", answer)
        data = read(step["request"])["input"]
        self.assertEqual(data["sources"][-1], {"id": "A1", "text": answer})
        self.assertEqual(len(data["earlier"]), MAX_COMPARISONS - 1)
        self.assertEqual([d["round"] for d in data["earlier"]], [1, *range(4, MAX_COMPARISONS + 2)])
        self.assertEqual(data["shown"]["round"], MAX_COMPARISONS + 2)
        self.assertNotIn("<svg", json.dumps(data))

    def test_older_unanswered_request_keeps_its_original_instructions_and_drift_checks(self):
        step = self.command("make", BRIEF, "-o", self.root)
        state = read(self.root / "state.json")
        del state["explore"]
        (self.root / "state.json").write_bytes(encode(state))
        request = Path(step["request"])
        legacy = {**read(request), "instructions": intent.instructions()}
        request.write_bytes(encode(legacy))
        self.assertEqual(self.command("resume", self.root), step)
        request.write_bytes(encode({**legacy, "instructions": "changed"}))
        self.command("resume", self.root, code=1)
        request.write_bytes(encode(legacy))
        self.resume(step, blocked(), code=6)
        new = self.command("resume", self.root, "--explore")
        self.assertTrue(read(new["request"])["input"]["explore"])
        self.resume(new, visual_question(), code=6)

    def test_exploration_cannot_skip_a_decision_or_publish_a_malformed_view(self):
        result = self.command("compile", BRIEF, "--explore", "-o", self.root)
        bad = visual_question()
        bad["preview"]["views"] = []
        for response in (translation(), blocked(), bad, {**translation(), "preview": visual_question()["preview"]}):
            result = self.resume(result, response)
            self.assertEqual(result["stage"], "compile")
            self.assertIn("correction", result)
            self.assertFalse((self.root / "package").exists())
            self.assertFalse(list(self.root.rglob("preview.html")))
        shown = self.resume(result, visual_question(), code=6)
        Path(shown["preview"]).write_text("modified")
        self.command("resume", self.root, "--answer", "Left", code=1)

    def test_adapter_can_show_a_preview_proactively_without_new_protocol_stages(self):
        command = self.adapter(f"print(json.dumps({visual_question()!r}))")
        result = self.command("make", BRIEF, "-o", self.root, "--agent", command, code=6)
        self.assertEqual(result["status"], "question")
        self.assertEqual(len(result["views"]), 2)
        self.assertTrue(Path(result["preview"]).exists())
        self.assertFalse((self.root / "package").exists())
        self.assertFalse(any((self.root / "builds").iterdir()))

    def test_checks_fail_closed_and_retain_each_failed_reply(self):
        step = self.build(method="human")
        wrong = evidence(step)
        wrong["artifact"] = "sha256:" + "0" * 64
        for reply, expected in [
            (wrong, "different artifact"), (evidence(step), "human observation"),
            ({**evidence(step), "checks": []}, "missing checks"),
            ({**evidence(step), "required": "pass"}, "expected artifact"),
        ]:
            prior = Path(step["request"]).parent
            step = self.resume(step, reply)
            self.assertEqual(step["stage"], "verify")
            self.assertIn(expected, step["correction"])
            self.assertEqual(read(prior / "response.json"), reply)
        result = self.resume(step, evidence(step, "blocked"), code=5)
        self.assertEqual(result["required"], "blocked")
        self.assertEqual(result["attempt"], 1)

    def test_failure_in_finding_exhausts_budget(self):
        step = self.build(attempts=1)
        reply = evidence(step)
        reply["findings"] = [{"id": "WEB-1", "result": "fail", "observation": "Duplicate titles."}]
        result = self.resume(step, reply, code=5)
        self.assertEqual(result["required"], "fail")
        self.assertEqual(result["status"], "delivered")

    def test_source_only_provider_cannot_claim_live_observations(self):
        step = self.build(method="behavioral")
        adapter = self.adapter(f"print(json.dumps({evidence(step)!r}))")
        result = self.command("resume", self.root, "--agent", adapter, code=1)
        self.assertEqual(result["status"], "invalid")
        self.assertIn("source-only", result["correction"])
        self.assertFalse((self.root / "builds/01/report.json").exists())
        verifier = self.adapter(f"""
import hashlib
from pathlib import Path
from zipfile import ZipFile
data = request['input']
path = Path(data['archive'])
assert 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest() == data['build']['artifact']
with ZipFile(path) as z:
    assert z.read('index.html') == {TEXT.encode()!r}
print(json.dumps({evidence(step)!r}))
""")
        second = self.command("resume", self.root, "--verifier", verifier)
        self.assertEqual(read(second["report"])["checks"][0]["relationship"], "associated")

    def test_provider_failure_resumes_without_rerunning_a_command(self):
        step = self.command("make", BRIEF, "-o", self.root, "--agent", self.base / "missing", code=7)
        self.assertEqual(step["status"], "agent_error")
        with patch("provider.call", side_effect=AssertionError("implicit provider")):
            self.assertEqual(self.command("resume", self.root)["status"], "needs_agent")
            result = self.resume(step, translation())
            blocked_build = self.resume(result, {"blocked": "The toolchain is unavailable."}, code=6)
            self.assertEqual(blocked_build["status"], "blocked")
            self.assertEqual(self.command("resume", self.root, "--retry")["stage"], "build")

    def test_compiler_only_and_new_configuration_decision(self):
        first = self.command("compile", BRIEF, "-o", self.root)
        result = self.resume(first, translation())
        self.assertEqual(result["status"], "compiled")
        self.assertFalse(any((self.root / "builds").iterdir()))
        run = self.base / "conflict"
        pending = self.command("make", BRIEF, "-o", run, "--choices", '{"x":2}')
        decision = self.resume(pending, translation(), code=6)
        self.assertEqual(decision["status"], "choices")
        self.assertEqual(self.command("resume", run, "--choices", "{}")["stage"], "build")

    def test_existing_package_and_typed_settings(self):
        package = ROOT / "packages/line-tally"
        before = read_package(package)
        result = self.command("build", package, "-o", self.root, "--choices", '{"fold_ascii":true,"minimum":2}')
        data = read(result["request"])["input"]["contract"]
        self.assertIn("guide", data)
        self.assertEqual(data["snapshot"], before.snapshot)
        self.assertEqual(data["configuration"], {"fold_ascii": True, "minimum": 2})
        for i, choices in enumerate(('{"minimum":true}', '{"unknown":3}')):
            result = self.command("build", package, "-o", self.base / f"bad{i}", "--choices", choices, code=6)
            self.assertEqual(result["status"], "choices")
            corrected = self.command("resume", result["run"], "--choices", '{"minimum":3}')
            self.assertEqual(corrected["configuration"], {"fold_ascii": False, "minimum": 3})
        for choices in ("null", "[]"):
            bad = self.base / "bad"
            self.command("build", package, "-o", bad, "--choices", choices, code=1)
            self.assertFalse(bad.exists())
        self.assertEqual(before.snapshot, read_package(package).snapshot)
        self.command("build", self.root / "package", "-o", self.root / "package/child", code=1)
        self.assertFalse((self.root / "package/child").exists())

    def test_revise_diffs_obligations_without_changing_old_run_or_carrying_evidence(self):
        step = self.build()
        delivered = self.resume(step, evidence(step))
        revised = self.command("revise", self.root, "Call it Mochi instead.", "-o", self.base / "new", "--compile-only")
        data = read(revised["request"])["input"]
        self.assertEqual(data["baseline"], translation())
        updated = translation()
        old = updated["claims"][0]
        old.update(outputs=[], decision="superseded", reason="Title changed.")
        updated["claims"].append({**translation()["claims"][0], "id": "C2", "source": {"id": "A1", "quote": "Mochi"},
                                  "outputs": ["WEB-2", "TEST-2"], "text": "Use Mochi instead."})
        updated["package"]["requirements"][0].update(id="WEB-2", statement="Use the title Mochi.")
        updated["package"]["checks"][0].update(id="TEST-2", covers=["WEB-2"], then="The title is Mochi.")
        result = self.resume(revised, updated)
        diff = read(result["changes"])
        self.assertEqual(diff["baseline"], delivered["snapshot"])
        self.assertEqual(set(diff["retired"]), {"WEB-1", "TEST-1"})
        self.assertIn("TEST-2", diff["added"])
        self.assertIn("claims.C1", diff["changed"])
        self.assertNotIn("report", result)
        self.assertEqual(self.command("status", self.root), delivered)
        self.assertEqual(changes(translation(), translation()), {"added": {}, "retired": {}, "changed": {}})

    def test_revised_build_can_preserve_previous_implementation(self):
        step = self.build()
        first = self.resume(step, evidence(step))
        revised = self.command("revise", self.root, "Keep the title.", "-o", self.base / "new")
        new = translation()
        new["claims"][0]["basis"] = {"id": "A1", "quote": "Keep the title."}
        result = self.resume(revised, new)
        data = read(result["request"])["input"]
        self.assertEqual(data["original"]["artifact"], first["digest"])
        self.assertEqual((self.base / "new" / data["directory"] / "app/index.html").read_text(), TEXT)
        self.assertNotIn("report", result)
        self.assertNotIn("checks", data["original"])
        self.assertEqual(self.command("status", self.root), first)

    def test_exploring_a_revision_preserves_its_baseline_through_an_interruption(self):
        step = self.build()
        first = self.resume(step, evidence(step))
        self.command("resume", self.root, "--explore", code=1)
        revision = self.base / "new"
        question = self.command("revise", self.root, "Show me options.", "--explore", "-o", revision)
        reply = visual_question()
        prompt = {"id": "C2", "source": {"id": "A1", "quote": "Show me options."},
                  "origin": "explicit", "decision": "accepted", "text": "Compare alternatives.",
                  "reason": "A request to see an example.", "outputs": []}
        reply["claims"].append(prompt)
        rename = Path.rename

        def interrupt(path, target):
            if path.parent.name == ".pending" and path.name == "preview.html":
                raise KeyboardInterrupt()
            return rename(path, target)

        with patch.object(Path, "rename", interrupt):
            self.resume(question, reply, code=130)
        restored = self.command("resume", revision, code=6)
        self.assertTrue(Path(restored["preview"]).is_file())
        self.assertFalse((revision / "package").exists())
        decision = self.command("resume", revision, "--answer", "Keep Miso.")
        self.assertEqual(read(decision["request"])["input"]["baseline"], translation())
        accepted = translation()
        accepted["claims"].append(prompt)
        accepted["claims"][0]["basis"] = {"id": "A2", "quote": "Keep Miso."}
        build = self.resume(decision, accepted)
        self.assertEqual(read(build["changes"])["baseline"], first["snapshot"])
        self.assertEqual(read(build["request"])["input"]["original"]["artifact"], first["digest"])
        self.assertEqual(self.command("status", self.root), first)

    def test_optional_failure_does_not_trigger_regression(self):
        started = self.command("make", BRIEF, "-o", self.root)
        document = translation()
        document["claims"][0]["outputs"].extend(["WEB-2", "TEST-2"])
        document["package"]["requirements"].append({"id": "WEB-2", "priority": "MAY",
                                                   "statement": "Display the title in the body."})
        document["package"]["checks"].append({"id": "TEST-2", "covers": ["WEB-2"], "method": "static",
                                              "given": "HTML.", "when": "Read body.", "then": "It includes Miso."})
        step = self.resume(self.resume(started, document), files())
        proof = evidence(step)
        proof["checks"].append({"id": "TEST-2", "result": "fail", "observation": "No body."})
        result = self.resume(step, proof)
        self.assertEqual((result["required"], result["status"]), ("pass", "delivered"))
        self.assertEqual(result["requirements"]["MAY"]["WEB-2"], "fail")

    def test_interrupted_publish_recovers_at_all_three_stages(self):
        replace = Path.replace

        def interrupt(path, target):
            if path.parent.name == ".pending" and path.name == "state.json":
                raise KeyboardInterrupt()
            return replace(path, target)

        result = self.command("make", BRIEF, "-o", self.root)
        for phase in ("compile", "build", "verify"):
            self.assertEqual(result["stage"], phase)
            response = translation() if phase == "compile" else files() if phase == "build" else evidence(result)
            with patch.object(Path, "replace", interrupt):
                self.resume(result, response, code=130)
            with patch("provider.call", side_effect=AssertionError("unexpected replay")):
                result = self.command("resume", self.root, "--reply", result["reply"])
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["attempt"], 1)
        self.assertEqual(self.command("status", self.root), result)

    def test_detect_drift_of_inputs_app_zip_and_report(self):
        step = self.build()
        delivered = self.resume(step, evidence(step))
        for path in (self.root / "package/gsp.yaml", self.root / "steps/001/response.json",
                     self.root / "steps/001/record.json",
                     Path(delivered["verified_source"]) / "index.html",
                     *(Path(delivered[k]) for k in ("artifact", "report"))):
            with self.subTest(path=path):
                before = path.read_bytes()
                path.write_bytes(before + b"\n")
                self.command("status", self.root, code=1)
                path.write_bytes(before)
        self.assertEqual(self.command("status", self.root), delivered)

    def test_export_has_exact_app_contract_and_report_without_private_history(self):
        first = self.command("make", BRIEF + " Keep message marker private-XYZ.", "-o", self.root)
        self.command("export", self.root, code=1)
        step = self.resume(self.resume(first, translation()), files())
        delivered = self.resume(step, evidence(step))
        self.command("export", self.root, "-o", self.root / "package/leak.zip", code=1)
        with patch("artifact.write_zip", side_effect=OSError("disk full")):
            self.command("export", self.root, code=4)
        self.assertFalse((self.root / "delivery.zip").exists())
        result = self.command("export", self.root)
        with ZipFile(result["delivery"]) as bundle:
            members = {"package/" + name: body for name, body in inventory(delivered["package"]).items()}
            members["artifact.zip"] = Path(delivered["artifact"]).read_bytes()
            members["report.json"] = Path(delivered["report"]).read_bytes()
            self.assertEqual(set(bundle.namelist()), set(members) | {"README.txt"})
            for name, body in members.items():
                self.assertEqual(bundle.read(name), body)
        self.assertNotIn(b"private-XYZ", Path(result["delivery"]).read_bytes())
        self.command("export", self.root, code=4)
        again = self.command("export", self.root, "-o", self.base / "copy.zip")
        self.assertEqual(result["digest"], again["digest"])

    def test_verify_repeats_checks_on_the_same_bytes_without_a_build_or_old_evidence(self):
        pending = self.build(method="behavioral")
        first = self.resume(pending, evidence(pending, "blocked"), code=5)
        self.command("verify", self.root, "-o", self.root / "nested", code=1)
        self.assertFalse((self.root / "nested").exists())
        retried = self.command("verify", self.root, "-o", self.base / "verification")
        self.assertEqual(retried["stage"], "verify")
        self.assertNotIn("report", retried)
        self.assertEqual(read(retried["request"])["input"]["build"]["artifact"], first["digest"])
        self.assertEqual(read(self.base / "verification/state.json")["sources"], [])
        checked = self.resume(retried, evidence(retried, "fail"), code=5)
        self.assertEqual((checked["status"], checked["required"]), ("delivered", "fail"))
        self.assertEqual(Path(checked["artifact"]).read_bytes(), Path(first["artifact"]).read_bytes())
        self.assertNotEqual(read(checked["report"])["run"], read(first["report"])["run"])
        self.assertEqual(self.command("status", self.root), first)

    def test_running_copy_cannot_contaminate_verification_or_export(self):
        step = self.build()
        result = self.resume(step, evidence(step))
        working = Path(result["app"])
        self.assertNotEqual(working, Path(result["verified_source"]))
        (working / "__pycache__").mkdir()
        (working / "local-data").write_bytes(b"private runtime data")
        Path(result["entrypoint"]).write_text("local edit")
        self.assertEqual(self.command("status", self.root), result)
        bundle = self.command("export", self.root)
        self.assertNotIn(b"private runtime data", Path(bundle["delivery"]).read_bytes())
        with ZipFile(result["artifact"]) as app:
            self.assertEqual(app.read("index.html"), TEXT.encode())
        revision = self.command("revise", self.root, "Keep the title.", "-o", self.base / "fresh")
        self.assertEqual((Path(revision["run"]) / "original/app/index.html").read_text(), TEXT)

    def test_existing_output_and_writer_conflicts(self):
        start(self.root, brief=BRIEF)
        with self.assertRaises(FileExistsError):
            start(self.root, brief=BRIEF)
        with writing(self.root), self.assertRaises(Invalid):
            with writing(self.root):
                pass
        with writing(self.root):
            self.assertTrue((self.root / ".lock").is_file())

    def test_reject_duplicate_json_keys_even_in_build_reply(self):
        step = self.command("build", ROOT / "conformance/minimal", "-o", self.root)
        Path(step["reply"]).write_bytes(b'{"files":[],"files":[]}')
        rejected = self.command("resume", self.root)
        self.assertIn("duplicate", rejected["correction"])
        self.assertFalse(any((self.root / "builds").iterdir()))

    def test_starter_project_is_self_contained_and_does_not_overwrite(self):
        archive = skill.archive(self.base / "starter.zip", starter=True)
        with ZipFile(archive) as bundle:
            bundle.extractall(self.base)
        workspace = self.base / "GSP"
        self.assertIn(".agents/skills/gsp/SKILL.md", (workspace / "AGENTS.md").read_text())
        self.assertIn("Use GSP", (workspace / "README.md").read_text())
        comparison = (workspace / "Show-me.html").read_bytes()
        self.assertEqual(comparison, skill.ticket_preview())
        self.assertEqual(comparison.count(b"data:image/svg+xml;base64,"), 2)
        self.assertNotIn(b"<script", comparison)
        tool = workspace / ".agents/skills/gsp/tools/gsp.py"
        proc = subprocess.run([sys.executable, str(tool), "make", BRIEF], cwd=workspace,
                              capture_output=True, check=True)
        started = json.loads(proc.stdout)
        self.assertEqual(read(started["request"])["input"]["sources"][0]["text"], BRIEF)
        with self.assertRaises(FileExistsError):
            skill.archive(archive, starter=True)
        with self.assertRaises(FileExistsError):
            skill.install(workspace)

    def test_portable_skill_installs_in_new_project_and_runs_outside_repo(self):
        destination = skill.install(self.base)
        self.assertTrue((destination / "SKILL.md").is_file())
        with self.assertRaises(FileExistsError):
            skill.install(self.base)
        archive = skill.archive(self.base / "skill.zip")
        with ZipFile(archive) as bundle:
            self.assertIsNone(bundle.testzip())
            self.assertEqual(set(bundle.namelist()), {"gsp/" + k for k in skill.contents()})
        result = subprocess.run([sys.executable, str(destination / "tools/gsp.py"), "make", BRIEF],
                                cwd=self.base, capture_output=True, check=True)
        body = json.loads(result.stdout)
        self.assertEqual(body["stage"], "compile")
        root = Path(body["run"])
        self.assertEqual(root.parent, self.base / ".gsp")
        self.assertTrue((root / ".gitignore").is_file())

if __name__ == "__main__":
    unittest.main()
