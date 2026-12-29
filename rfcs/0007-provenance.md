# 0007 · Provenance and upgrades

Draft 0.1 · Report profile

A report MUST bind observations to package id and version, an immutable input snapshot identifier, resolved parameters, target and actual environment, builder identity, source revision or snapshot, artifact identifier and run identifier. Use content digests or immutable storage references. A branch name or marketing version alone is insufficient. Record unavailable artifacts as absent on incomplete runs. Store reports outside the input.

Record toolchain and agent versions when available. Separate local paths, model transcripts, user data and secrets from exportable evidence. The consumer controls retention. Label missing evidence. Never invent an identifier.

## Upgrade experiment

Keep a baseline of the generated source alongside the original contract. Compare the old and new requirements by stable ID, then compare user edits against the baseline. Reapply compatible edits in a staging area. Ask about conflicting intent before replacement. Require fresh authorization for expanded permissions and preserve a rollback copy.

Suppose a consumer changed the maximum rows to one and a new package defaults to three. Carry forward the explicit choice if still valid. If one is no longer allowed, flag the parameter and leave the running installation untouched. Verify the staged artifact before offering replacement.

Open question — How should a package distinguish user edits from changes made by another builder when no baseline remains?
