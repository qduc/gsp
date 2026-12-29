# Technical review record

**29 December 2026 · Candidate Public Working Draft 1**. The project coordinator and fresh coding-agent sessions performed the following exercises in one shared environment. This is an internal review. No outside organization, legal reviewer or standards body is represented here.

## Observations

| Exercise | Environment and scope | Outcome |
| --- | --- | --- |
| [Reader cases](../conformance/reader.json) | Linux x86_64. Ruby 3.3.8 with Psych 5.1.2, Python 3.12.14 with PyYAML 6.0.3, Node.js 24.22.3 with yaml 2.9.1 | Each reader classified 87 of 87 as expected. There were 21 valid, 64 invalid and 2 unsupported cases. |
| [Local regression suites](../conformance/README.md#local-regression-tests) | Python with jsonschema 4.26.0 and Ruby with Psych | 23 Python test methods, covering the reader cases, 14 choice cases, 13 verdict cases and other regressions. Ruby passed 34 valid, 118 rejection and 7 CLI cases. Counts overlap across suites. |
| [JSON Schemas](../schemas/0.1/README.md) | Draft 2020-12 with Python jsonschema and a separate strict compilation with Ajv 8.21.0 | All five compiled. Ajv agreed on 15 decoded example documents, six reports and 18 negative derivatives. This exercise did not check YAML syntax. |
| [CLI pilot](../experiments/line-tally/README.md) | Two builders, two settings per builder | Four static reviews and 44 byte comparisons matched. No independent product claim. |
| [Browser exercise](../experiments/reading-list/README.md) | One default build, Chromium 156.0.8078.79 and Playwright 1.62.0 | Seven checks passed. The eighth requires human review. Overall verdict blocked. |
| [Native example](../packages/window-taskbar/README.md) | Structural inspection and configuration resolution only | Live macOS checks and the [native cross-builder exercise](../rfcs/0010-interoperability.md#interoperability-exercise) remain unrun. |

## Changes prompted by review

| Question or counterexample | Decision for this candidate | Where to test it |
| --- | --- | --- |
| Can a future version excuse a malformed scalar or duplicate sequence entry? | Check the common syntax before dispatching version-specific fields. Compare maps independently of key order and distinguish boolean values from integers. | Reader cases ending in `before-version-dispatch` |
| Can an embedded U+FEFF be ordinary text? | Yes. Reject a leading BOM in a structured file. Preserve an embedded character. Classify impossible Unicode escapes as invalid. | [Reader probe](../experiments/reader/README.md) |
| What if every listed example has counts in descending order? | An incorrect sorter can pass. Add a registered boundary case and generate new builds for package 0.1.1. | [Line Tally TEST-6](../packages/line-tally/acceptance.yaml) |
| Can a known wrong result outside the checks disappear from a pass? | Require a negative finding. Distinguish an observed contradiction from a gap. Preserve the result of each original check. | [Verdict vectors](../conformance/verdict.json) |
| Can a missing build or an unverified report establish a product claim? | Require an artifact for pass or fail and explicit limitations for missing output. Report arithmetic is conditional on the supplied observations. | [Incomplete run](../conformance/blocked.json) and [report tests](../tools/test.py) |
| Does a handoff grant a permission? | The receiving host must authorize and enforce effects. Undeclared needs require separate review. | [Trust boundary review](threat-model.md) |
| Can separate reviewers identify the same draft? | Preserve the Git revision in the source archive and reading copy. Keep a manifest of archived file hashes. | [Archive procedure](release.md#build-a-review-archive) |

## What external reviewers should challenge

1. Are the parser restrictions sufficiently portable across YAML 1.2 implementations, especially scalar formats and edge cases outside these examples?
2. Can two unaffiliated verifiers identify a material coverage gap consistently and explain any difference in their verdicts?
3. Are identity, scope and evidence references sufficient for a verifier operating outside the builder's organization?
4. Can a consumer implement host authorization and private evidence retention on the target system without exposing unrelated resources?

Use the [review form](review.md#report-a-decision) and record disagreements before comparing with the project readers. A project-run exercise cannot satisfy the independent-review condition for advancement.
