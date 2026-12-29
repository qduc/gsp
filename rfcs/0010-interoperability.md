# 0010 · Agent interoperability

Draft 0.1 · Exchange profile

A handoff MUST identify the requested role, input snapshot, resolved choices, available tools, authorized scopes, output location and stopping limits. The receiver MUST report unsupported capabilities and unresolved permissions. A verifier also needs the exact artifact and original checks. A scope listed by the sender describes an intended handoff. The receiving host must recognize and enforce authorization for that receiver before the action. Private chain-of-thought and vendor-specific session state are unnecessary.

This handoff profile specifies semantics and leaves transport open. A builder handing a blocked check to a human verifier can use this **illustrative observation** inside a [0007 report](0007-provenance.md).

```json
{
  "id": "TEST-3",
  "result": "blocked",
  "observation": "No isolated macOS account available",
  "verifier": "local-builder",
  "relationship": "self"
}
```

## Interoperability exercise

1. Give two builders identical read-only copies of Window Taskbar, the same choices, budget and toolchain, and separate empty outputs.
2. Capture both reports, including refusals, missing checks, interventions and build duration. Keep observations tied to their own artifacts.
3. Have a third verifier run the original checks independently on each artifact. Compare verdicts by requirement ID, investigate disagreements and publish denominators alongside any success rate.
4. Repeat with the compact configuration in the package guide. An agent that silently substitutes defaults fails the configuration check even when the UI works.

Passing this exercise demonstrates agreement for the tested snapshots and environments only. The macOS exercise remains unrun. See the smaller [Line Tally pilot](../experiments/line-tally/README.md) for a same-model exercise with two runtimes.

Open question — Should the next revision standardize JSON reports first or a streaming protocol for negotiation?
