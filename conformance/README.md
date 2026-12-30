# GSP 0.1 conformance exercises

These public data files are informative examples of the [working draft](../spec/0.1/README.md). Compare implementations against the same repository revision. Passing the vectors establishes agreement on those inputs only.

## Reader

[reader.json](reader.json) is a UTF-8 JSON array. Each case has a stable test `id`, a chapter number `rule`, an expected reader outcome `expect`, and ordered `changes`. Begin every case with a new byte-preserving copy of the three files under [minimal](minimal/gsp.yaml). Apply each change in order.

- A `path` is relative to the copy. Create any necessary parent directories. Keep the fixture harness separate from the reader.
- With `write`, replace the file with the UTF-8 bytes of the given string, without an added newline.
- With `find` and `replace`, require exactly one literal occurrence, then substitute once. A missing or repeated match means a broken fixture.
- Keep filenames and LF endings intact. Inspect the resulting root as data. Compare the reader outcome, not diagnostic text or field ordering. Never execute the content of a fixture.

Any reader exposing the [exit codes](../tools/README.md#limits-and-status-codes) can use the Python 3.11+ standard-library harness. Supply a trusted reader command. It receives one additional argument, the directory path. Each case has a 15-second process timeout. The harness is not a sandbox.

```sh
python3 tools/conformance.py -- ruby --disable-gems tools/check.rb
python3 tools/conformance.py -- python3 tools/gsp.py validate
```

For the second command install the [Python dependencies](../tools/README.md#inspect-and-resolve-with-python) first. The current suite has 87 cases covering 21 valid, 64 invalid and 2 unsupported directories. Preserve disagreements with the fixture ID and exact reader version. See the [blinded Node reader exercise](../experiments/reader/README.md) for two examples.

## Resolver

[choices.json](choices.json) uses `package` to name a directory in [packages](../packages/line-tally/README.md), except `minimal` which is the local baseline. Supply `input` as a partial map. Compare to the exact typed `resolved` map or reject when `invalid` is true. The 14 examples distinguish strings, booleans and integers.

## Verification

[verdict.json](verdict.json) isolates the aggregation step. The maps `requirements` and `covers` associate IDs with priorities and coverage respectively. Each of the 13 cases starts with the original maps, optionally overrides priorities using `replace_priorities`, and supplies check results in `checks`. Missing checks are unrun. Each optional `findings` pair gives a requirement ID and an additional negative result. Compare the overall `required` verdict and every per-requirement assertion in `expect` where present. This shorthand is only for vectors. Exchange actual observations using the [report profile](../rfcs/0007-provenance.md).

[blocked.json](blocked.json) is a synthetic incomplete run bound to the minimal snapshot. The [Line Tally pilot](../experiments/line-tally/README.md) includes four observed reports and artifacts. Try swapping the two configurations' files or supplying another package. A consumer should reject both mismatches before computing a verdict.

## Local regression tests

```sh
python3 -m unittest discover -s tools -p 'test*.py'
ruby --disable-gems tools/test.rb
```

The Python suite runs the shared reader, resolver and verdict vectors in process, checks all example configurations, report and artifact bindings, schema syntax, malformed input, filesystem boundaries, CLI behavior and the embedded intent-compiler example. It also exercises the [agent workflow](../docs/build.md) with scripted local adapters, including a repair, restart, revision and portable handoff. It needs no model login. The Ruby suite adds filesystem, parser and CLI regressions. Diagnostic text may differ. Filesystem tests assume a POSIX environment with links. Neither command runs a generated product.

Separately, after reviewing the included files and authorizing local execution, use `python3 experiments/line-tally/replay.py` with Node.js 24 and Python 3.12. See the [replay instructions](../experiments/line-tally/README.md#replay) for interpretation and limits.

## Beyond fixtures

Readers also need review of snapshot isolation and resource accounting. Creators, builders and verifiers need a human review of semantic coverage, stable IDs across edits, supported capabilities, external authorizations, stopped actions, artifact bindings and evidence quality. Use the [review guide](../docs/review.md) to record these checks and the [threat model](../docs/threat-model.md) for authority boundaries.
