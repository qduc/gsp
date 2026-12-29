# Review GSP 0.1

The useful unit of feedback is a decision that two reasonable implementers could make differently. Start with one exercise. Record the exact checkout revision, tools and platform, observed behavior, expected behavior and the reason for the difference. Redact private material before sharing.

## Read the format independently

1. Implement a reader from the [Core](../spec/0.1/README.md) without consulting either project reader. Log every point where you had to choose an interpretation.
2. Run [the shared vectors](../conformance/README.md). Keep the first result, including skipped and unsupported cases. Then compare with the project readers. Report the denominator and each disagreement.
3. Change a typed default, try a repeated ID and try a new permission name. A wrong-type default or repeated identity is invalid. A new request can be valid data but cannot authorize action.
4. Review the host controls independently of parsing. Record the staged snapshot procedure, available limits and a case the tool cannot safely inspect.

## Build without the original app

Use [Line Tally](../packages/line-tally/README.md) for the shortest run. Give the builder just that directory, a writable output location, a specific configuration, available tools, authorized scopes and stopping limits. Keep the original read-only. A reviewer outside the builder's control keeps the original checks and evidence.

Use this sample brief with host settings appropriate to your environment.

> Inspect the package as data. Return the package identity, the full resolved map and any unsupported needs before writing output. Build the described software in the designated directory within the authorized scopes. Keep the input unchanged. Give the exact launch instructions and identify the output. Report any missing prerequisites, interventions and checks you performed. Do not install, publish, upload, change grants or assume a requested permission has been granted.

Repeat with another builder and an identical snapshot. Then repeat with the documented custom configuration. Assign comparable budgets and record exceptions. Have a separate verifier check each exact artifact before considering the builder's self-report. Test a case absent from the acceptance file. Do not average failures away or merge evidence from different builds. Compare with the [pilot](../experiments/line-tally/README.md) after collecting the blind results.

## Verify the claim

- Check source and artifact bindings and compare the intended choices. Record which parts were outside your control or could not be checked.
- Preserve every original ID, including blocked and unrun checks. Try a missing observation, a material contradiction outside the suite, and an artifact mismatch. Use the [verdict cases](../conformance/verdict.json).
- Look for a procedure that permits an incorrect product or requires an undeclared feature. Document the shortest counterexample. A new check may be enough. A change to product behavior needs a fresh requirement ID.
- Review [authority and privacy](threat-model.md). Identify who can alter tests, reports and artifacts. State whether the evidence is public, withheld or unavailable.

## Report a decision

Copy this form into a local review record or use the [contribution process](../CONTRIBUTING.md) when participation opens. For security-sensitive findings use [private reporting](../SECURITY.md).

```text
Revision and chapter
Role and implementation version
Environment, limits and relationship to the builder
Package snapshot, configuration and artifact if relevant
Minimal input and steps
Expected result and basis in the text
Actual result and evidence
Cases attempted / available, failed, blocked, unrun, unsupported
Interventions, evidence withheld and limitations
Proposed wording or fixture and compatibility impact
```

For this draft, feedback on YAML resolution, requirement identity across upgrades, evidence gaps and the distinction between permission requests and grants is especially useful. Register disagreements and their resolution under [governance](../GOVERNANCE.md).
