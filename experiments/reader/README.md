# Reading the draft with a different YAML parser

The Ruby and Python readers share LibYAML. To check whether agreement depended on that parser, a fresh gpt-6.2-sol session received only the [Core text](../../spec/0.1/README.md), the command-line exit convention and a request to use Node.js 24 with the pure JavaScript `yaml` package. Its brief excluded all other repository files, schemas, fixtures and other implementations. The implementation was tested against the project vectors only after the first handoff. All work was coordinated within this project.

## What disagreed

The first version at `5a27864089b3f270b29d490889e57e71a386acce` with `yaml` 2.8.2 matched 84 of 85 cases. It classified the escape `\U00110000` as an I/O error after an exception from the parser. The input is malformed. The probe now rejects escaped code points beyond U+10FFFF before composition.

A follow-up comparison also found a rejection of an embedded U+FEFF in a plain scalar. The BOM restriction applies at the beginning of the file. Two new cases cover the difference. We aligned cross-device rejection with the local readers and updated the pinned parser to 2.9.1. On Linux x86_64 with Node.js 24.22.3 the revised probe matched all 87 cases and accepted all three example packages. The fixes came **after** seeing the cases. This is evidence of portability on these examples, under shared project control.

## Reproduce

Run from the repository root. Installation needs npm registry access or a suitable cache. The probe itself works offline.

```sh
npm ci --prefix experiments/reader --ignore-scripts --no-audit --no-fund
node experiments/reader/check.cjs packages/line-tally
python3 tools/conformance.py -- node experiments/reader/check.cjs
```

This is a Linux experiment for trusted, stable, externally staged directories with case-sensitive names, controlled ancestors and no nested mounts. The caller must exclude same-device bind mounts and concurrent changes. The probe checks metadata and device boundaries but cannot provide a snapshot. It uses the [same limits](../../tools/README.md#limits-and-status-codes) as the local readers. Parser-specific token and stack handling should be rechecked on upgrades. It does not resolve settings, verify software or establish conformance beyond the reported observations.
