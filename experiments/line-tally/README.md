# Can two builders deliver the same Line Tally?

**Local interoperability pilot · 29 December 2026** · [Package 0.1.1](../../packages/line-tally/README.md) · [Current edition index](../../spec/0.1/README.md)

The pilot used the Core and Report profile at Git revision `75805c76f9f72eecd3b44655cbce0368a6290cce`.

All four builds passed the six registered checks under the tested conditions. They also matched five supplemental probes each. The original Python and JavaScript source files, expected bytes, commands and four scoped reports are included here. This is a project-run pilot under shared control. **There is no claim of independent certification or general agent compatibility.**

| Builder and artifact | Build settings `fold_ascii`, `minimum` | Static review | Registered invocations | Extra probes | Report |
| --- | --- | --- | --- | --- | --- |
| [Python · gpt-6.2-sol](python/default.py) | false, 1 | 1/1 | 6/6 | 5/5 | [Default](reports/python-default.json) |
| [Python · gpt-6.2-sol](python/custom.py) | true, 2 | 1/1 | 6/6 | 5/5 | [Custom](reports/python-custom.json) |
| [Node · gpt-6.1-terra](node/default.cjs) | false, 1 | 1/1 | 6/6 | 5/5 | [Default](reports/node-default.json) |
| [Node · gpt-6.1-terra](node/custom.cjs) | true, 2 | 1/1 | 6/6 | 5/5 | [Custom](reports/node-custom.json) |

## Method

Two fresh coding agents received the same five package files and separate empty output locations. Each was told to read only the package, record the two documented configurations, produce one standalone file per configuration in its assigned runtime, and inspect TEST-1 without executing anything. They received no other builder's output, reference app or hidden implementation advice in the briefs. The agents reported no interventions or unsupported requirements. Both buffer input in memory. Language choice was assigned, so the pilot does not measure spontaneous language selection.

The coordinator inspected imports, constants, control flow and I/O in all four files. A separate agent derived [byte vectors](vectors.json) from the initial contract without seeing the implementations. The coordinator added the new TEST-6 vector, reviewed the files, ran them from temporary directories on Linux x86_64 using Python 3.12.14 and Node.js 24.22.3 and compared exact stdout, stderr and process exit status. TEST-2 needs two invocations. Thus each build has one static and five behavioral checks, six registered invocations and five supplemental probes. No failed, blocked or unrun registered checks were observed in these four runs.

The builders and coordinator shared a provider, workspace and administration. Separate briefs did not provide enforced isolation. The reports use `associated`. The harness is for these reviewed sources only. It cannot safely execute arbitrary packages. It records no cost or speed comparison. Four other allowed configurations, other hosts, large inputs, browser behavior and macOS behavior are outside this pilot.

## What changed after the first run

The initial 0.1.0 exercise at revision `32753b1` used two fresh gpt-6.2-sol sessions, one per language. All four builds matched ten vectors each. Yet the registered output examples were already in descending count order. A program that sorted keys by frequency could pass them. The extra probes also exposed a way for an implementation to strip too many carriage returns without detection by the original examples.

We added TEST-6 in 0.1.1. Three single-CR keys must print **before** four occurrences of x. This distinguishes first occurrence from popularity and catches over-trimming. The table uses newly generated files and fresh observations against the updated package. The earlier sources and vectors remain in version history. [Vector derivation](vectors.md)

## Replay

Review the sources and harness first. From the repository root, with Python 3.12 and Node.js 24 on PATH, run the following. The replay checks four source digests and the fixture digest before use. A new replay has its own context and leaves the recorded reports untouched.

```sh
python3 experiments/line-tally/replay.py
```

Expect 44 comparisons and zero differences. TEST-1 still requires a person or reviewer to inspect the sources. For example, confirm the Python default imports only `sys`, reads binary stdin, uses `False` and `1`, and needs no external dependencies. Inspect the remaining sources with their own resolved values.

To check the binding and recompute a reported verdict without executing the product, install [the reader dependencies](../../tools/README.md) and run the following.

```sh
python3 tools/gsp.py report packages/line-tally \
  experiments/line-tally/reports/node-custom.json \
  --artifact experiments/line-tally/node/custom.cjs \
  --choices '{"fold_ascii":true,"minimum":2}' --require-pass
```

## Repeat outside this project

Give a new builder only [the package](../../packages/line-tally/gsp.yaml) and a written scope, budget and target runtime. Protect a separate copy of the input and checks. Have a reviewer outside the builder's control verify the exact output, record any additional contradictions, disclose interventions and report per-check observations including failures and omissions. Compare verdicts before sharing implementation details. See the [review guide](../../docs/review.md).
