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

Bind each run to the package ID and version, immutable package snapshot, full resolved choices, target, actual environment, builder, source snapshot or revision, exact artifact and a distinct run ID. Identify missing outputs explicitly on incomplete runs. Without an identified artifact, only blocked and unrun outcomes are permitted. Preserve preliminary build failures and source observations in the run limitations. A source file can itself be the artifact for an interpreted product. Use immutable references or content digests. Keep reports outside the input. [0007](0007-provenance.md) offers an optional exchange format.

For each recorded check give its ID, result, observation or reason, evidence location if available, and verifier identity and relationship to the builder. Reject unknown check IDs. Evidence includes the actual observation even if a file cannot be shared. A claimed result or verifier identity supplied by an untrusted source requires separate corroboration. Omit sensitive material from published evidence.

- **pass** requires observed satisfaction of all expected outcomes.
- **fail** requires an observed contradiction. A partial observation can expose a failure. A contradictory specification blocks the affected claim instead of counting as an artifact failure.
- **blocked** identifies a missing prerequisite, unresolved conflict or an incomplete attempt without decisive evidence.
- **unrun** means no attempt. Treat missing results as unrun. Reject duplicates in a single run.

A check gates all requirements it covers. A failure of a shared procedure need not mean each linked behavior was directly contradicted. Split procedures when outcomes need separate verdicts.

A verifier MUST record any known material contradiction, specification conflict or missing coverage outside the listed observations as a **finding** against each affected requirement. Record the requirement ID, result, observation, verifier, relationship and available evidence just as for a check. An observed contradiction of an unambiguous requirement yields fail. An unresolved conflict or known material evidence gap yields blocked. Findings can only lower a verdict. Never invent a passing check to fill a gap.

1. For each requirement combine linked check results and its findings in descending precedence **fail > blocked > unrun > pass**. For example, a passing unit check plus a blocked live check yields blocked.
2. Apply the same rule across MUST requirements for the required verdict. With no MUST requirements the verdict is unrated.
3. List SHOULD and MAY results separately. Explain observed SHOULD deviations. Mark blocked or missing evidence as such, without inferring a product deviation.

A pass covers only the recorded conditions. It is not proof of universal behavior. For example, an extra observation of a failure on relaunch defeats a requirement covering every launch, even if a listed first-launch check passed.

Only a pass on every MUST permits a required-conformance claim. Label it independent only when every supporting required check was independently observed outside the builder's control. Label package validation, builder self-checks and independent results separately. Retain failed attempts and report the latest run against its own artifact.

Open question — What evidence is safe to publish when screen captures may contain private data?
