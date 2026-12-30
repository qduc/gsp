# Changes to GSP

## 0.1 · Candidate Public Working Draft 1 · Unreleased

Compared with the earlier local proposals at `523d948`, this candidate adds a [Core entry point](spec/0.1/README.md), role-specific claims and an optional [JSON report profile](rfcs/0007-provenance.md). The project has no earlier published edition or compatibility guarantee. The draft package discriminator remains `gsp/0.1`. Identify the exact revision during review.

### Migration from the local drafts

- Quote numeric-looking strings, versions, dates and reserved words. Use lowercase boolean literals and decimal integers within the specified range. Earlier readers could rely on a YAML library’s implicit conversions. Revalidate every choice, including defaults.
- Use UTF-8 without a leading BOM for structured records, avoid directives, keep file roles distinct and apply directory rules to unreferenced entries too. Supply a stable mount-free snapshot. Treat an unsupported version or a capacity limit separately from invalid syntax.
- Keep permissions outside automatic execution. Review undeclared needs as new requests. A handoff cannot transfer authority by assertion.
- Record material contradictions and gaps even when all registered checks pass. A missing check is unrun. Without a bound artifact, preserve preliminary evidence separately and mark procedures blocked or unrun.
- The optional report profile uses `gsp-report/0.1`, a complete configuration and content digests. The old handoff fragment was illustrative. A full report needs the bindings and observations in 0007. Do not transplant earlier results to a new snapshot.

### Optional agent tools

- Added [a project skill](docs/build.md) and [commands](tools/agents.md) to compile natural-language briefs, answer material questions, build packages, record observations, repair failures and revise prior runs. Local delivery archives omit the private run history.
- Added [visual exploration](rfcs/0012-mutual-understanding.md) for unclear requests. Authors can switch between sketches and ask to see another example without committing to a choice.
- The skill and agent exchange are experimental. They leave the 0.1 package format and conformance rules unchanged.

### Implementation evidence

- Added five [JSON Schemas](schemas/0.1/README.md), two [local readers](tools/README.md), a separate [Node probe](experiments/reader/README.md), and shared [reader, choice and verdict cases](conformance/README.md).
- Added [Line Tally](packages/line-tally/README.md) and [Reading List](packages/reading-list/README.md). Window Taskbar remains the original native example. The additional ordering check changed the Line Tally package version from 0.1.0 to 0.1.1.
- Prepared a charter, proposed decision process, rights review, threat model and public review exercises. No governance adoption, license approval, independent certification or public release is recorded here.
