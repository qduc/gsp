"""Inspect GSP packages, compile intent, build software and evaluate reports."""

import argparse
import json
import sys

import commands as agent_commands
from reader import Invalid, Unsupported, read_package
from reports import evaluate, parse_json, read_report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("validate", "check a package directory"),
        ("inspect", "show the contract, requests and resolved choices as JSON"),
        ("report", "evaluate recorded assertions without executing the artifact"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("package")
        if name == "report":
            command.add_argument("record", help="JSON report file")
            command.add_argument("--artifact", help="compare the digest of this exact file")
            command.add_argument("--require-pass", action="store_true",
                                 help="exit 5 if the reported required verdict is not pass")
        if name in ("inspect", "report"):
            command.add_argument("--choices", metavar="JSON", help="partial typed configuration object")
    agent_commands.add_commands(commands)
    args = parser.parse_args(argv)
    try:
        if args.command in agent_commands.COMMANDS:
            result, status = agent_commands.run(args)
            print(json.dumps(result, indent=2))
            return status
        package = read_package(args.package)
        m = package.manifest
        if args.command == "validate":
            print(f"Structure valid: {m['id']} {m['version']}: "
                  f"{len(package.requirements)} requirements, {len(package.checks)} checks")
            return 0
        selections = parse_json(args.choices) if args.choices is not None else None
        if args.choices is not None and not isinstance(selections, dict):
            raise Invalid("choices must be a JSON object")
        if args.command == "inspect":
            result = {
                "manifest": m, "snapshot": package.snapshot, "parameters": package.parameters,
                "configuration": package.resolve(selections or {}), "requirements": package.requirements,
                "checks": package.checks, "authorization": "none granted by inspection",
            }
        else:
            result = evaluate(package, read_report(args.record), selections=selections, artifact=args.artifact)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 5 if args.command == "report" and args.require_pass and result["required"] != "pass" else 0
    except KeyboardInterrupt:
        print("Stopped. Retained the run directory.", file=sys.stderr)
        return 130
    except (Invalid, UnicodeError, Unsupported, OSError) as exc:
        status, code = ("unsupported", 3) if isinstance(exc, Unsupported) else (
            ("unreadable", 4) if isinstance(exc, OSError) else ("invalid", 1)
        )
        print(f"{status}: {ascii(str(exc)[:300])}", file=sys.stderr)
        return code


if __name__ == "__main__":
    sys.exit(main())
