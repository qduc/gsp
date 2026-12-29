# 0010 · Agent interoperability

Draft 0.1 · Exchange profile

A handoff MUST identify the requested role, input snapshot, resolved choices, available tools, authorized scopes, output location and stopping limits. The receiver MUST report unsupported capabilities and unresolved permissions. A verifier also needs the exact artifact and original checks. Private chain-of-thought and vendor-specific session state are unnecessary.

Use the following **illustrative fragment** for a builder handing a blocked check to a human verifier. The complete report also needs the bindings in [0007](0007-provenance.md). This draft specifies semantics only.

```json
{
  "check": "TEST-3",
  "result": "blocked",
  "reason": "No isolated macOS account available",
  "verifier": "local-builder",
  "relationship": "self"
}
```

## Interoperability exercise

1. Give two builders identical read-only copies of Window Taskbar, the same choices, budget and toolchain, and separate empty outputs.
2. Capture both reports, including refusals, missing checks, interventions and build duration. Keep observations tied to their own artifacts.
3. Have a third verifier run the original checks independently on each artifact. Compare verdicts by requirement ID, investigate disagreements and publish denominators alongside any success rate.
4. Repeat with the compact configuration in the package guide. An agent that silently substitutes defaults fails the configuration check even when the UI works.

Passing this exercise demonstrates agreement for the tested snapshots and environments only. No cross-agent experiment has been run for this draft.

Open question — Should the next revision standardize JSON reports first or a streaming protocol for negotiation?
