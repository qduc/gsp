"""Local, resumable agent workflow. Only a caller can select an external program."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import stat
from tempfile import TemporaryDirectory
from uuid import uuid4

import artifact
import builder
import intent
import preview
import provider
from reader import MAX_FILE, Invalid, Unsupported, identity, inventory, read_package, snapshot, string
from reports import evaluate, file_digest, parse_json, read_report

MAX_EXCHANGE = 16 << 20
MAX_BRIEF = 128 << 10
MAX_CORRECTIONS = 2
MAX_COMPARISONS = 8
ACTIVE = ("compile", "build", "verify")


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def read_bytes(path, limit=MAX_EXCHANGE):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise Invalid(f"expected a regular, private file at {path.name}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise Unsupported(f"{path.name} exceeds {limit} bytes")
    return data


def decode_reply(raw, *, files=False):
    value = parse_json(raw.decode("utf-8"), limit=MAX_EXCHANGE, allow_blank=files)
    if not isinstance(value, dict):
        raise Invalid("expected one JSON object")
    return value


def load(path):
    return decode_reply(read_bytes(path), files=True)


def save(path, value, *, replace=False):
    data = encode(value)
    if len(data) > MAX_EXCHANGE:
        raise Unsupported(f"{path.name} exceeds the agent exchange limit")
    if not replace and os.path.lexists(path):
        raise Invalid(f"refusing to overwrite {path.name}")
    with TemporaryDirectory(dir=path.parent) as tmp:
        fresh = Path(tmp) / path.name
        fresh.write_bytes(data)
        fresh.replace(path)


def directory(path):
    if not stat.S_ISDIR(path.lstat().st_mode):
        raise Invalid(f"expected an ordinary directory at {path.name}")
    return path


@contextmanager
def writing(root):
    """An OS lock releases on process exit, even after a hard interruption."""
    lock = directory(root) / ".lock"
    if os.path.lexists(lock) and not stat.S_ISREG(lock.lstat().st_mode):
        raise Invalid("invalid run lock")
    with lock.open("a+b") as stream:
        try:
            if os.name == "nt":
                import msvcrt
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise Invalid("another writer owns this run or locking is unavailable") from exc
        yield


def changes(before, after):
    """Diff by stable IDs, including negation, priority and typed default changes."""
    def flatten(reply):
        package = reply["package"]
        result = {f"manifest.{k}": v for k, v in package["manifest"].items()}
        for kind in ("requirements", "checks"):
            result.update({item["id"]: item for item in package[kind]})
        result.update({f"parameters.{k}": v for k, v in package.get("parameters", {}).items()})
        if "guide" in package:
            result["guide"] = package["guide"]
        result.update({f"claims.{item['id']}": item for item in reply["claims"]})
        return result

    old, new = flatten(before), flatten(after)
    return {
        "added": {k: new[k] for k in sorted(new.keys() - old.keys())},
        "retired": {k: old[k] for k in sorted(old.keys() - new.keys())},
        "changed": {k: {"from": old[k], "to": new[k]} for k in sorted(old.keys() & new.keys())
                    if identity(old[k]) != identity(new[k])},
    }


def add_source(state, text):
    sources = state["sources"]
    tag = f"A{len(sources)}" if sources else "B1"
    sources.append({"id": tag, "text": string(text)})
    if len(sources) > 64 or len(encode(sources)) > MAX_BRIEF:
        raise Unsupported("at most 64 messages and 128 KiB of encoded source text")


def destination(output):
    return Path(output) if output else Path(".gsp") / uuid4().hex[:12]


def recheck(previous_run, output):
    """Open a fresh verification of the same package, choices and ZIP, without regeneration."""
    previous = Run(previous_run)
    previous.validate()
    old = previous.state
    if old["phase"] != "delivered":
        raise Invalid("verify requires a completed delivery")
    output = destination(output)
    if output.resolve().is_relative_to(previous.root):
        raise Invalid("use an output outside the original run")
    job = start(output, package=previous.root / "package", choices=old["configuration"], attempts=1)
    job.state.update(phase="verify", attempt=1, builder=old["builder"])
    if "builder_key" in old:
        job.state["builder_key"] = old["builder_key"]
    job.build.mkdir()
    metadata = old["metadata"]
    job.state["metadata"] = artifact.materialize(
        job.build, {k: metadata[k] for k in ("entrypoint", "launch")}, source=previous.build / "app",
    )
    if job.state["snapshot"] != old["snapshot"] or job.state["metadata"] != metadata:
        raise Invalid("original package or artifact changed during staging")
    save(job.build / "build.json", {"builder": old["builder"], **metadata})
    save(job.root / "state.json", job.state, replace=True)
    return job


def start(output, *, brief=None, package=None, baseline=None, compile_only=False,
          choices=None, attempts=3, delegation=None, explore=False):
    """Create a fresh run. Never overwrite an earlier app, package or review."""
    root = destination(output)
    state = {
        "format": "gsp-run/1", "phase": "compile", "step": 1, "attempt": 0,
        "attempts": attempts, "sources": [], "compile_only": compile_only,
        "choices": choices if choices is not None else {}, "delegation": delegation, "explore": explore,
    }
    if delegation is not None and len(string(delegation).encode()) > MAX_BRIEF:
        raise Unsupported("delegation exceeds 128 KiB")
    if not 1 <= attempts <= 5:
        raise Invalid("choose between one and five attempts")
    if not isinstance(state["choices"], dict):
        raise Invalid("choices must be a JSON object")
    if package is not None:
        original = read_package(package)
        files = inventory(package)
        if original.snapshot != snapshot(files):
            raise Invalid("package changed during staging")
        state.update(snapshot=original.snapshot, phase="build")
        try:
            state["configuration"] = original.resolve(state["choices"])
        except Invalid as exc:
            state.update(phase="choices", reason=str(exc))
    if baseline is not None:
        previous = Run(baseline)
        previous.validate()
        if "compilation" not in previous.state or "snapshot" not in previous.state:
            raise Invalid("revise requires a previously emitted intent")
        state["sources"] = previous.state["sources"].copy()
        state["baseline"] = previous.state["snapshot"]
        state["choices"] = {**previous.state["choices"], **state["choices"]}
        if delegation is None:
            state["delegation"] = previous.state["delegation"]
        old_reply = previous.compilation()
    if package is None:
        add_source(state, brief)
    for source in (package, baseline):
        if source is not None and root.resolve().is_relative_to(Path(source).resolve()):
            raise Invalid("output must be outside the input tree")
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    (root / ".gitignore").write_bytes(b"*\n")
    (root / "steps").mkdir()
    (root / "builds").mkdir()
    if package is not None:
        target = root / "package"
        target.mkdir()
        for name, data in files.items():
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(data)
        if read_package(target).snapshot != original.snapshot:
            raise Invalid("package snapshot changed during copy")
    if baseline is not None:
        save(root / "baseline.json", old_reply)
        state["baseline_digest"] = file_digest(root / "baseline.json")
        if previous.state["attempt"]:
            # Retain the exact implementation as editing context, never its verdict.
            base = root / "original"
            base.mkdir()
            metadata = previous.state["metadata"]
            state["original"] = artifact.materialize(
                base, {k: metadata[k] for k in ("entrypoint", "launch")}, source=previous.build / "app",
            )
            if state["original"] != metadata:
                raise Invalid("original application changed during copy")
    save(root / "state.json", state)
    return Run(root)


class Run:
    def __init__(self, root):
        self.root = directory(Path(root)).resolve()
        self.state = load(self.root / "state.json")
        if self.state.get("format") != "gsp-run/1":
            raise Invalid("unrecognized run format")
        state = self.state
        if (state.get("phase") not in (*ACTIVE, "compiled", "delivered", "question", "choices", "blocked")
                or any(type(state.get(k)) is not int for k in ("attempt", "step", "attempts"))
                or not 0 <= state["attempt"] <= state["attempts"] <= 5
                or state["step"] < 1 or not isinstance(state.get("sources"), list)
                or not isinstance(state.get("choices"), dict) or type(state.get("compile_only")) is not bool
                or type(state.get("explore", False)) is not bool or "delegation" not in state):
            raise Invalid("damaged run state")
        self.steps = directory(self.root / "steps")
        self.builds = directory(self.root / "builds")

    def step(self, n=None):
        return self.steps / f"{n if n is not None else self.state['step']:03d}"

    @property
    def build(self):
        return self.builds / f"{self.state['attempt']:02d}"

    def commit(self, phase):
        state = self.state
        state.update(phase=phase, step=state["step"] + 1)
        save(self.root / "state.json", state, replace=True)

    def compilation(self):
        step = directory(self.step(self.state["compilation"]))
        path = step / "response.json"
        if file_digest(path) != self.state["compilation_digest"]:
            raise Invalid("compilation record changed")
        for name, digest in self.state.get("records", {}).items():
            if name not in ("record.json", "changes.json", "preview.html") or file_digest(step / name) != digest:
                raise Invalid("intent record changed")
        return load(path)

    def validate(self):
        """Check snapshots before sending to an agent and again before accepting a reply."""
        state = self.state
        if "baseline" in state and file_digest(self.root / "baseline.json") != state["baseline_digest"]:
            raise Invalid("baseline changed")
        if "compilation" in state:
            self.compilation()
        if "original" in state:
            self.original = artifact.verify_artifact(self.root / "original", state["original"])
        if "snapshot" in state:
            self.package = read_package(self.root / "package")
            if self.package.snapshot != state["snapshot"]:
                raise Invalid("package changed during run")
            if "configuration" in state:
                self.package.resolve(state["configuration"], complete=True)
        if state["attempt"]:
            self.contents = artifact.verify_artifact(directory(self.build), state["metadata"])
            if load(self.build / "build.json") != {"builder": state["builder"], **state["metadata"]}:
                raise Invalid("build metadata changed during run")
            if "report" in state:
                path = self.build / "report.json"
                if state["report"] != file_digest(path):
                    raise Invalid("report changed during run")
                self.verdict = evaluate(self.package, read_report(path), selections=state["configuration"],
                                        artifact=self.build / "artifact.zip")

    def request(self, mode):
        state = self.state
        phase = state["phase"]
        if phase == "compile":
            prompt = intent.instructions()
            # Preserve the exact request bytes for pending jobs prepared before previews.
            if "explore" in state:
                prompt += "\n" + preview.instructions()
            data = {"sources": state["sources"]}
            if state.get("explore"):
                data["explore"] = True
                prompt += ("\nThe author is exploring. Return blocked with a preview and a Q001 "
                           "question or E001 conflict. Make the alternatives concrete. If they "
                           "already saw an example, change the approach. Do not emit a package.")
            if state["delegation"] is not None:
                data["delegation"] = state["delegation"]
            if "baseline" in state:
                data["baseline"] = load(self.root / "baseline.json")
                prompt += ("\nRevise the baseline in light of the latest source. Preserve unrelated "
                           "content, IDs and choices. Retire reversed obligations, use new IDs for "
                           "replacements, retain superseded claims, and update affected checks.")
            if "compilation" in state:
                data["previous"] = self.compilation()
                data["previous"].pop("preview", None)
            if state.get("comparisons"):
                data["shown"] = state["comparisons"][-1]
                if len(state["comparisons"]) > 1:
                    data["earlier"] = state["comparisons"][:-1]
                prompt += ("\nThe shown and earlier views are proposals. Interpret reactions using their "
                           "round numbers, labels and descriptions. Ask if a reference cannot be resolved. "
                           "Only the author's words can accept a choice. An example, click, silence or "
                           "uncertainty grants no authority. Preserve any concrete corrections even "
                           "when the author is unsure about the rest.")
        else:
            prompt = builder.instructions(phase, mode)
            data = {"contract": builder.contract(self.package, self.root / "package", state["configuration"])}
            if state["attempt"]:
                data["build"] = state["metadata"]
                if mode == "host":
                    data["directory"] = str(self.build.relative_to(self.root))
                else:
                    data["files"] = self.contents
                if mode == "verifier":
                    data["archive"] = "artifact.zip"
                    prompt += "\nThe exact ZIP is artifact.zip in your working directory. Check its digest before testing."
                if phase == "build":
                    data["repair"] = self.verdict["exceptions"]
            elif "original" in state:
                prompt += ("\nRevise the earlier implementation to fit this updated contract. "
                           "Preserve unrelated features and design. Do not reuse earlier evidence.")
                data["original"] = state["original"]
                if mode == "host":
                    data["directory"] = "original"
                else:
                    data["files"] = self.original
            if mode == "host" and "directory" in data:
                prompt += ("\nThe input directory is relative to the run root. It contains app/ "
                           "with the source files and artifact.zip with those exact bytes.")
        if "correction" in state:
            data["correction"] = state["correction"]
            prompt += "\nThe previous response was invalid. Correct the stated error and return a full replacement."
        return {"protocol": "gsp-agent/1", "stage": phase, "instructions": prompt, "input": data}

    def prepare(self):
        """Materialize a handoff for the current coding agent. No subprocess is needed."""
        step = self.step()
        if not step.exists():
            step.mkdir()
        directory(step)
        path = step / "request.json"
        request = self.request("host")
        if path.exists():
            if read_bytes(path) != encode(request):
                raise Invalid("agent request changed during run")
        else:
            save(path, request)
        if self.state["phase"] == "build" and not (step / "source").exists():
            (step / "source").mkdir()
        return path

    def accept_compile(self, reply, output):
        state = self.state
        sketch = None
        if "preview" in reply:
            if reply.get("status") != "blocked":
                raise Invalid("keep the preview private and blocked until the author decides")
            sketch = reply.pop("preview")
            prior = self.compilation().get("preview") if "compilation" in state else None
            page = preview.render(sketch, previous=prior)
            (output / "preview.html").write_bytes(page)
        elif state.get("explore"):
            raise Invalid("exploration requires a blocked reply with a visual preview")
        record = intent.compile_intent(state["sources"], reply, output, delegation=state["delegation"])
        if sketch is not None:
            record["preview"] = {"question": sketch["question"].strip(),
                                 "views": [{"label": v["label"].strip(), "alt": v["alt"].strip()}
                                           for v in sketch["views"]]}
            history = state.get("comparisons", [])
            number = history[-1]["round"] + 1 if history else 1
            # Retain the first comparison and recent rounds without copying the drawings.
            if len(history) == MAX_COMPARISONS:
                history = history[:1] + history[2:]
            state["comparisons"] = [*history, {"round": number, **record["preview"]}]
        save(output / "record.json", record)
        if record["status"] == "blocked":
            if all(row["code"] in ("E002", "E003", "W001") for row in record["diagnostics"]):
                raise Invalid("Correct the translation: " + " ".join(row["message"] for row in record["diagnostics"]))
            return "question"
        if "baseline" in state:
            diff = changes(load(self.root / "baseline.json"), reply)
            save(output / "changes.json", {"baseline": state["baseline"], **diff})
        state.pop("comparisons", None)
        state.update(snapshot=record["snapshot"])
        if state["compile_only"]:
            return "compiled"
        self.package = read_package(output / "package")
        return self.resolve()

    def resolve(self):
        try:
            self.state["configuration"] = self.package.resolve(self.state["choices"])
        except Invalid as exc:
            self.state["reason"] = str(exc)
            return "choices"
        self.state.pop("reason", None)
        return "build"

    def accept_build(self, reply, actor, mode, output):
        state = self.state
        if reply.keys() == {"blocked"}:
            state["reason"] = string(reply["blocked"])
            return "blocked"
        source = None
        if mode == "host":
            path = directory(self.step() / "source")
            if any(path.iterdir()):
                source = path
        attempt = state["attempt"] + 1
        stage = output / "bundle"
        stage.mkdir()
        metadata = artifact.materialize(stage, reply, source=source)
        artifact.verify_artifact(stage, metadata)
        save(stage / "build.json", {"builder": actor, **metadata})
        state.update(metadata=metadata, attempt=attempt, builder=actor)
        state.pop("report", None)
        return "verify"

    def accept_verify(self, reply, actor, mode, output, actor_key):
        state = self.state
        relationship = "unknown"
        if "builder_key" in state:
            relationship = "self" if actor_key == state["builder_key"] else "associated"
        report, verdict = builder.report(self.package, state["configuration"], self.build,
                                          state["metadata"], reply, builder=state["builder"],
                                          verifier=actor, mode=mode, relationship=relationship)
        path = output / "report.json"
        save(path, report)
        state["report"] = file_digest(path)
        if verdict["required"] == "fail" and state["attempt"] < state["attempts"]:
            return "build"
        # Apps can produce caches and user data as soon as they are opened.
        # Keep the launch copy separate from the verified tree and the export.
        shutil.copytree(self.build / "app", output / "app")
        state["working_copy"] = True
        return "delivered"

    def recover(self):
        """Finish an interrupted publish. Only the final state rename advances a step."""
        step = self.step()
        pending = step / ".pending"
        if not os.path.lexists(pending):
            return
        future = load(directory(pending) / "state.json")
        if future.get("step") != self.state["step"] + 1:
            raise Invalid("stale pending step")
        build = self.builds / f"{future['attempt']:02d}"
        destinations = {"package": self.root / "package", "bundle": build, "report.json": build / "report.json",
                        "app": self.root / "app"}
        for name in ("response.json", "transport.json", "error.json", "record.json", "changes.json",
                     "preview.html", *destinations):
            source = pending / name
            if not os.path.lexists(source):
                continue
            destination = destinations.get(name, step / name)
            if os.path.lexists(destination):
                raise Invalid(f"conflict publishing {name}")
            source.rename(destination)
        (pending / "state.json").replace(self.root / "state.json")
        self.state = future
        pending.rmdir()
        return step

    def accept(self, raw, actor, mode, actor_key):
        """Publish a recoverable batch only after validating the entire response."""
        state, step = self.state, self.step()
        previous = state.copy()
        phase = state["phase"]
        with TemporaryDirectory(dir=step) as tmp:
            batch, output = Path(tmp) / "batch", Path(tmp) / "outputs"
            batch.mkdir()
            output.mkdir()
            receipt = batch / "response.json"
            receipt.write_bytes(raw)
            save(batch / "transport.json", {"actor": actor, "mode": mode, "key": actor_key})
            try:
                if phase != "build" and len(raw) > MAX_FILE:
                    raise Unsupported("compiler and verifier responses are limited to 1 MiB")
                reply = decode_reply(raw, files=phase == "build")
                if phase == "compile":
                    next_phase = self.accept_compile(reply, output)
                    state.update(compilation=state["step"], compilation_digest=file_digest(receipt))
                    state["records"] = {p.name: file_digest(p) for p in output.glob("*.json")}
                    if (output / "preview.html").is_file():
                        state["records"]["preview.html"] = file_digest(output / "preview.html")
                elif phase == "build":
                    next_phase = self.accept_build(reply, actor, mode, output)
                    if next_phase == "verify":
                        state["builder_key"] = actor_key
                else:
                    next_phase = self.accept_verify(reply, actor, mode, output, actor_key)
            except (Invalid, Unsupported, UnicodeError, preview.InvalidPreview) as exc:
                state = previous
                state["correction"] = str(exc)[:600]
                save(batch / "error.json", {"error": state["correction"]})
                next_phase = phase
            else:
                state.pop("correction", None)
                for item in output.iterdir():
                    item.rename(batch / item.name)
            save(batch / "state.json", {**state, "phase": next_phase, "step": state["step"] + 1})
            batch.rename(step / ".pending")
        self.recover()
        return "correction" not in self.state

    def export(self, path=None):
        """Copy an allowlist into one local handoff, excluding conversation and history."""
        self.validate()
        state = self.state
        if state["phase"] not in ("compiled", "delivered"):
            raise Invalid("finish the current stage before exporting")
        output = Path(path) if path else self.root / "delivery.zip"
        for tree in ("package", "steps", "builds", "original", "app"):
            if output.resolve().is_relative_to(self.root / tree):
                raise Invalid("export must be outside package, build and history trees")
        files = inventory(self.root / "package")
        if snapshot(files) != self.package.snapshot:
            raise Invalid("package changed before export")
        payload = {"package/" + k: v for k, v in files.items()}
        about = [self.package.manifest["name"], "", "package/ contains the reusable GSP 0.1 contract.",
                 "Review package text, application files and launch instructions before use."]
        if state["phase"] == "delivered":
            payload["artifact.zip"] = read_bytes(self.build / "artifact.zip")
            payload["report.json"] = read_bytes(self.build / "report.json")
            about.extend(["", "Extract artifact.zip into a clean folder.",
                          "Start with " + state["metadata"]["entrypoint"], state["metadata"]["launch"],
                          "", "The reported required verdict is " + self.verdict["required"] + ".",
                          "Review report.json for individual results, evidence and limitations."])
        payload["README.txt"] = ("\n".join(about) + "\n").encode("utf-8")
        with TemporaryDirectory(dir=output.parent) as tmp:
            finished = Path(tmp) / "delivery.zip"
            with finished.open("xb") as stream:
                artifact.write_zip(stream, payload)
            # Publish only complete bytes and never overwrite an existing file.
            os.link(finished, output)
        return {"run": str(self.root), "status": "exported", "delivery": str(output.resolve()),
                "digest": file_digest(output)}

    def result(self):
        state = self.state
        phase = state["phase"]
        result = {"run": str(self.root), "status": phase}
        if "compilation" in state and phase != "compile":
            step = self.step(state["compilation"])
            result["record"] = str(step / "record.json")
            record = load(step / "record.json")
            result["diagnostics"] = record["diagnostics"]
            if phase == "question" and "preview" in record:
                result["preview"] = str(step / "preview.html")
                result.update(record["preview"])
            if "baseline" in state and "snapshot" in state:
                result["changes"] = str(step / "changes.json")
        if "snapshot" in state:
            result["package"] = str(self.root / "package")
            result["snapshot"] = state["snapshot"]
        if "configuration" in state:
            result["configuration"] = state["configuration"]
        if "reason" in state:
            result["reason"] = state["reason"]
        if state["attempt"]:
            app = (self.root if state.get("working_copy") else self.build) / "app"
            result.update(attempt=state["attempt"], app=str(app),
                          entrypoint=str(app / state["metadata"]["entrypoint"]),
                          verified_source=str(self.build / "app"),
                          launch=state["metadata"]["launch"], artifact=str(self.build / "artifact.zip"),
                          digest=state["metadata"]["artifact"])
            if "report" in state:
                result.update(report=str(self.build / "report.json"), required=self.verdict["required"],
                              checks=self.verdict["checks"], limitations=self.verdict["limitations"],
                              exceptions=self.verdict["exceptions"], requirements=self.verdict["requirements"],
                              scope=self.verdict["scope"])
        if phase in ACTIVE:
            result.update(status="needs_agent", stage=phase, request=str(self.step() / "request.json"),
                          reply=str(self.step() / "reply.json"))
            if "correction" in state:
                result["correction"] = state["correction"]
        return result

    def advance(self, *, agent="host", verifier=None, timeout=600, answer=None, choices=None,
                reply=None, status_only=False, retry=False, explore=False):
        """Drive authorized stages. A resumed run never starts a saved executable."""
        if not status_only:
            recovered = self.recover()
            if recovered is not None and reply is not None:
                if read_bytes(recovered / "response.json") != reply:
                    raise Invalid("finished an interrupted reply, check status before submitting another")
                reply = None
        state = self.state
        self.validate()
        if status_only:
            return self.result(), 0
        if retry:
            if state["phase"] != "blocked":
                raise Invalid("retry requires a blocked build")
            state.pop("reason", None)
            self.commit("build")
        if answer is not None or explore:
            if state["phase"] != "question":
                raise Invalid("an answer or exploration requires a pending compiler question")
            state["explore"] = explore
            if not explore:
                add_source(state, answer)
            self.commit("compile")
        if choices is not None:
            if state["phase"] != "choices" or not isinstance(choices, dict):
                raise Invalid("expected choices for a pending configuration decision")
            state["choices"] = choices
            self.commit(self.resolve())
        if reply is not None and state["phase"] not in ACTIVE:
            raise Invalid("there is no pending agent stage")
        corrections = 0
        while self.state["phase"] in ACTIVE:
            state = self.state
            self.validate()
            self.prepare()
            reviewing = state["phase"] == "verify"
            selected = verifier if reviewing and verifier else agent
            if reply is not None or selected == "host":
                mode, actor, actor_key = "host", "GSP host agent", "host"
                path = self.step() / "reply.json"
                if reply is None and not os.path.lexists(path):
                    return self.result(), 0
                raw = reply if reply is not None else read_bytes(path)
                reply = None
            else:
                if os.path.lexists(self.step() / "reply.json"):
                    raise Invalid("a host reply is waiting, resume it before switching providers")
                if reviewing:
                    mode = "verifier" if verifier and selected != "codex" else "review"
                else:
                    mode = "agent"
                actor = "GSP adapter " + Path(selected).name
                task = self.request(mode)
                if len(encode(task)) > MAX_EXCHANGE:
                    raise Unsupported("request exceeds 16 MiB, use the host workflow")
                try:
                    actor_key = provider.actor_key(selected)
                    archive = read_bytes(self.build / "artifact.zip") if mode == "verifier" else None
                    raw = provider.call(selected, task, timeout=timeout, archive=archive)
                except provider.ProviderError as exc:
                    return {**self.result(), "status": "agent_error", "reason": str(exc)}, 7
                self.validate()
            if self.accept(raw, actor, mode, actor_key):
                corrections = 0
            else:
                corrections += 1
                if corrections > MAX_CORRECTIONS:
                    self.prepare()
                    return {**self.result(), "status": "invalid"}, 1
        self.validate()
        result = self.result()
        if self.state["phase"] in ("question", "choices", "blocked"):
            return result, 6
        if self.state["phase"] == "delivered" and result["required"] != "pass":
            return result, 5
        return result, 0
