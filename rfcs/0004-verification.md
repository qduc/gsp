# 0004 · Verification and evidence

Draft 0.1 · Core

The verification file contains exactly one key, `checks`, with a nonempty sequence of records. All fields below are required. The id follows 0002. The covers list contains one or more existing requirement IDs. Method is one of static, unit, integration, behavioral, visual, performance or human. Remaining fields are strings.

```yaml
checks:
  - id: TEST-1
    covers: [UI-1]
    method: behavioral
    given: A fresh installation with no existing preferences.
    when: Launch the app.
    then: The main window visibly displays Hello.
```

Each check is a procedure. Its method describes the observation, independent of automation. A successful compile cannot establish visible behavior. Automated tests MAY provide evidence when they exercise the stated boundary. Keep original checks read-only and separate from generated tests.

## Report algorithm

For each check record its id, result, observation or reason, evidence location if available, and verifier identity and relationship to the builder. Bind the report to the inputs and artifact in [0007](0007-provenance.md).

- **pass** requires observed satisfaction of all expected outcomes.
- **fail** requires an observed contradiction. A partial observation can expose a failure.
- **blocked** identifies a missing prerequisite or unresolved conflict.
- **unrun** means no attempt. Treat missing results as unrun. Reject duplicates in a single run.

For each requirement aggregate linked results in descending precedence **fail > blocked > unrun > pass**. Apply the same rule across MUST requirements for the required verdict. With no MUST requirements the verdict is unrated. List SHOULD deviations with reasons and MAY results separately. For example, a passing unit check plus a blocked live check on the same requirement yields blocked. Never average away a failure.

Only a pass on every MUST permits a required-conformance claim. Label it independent only when every supporting required check was independently observed outside the builder's control. Label package validation, builder self-checks and independent results separately. Retain failed attempts and report the latest run against its own artifact.

Open question — What evidence is safe to publish when screen captures may contain private data?
