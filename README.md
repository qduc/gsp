# Generative Software Package (GSP)

Give two coding agents the same package. They may choose different implementations. How can a third person tell whether both delivered the product?

A **GSP** is a directory that describes software through its observable behavior, the settings a consumer can choose, the permissions a build may need and the checks a verifier can perform. It travels without a registry, an original implementation or a particular AI service.

**0.1 · Candidate Public Working Draft 1** · [Read the specification](spec/0.1/README.md) · [Review the draft](docs/review.md) · [Review record](docs/review-record.md) · [Publication status](docs/release.md)

This is a proposal for an open standard. No standards body has endorsed it. [Licensing and implementation rights](LICENSING.md) await a decision by the rights holders. The project does not certify implementations.

## Build with your agent

> Use GSP and build me a stopwatch.

Open this checkout in a coding agent that supports project skills and try that sentence. The included GSP skill turns a brief into a validated package, builds the app and checks the result. It can repair a failed build or ask you to resolve a decision that changes the product. You get the files, launch instructions and a test report.

[Start with one sentence](docs/build.md) · [Replay this build](experiments/intent/README.md) · [Install the skill in another workspace](docs/build.md#one-time-setup) · [Use the command line](tools/agents.md)

This optional skill uses Python and the agent you're already talking to. The same package works with other builders. Review generated files before running them.

## See what changes between builds

[Line Tally](packages/line-tally/README.md) counts nonempty input lines. Feed it `B\na\nB\nb\na\nB\nc`. Its default build treats capitals separately. A second build folds ASCII capitals and drops keys seen only once. Both preserve first-seen order.

| Build | Output rows, written as count and key |
| --- | --- |
| Default | `3 B` · `2 a` · `1 b` · `1 c` |
| Custom | `4 b` · `2 a` |

Two builders produced four stand-alone files in Python and JavaScript. All four matched the expected bytes in a [local pilot](experiments/line-tally/README.md). A separate [reader experiment](experiments/reader/README.md) found two Unicode edge cases. In a [browser exercise](experiments/reading-list/README.md), seven checks passed and a human accessibility review remains blocked. These exercises were run within this project. Independent review is open work.

## Try it locally

Check the package structure with Ruby and Psych. This command reads local files as data and does not run the product.

```sh
ruby --disable-gems tools/check.rb packages/line-tally
```

Or [install the Python tools](tools/README.md#inspect-and-resolve-with-python) and inspect a custom configuration.

```sh
python3 tools/gsp.py inspect packages/line-tally --choices '{"fold_ascii":true,"minimum":2}'
```

For a build exercise, give a builder just the read-only package and an empty controlled output directory. Resolve choices before generation. Review permissions outside the package. Have another person exercise the original checks against the exact file produced. [Handoff and review guide](docs/review.md)

## Choose a starting point

| If you want to… | Start here |
| --- | --- |
| Build, test or revise an app | [Agent guide](docs/build.md) · [Command interface](tools/agents.md) |
| Write the smallest package | [Manifest](conformance/minimal/gsp.yaml) · [Requirement](conformance/minimal/requirements.yaml) · [Check](conformance/minimal/acceptance.yaml) |
| Describe a product with choices | [CLI](packages/line-tally/README.md) · [Browser](packages/reading-list/README.md) · [Native macOS](packages/window-taskbar/README.md) |
| Implement a reader | [Core](spec/0.1/README.md) · [Schemas](schemas/0.1/README.md) · [Conformance suite](conformance/README.md) |
| Evaluate a build | [Verdicts](rfcs/0004-verification.md) · [Report profile](rfcs/0007-provenance.md) · [Report tool](tools/README.md#evaluate-a-report) |
| Assess safety | [Authority rules](rfcs/0008-trust.md) · [Threat model](docs/threat-model.md) · [Security reporting](SECURITY.md) |
| Compare approaches | [Related work](docs/related-work.md) · [Change history](CHANGELOG.md) |
| Participate | [Charter](CHARTER.md) · [Governance](GOVERNANCE.md) · [Contributing](CONTRIBUTING.md) · [Conduct](CODE_OF_CONDUCT.md) |

## Draft map

The [edition index](spec/0.1/README.md) defines the normative scope. RFC numbers belong to this project.

| Status | Chapters |
| --- | --- |
| Core | [0000 Model](rfcs/0000-model.md) · [0001 Format](rfcs/0001-format.md) · [0002 Requirements](rfcs/0002-requirements.md) · [0003 Configuration](rfcs/0003-configuration.md) · [0004 Verification](rfcs/0004-verification.md) · [0008 Trust](rfcs/0008-trust.md) |
| Optional profiles | [0006 Lifecycle](rfcs/0006-lifecycle.md) · [0007 Reports](rfcs/0007-provenance.md) · [0010 Interoperability](rfcs/0010-interoperability.md) |
| Exploratory | [0005 Composition](rfcs/0005-composition.md) · [0009 Distribution](rfcs/0009-distribution.md) · [0011 Intent compiler](rfcs/0011-intent-compiler.md) and [its checklist](rfcs/0011-checklist.md) |

The project defines no mandatory cloud runtime, marketplace, archive format, agent protocol or natural-language compiler.
