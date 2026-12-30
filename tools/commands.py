"""Command-line entry points for the optional GSP agent workflow."""

from pathlib import Path
import sys

from reader import Invalid, Unsupported
from reports import parse_json
from workflow import MAX_BRIEF, MAX_EXCHANGE, Run, read_bytes, recheck, start, writing

COMMANDS = {
    "make": "turn a brief into a package, app and verification report",
    "compile": "turn a brief into a validated GSP package only",
    "build": "build and verify an existing package",
    "verify": "retest an existing delivery in a fresh run without rebuilding",
    "revise": "compile feedback in a fresh run and compare with the previous package",
    "resume": "continue a run with an agent reply or author decision",
    "status": "check run integrity and show current outputs",
    "export": "bundle the contract and latest delivery without private run history",
}


def add_commands(commands):
    for name, description in COMMANDS.items():
        command = commands.add_parser(name, help=description, description=description)
        if name in ("resume", "status", "revise", "export", "verify"):
            command.add_argument("run", type=Path, help="private run directory")
        if name == "export":
            command.add_argument("-o", "--output", type=Path, help="new ZIP, defaults to RUN/delivery.zip")
            continue
        if name == "status":
            continue
        if name in ("compile", "make", "revise"):
            command.add_argument("brief", help="author request or change, or - to read stdin")
            command.add_argument("--explore", action="store_true", help="show visual directions before committing to a contract")
            command.add_argument("--delegate", help="explicit scope of author-delegated product decisions")
        if name == "build":
            command.add_argument("package", type=Path, help="read-only GSP package")
        if name == "revise":
            command.add_argument("--compile-only", action="store_true", help="stop for review before building")
        if name == "resume":
            inputs = command.add_mutually_exclusive_group()
            inputs.add_argument("--explore", action="store_true", help="show another example without recording an answer")
            inputs.add_argument("--reply", help="host reply JSON file or - for stdin, defaults to the current step's reply.json")
            inputs.add_argument("--retry", action="store_true", help="retry a blocked build after resolving its prerequisite")
            inputs.add_argument("--answer", help="answer a compiler question, or - for stdin")
            inputs.add_argument("--choices", help="resolve a pending configuration with a JSON object")
        else:
            command.add_argument("-o", "--output", type=Path, help="new directory, defaults to .gsp/<run>")
            if name not in ("compile", "verify"):
                command.add_argument("--choices", help="typed consumer choices as a JSON object")
                command.add_argument("--attempts", type=int, choices=range(1, 6), default=3,
                                     help="maximum complete builds including repairs, default 3")
        command.add_argument("--agent", default="host", help="host (current agent), codex, or trusted executable path")
        if name != "compile":
            command.add_argument("--verifier", help="trusted verification executable path, or host for local tests")
        command.add_argument("--timeout", type=int, default=600, help="seconds per external agent call, default 600")


def stdin(limit):
    data = sys.stdin.buffer.read(limit + 1)
    if len(data) > limit:
        raise Unsupported("input exceeds size limit")
    return data


def message(text):
    return stdin(MAX_BRIEF).decode("utf-8") if text == "-" else text


def run(args):
    name = args.command
    if name == "export":
        return Run(args.run).export(args.output), 0
    if name == "status":
        return Run(args.run).advance(status_only=True)
    if not 1 <= args.timeout <= 3600:
        raise Invalid("timeout must be between 1 and 3600 seconds")
    options = dict(agent=args.agent, verifier=getattr(args, "verifier", None), timeout=args.timeout)
    if name == "verify":
        job = recheck(args.run, args.output)
        with writing(job.root):
            return job.advance(**options)
    choices = parse_json(args.choices) if getattr(args, "choices", None) is not None else None
    if getattr(args, "choices", None) is not None and not isinstance(choices, dict):
        raise Invalid("choices must be a JSON object")
    if name == "resume":
        reply = None
        if args.reply is not None:
            reply = stdin(MAX_EXCHANGE) if args.reply == "-" else read_bytes(Path(args.reply))
        with writing(args.run):
            return Run(args.run).advance(**options, reply=reply, answer=message(args.answer),
                                         choices=choices, retry=args.retry, explore=args.explore)
    job = start(
        args.output, package=getattr(args, "package", None), brief=message(getattr(args, "brief", None)),
        baseline=getattr(args, "run", None), compile_only=name == "compile" or getattr(args, "compile_only", False),
        choices=choices, attempts=getattr(args, "attempts", 3), delegation=getattr(args, "delegate", None),
        explore=getattr(args, "explore", False),
    )
    with writing(job.root):
        return job.advance(**options)
