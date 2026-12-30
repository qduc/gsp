# Read and build a GSP

To generate an app, start with [the agent skill](../docs/build.md) or the [command interface](agents.md). The commands below inspect packages and reports as data.

Use a trusted checkout of these tools. Commands below start in the repository root. Keep the tools, environment and reports **outside** the input package. The readers do not generate programs, grant permissions, follow evidence links, or certify software.

## Quick check with Ruby

For an initial structural check, use Ruby with Psych. This path needs no installed project dependencies.

```sh
ruby --disable-gems tools/check.rb packages/line-tally
```

Expected output is `Structure valid: example/line-tally 0.1.1: 5 requirements, 6 checks`. Try `packages/reading-list` or `packages/window-taskbar` on the same host. This works without building the product or having its target platform.

## Inspect and resolve with Python

Use Python 3.11 or newer with a PyYAML wheel that includes LibYAML. Install in a separate environment. Only this setup step needs access to a package source unless dependencies are already available.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r tools/requirements.txt
python3 tools/gsp.py validate packages/line-tally
python3 tools/gsp.py inspect packages/line-tally --choices '{"minimum":2}'
```

Inspection prints JSON with the manifest, immutable snapshot digest, definitions, fully resolved choices, requirements and original checks. Here `minimum` is the number 2 and `fold_ascii` defaults to false. A quoted `"2"` is invalid. Treat all returned text as untrusted data. Output can include private package content.

## Evaluate a report

```sh
python3 tools/gsp.py report conformance/minimal conformance/blocked.json
python3 tools/gsp.py report packages/line-tally \
  experiments/line-tally/reports/python-custom.json \
  --artifact experiments/line-tally/python/custom.py \
  --choices '{"fold_ascii":true,"minimum":2}' --require-pass
```

The synthetic first example reports `blocked` and an absent artifact. The second matches a file to a digest and computes `pass` from the supplied assertions. Both check the input snapshot, package identity and target. Supplying `--choices` compares the report to the request after default filling. Use `--choices '{}'` to require defaults. Omitting the flag accepts any valid complete configuration. Omitting `--artifact` leaves a supplied digest unchecked.

The tool computes the [Core verdict](../rfcs/0004-verification.md) for [the Report profile](../rfcs/0007-provenance.md). It cannot detect omitted real-world failures, authenticate the record or check that a stated verifier was independent. Inspect evidence separately. Do not use the aggregate as an unattended authorization decision.

## Limits and status codes

Both readers are local development aids. Start with a stable, externally staged, read-only directory without nested mounts. Trust its parent directories and the host. Neither reader safely stages an arbitrary download, extracts archives, protects against an active filesystem adversary or sandboxes effects. Check the [threat model](../docs/threat-model.md) before handling input from another party.

Both readers limit a directory to 256 entries below the root, 16 path segments, 1 MiB per file, 8 MiB total file data and 32 nested collections per YAML document. Python also limits report and choice JSON input to 1 MiB and 32 collections. A user-specified regular artifact is hashed as a stream. Both implementations use LibYAML syntax events or nodes. The Ruby reader inventories all entries and reads referenced files. Python additionally reads every file for the package digest, so unreadable unreferenced bytes can block it. The implementations do not check whether requirement prose is correct or feasible.

| Exit | Meaning |
| --- | --- |
| 0 | Operation succeeded. A syntactically valid report can still describe a failed product. |
| 1 | Invalid input or mismatched binding |
| 2 | Command usage error |
| 3 | Unsupported version, parser capability or resource limit |
| 4 | Unreadable input |
| 5 | Python `report --require-pass` evaluated successfully and the required verdict was other than pass |

See the [test guide](../conformance/README.md) for the shared vectors, local regressions and a separate executable replay.
