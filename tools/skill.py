"""Install a self-contained project skill or build a portable skill ZIP."""

import argparse
import os
from pathlib import Path
import shutil
import stat
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import preview

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("gsp", "commands", "workflow", "intent", "preview", "artifact", "builder", "provider", "reader", "reports")
SCHEMAS = ("manifest", "requirements", "verification", "configuration", "report")
WELCOME = """# Your GSP workspace

Open this folder in your coding agent and try a request.

> Use GSP and build me a stopwatch.

Replace the stopwatch with your idea. If you're unsure, say “Show me.”
Open Show-me.html to see how a comparison works.

If your agent needs a pointer, ask it to read .agents/skills/gsp/SKILL.md.
It needs file and command access, Python 3.11+ and the two packages listed
in .agents/skills/gsp/tools/requirements.txt. No separate model key is needed.

Keep .gsp/ private. It holds the conversation and prior builds. Review the
delivered files before running or sharing them.
"""
PROJECT = """# Project instructions

When the user asks to use GSP, follow the project skill at
.agents/skills/gsp/SKILL.md from brief through delivery.
"""


def ticket_preview():
    """A fictional, offline example. No private run or agent is needed."""
    sample = ROOT / "experiments/intent"
    return preview.render({
        "question": "How would you pick two seats?",
        "views": [
            {"label": "Suggest a pair", "alt": "The theater offers two seats together in the center.",
             "svg": (sample / "suggest.svg").read_text(encoding="utf-8")},
            {"label": "Let me pick", "alt": "I choose seats B3 and B4 on a map of the theater.",
             "svg": (sample / "pick.svg").read_text(encoding="utf-8")},
        ],
    })


def contents():
    files = {"SKILL.md": ROOT / ".agents/skills/gsp/SKILL.md"}
    for name in ("LICENSING.md", "tools/requirements.txt", *(f"tools/{m}.py" for m in MODULES),
                 *(f"schemas/0.1/{s}.schema.json" for s in SCHEMAS)):
        files[name] = ROOT / name
    return files


def install(project):
    """Copy only trusted runtime inputs into a new, project-scoped skill."""
    path = project.resolve(strict=True)
    for part in (".agents", "skills"):
        path = path / part
        path.mkdir(exist_ok=True)
        if not stat.S_ISDIR(path.lstat().st_mode):
            raise ValueError(f"expected an ordinary directory at {path}")
    destination = path / "gsp"
    if os.path.lexists(destination):
        raise FileExistsError(f"refusing to replace {destination}")
    with TemporaryDirectory(dir=path) as tmp:
        staged = Path(tmp) / "gsp"
        for name, source in contents().items():
            target = staged / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        staged.rename(destination)
    return destination


def archive(path, *, starter=False):
    prefix = "GSP/.agents/skills/gsp/" if starter else "gsp/"
    files = {prefix + name: source.read_bytes() for name, source in contents().items()}
    if starter:
        files.update({"GSP/README.md": WELCOME.encode(), "GSP/AGENTS.md": PROJECT.encode(),
                      "GSP/Show-me.html": ticket_preview()})
    with TemporaryDirectory(dir=path.parent) as tmp:
        finished = Path(tmp) / "skill.zip"
        with ZipFile(finished, "x") as bundle:
            for name, data in sorted(files.items()):
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                bundle.writestr(entry, data, compress_type=ZIP_DEFLATED)
        os.link(finished, path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--project", type=Path, help="existing workspace to receive .agents/skills/gsp")
    destination.add_argument("--zip", type=Path, help="new portable ZIP file")
    destination.add_argument("--starter", type=Path, help="new ZIP with a ready-to-open project folder")
    args = parser.parse_args()
    try:
        print(install(args.project) if args.project else archive(args.zip or args.starter, starter=bool(args.starter)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
