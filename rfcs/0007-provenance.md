# 0007 · Provenance and report exchange

Draft 0.1 · Optional Report profile · `gsp-report/0.1`

[Core verification](0004-verification.md) specifies the observations and decisions. This profile specifies how to exchange **one run** as data. A report producer emits the record below. A report consumer checks it against the intended inputs and recomputes the verdict. When citing a draft report as evidence, accompany it with the exact specification revision outside the record. The profile neither authenticates a producer nor establishes that an observation is true.

## Snapshot identity

Use SHA-256 over bytes. Write a digest as `sha256:` and exactly 64 lowercase hexadecimal digits. For a single artifact file, digest the exact file bytes. Record relevant launch metadata such as executable permissions and interpreter flags in the environment, or freeze it in a distribution. For a package directory use the following stream.

1. Start with the seven ASCII bytes `gsp/0.1` followed by one LF.
2. Sort **all regular files**, including unreferenced files, by ascending unsigned ASCII bytes of the entire relative path using slash separators. A proper prefix sorts first.
3. For each file append its path bytes, one zero byte, the file size in bytes in unsigned ASCII decimal without leading zeros (zero is `0`), LF and exactly the raw file bytes. There is no trailing delimiter.
4. Digest the complete stream. Directory entries, permissions, timestamps, the root name and empty directories are excluded. Preserve line endings and byte order marks inside files. An invalid package cannot be rescued by a matching digest.

For example, the LF checkout of [the minimal directory](../conformance/minimal/gsp.yaml) in this edition has snapshot `sha256:29b1e9403b904648ac31cfceaa8aa4fe8fb65601d0a8cefa06a362d360f8b43e`. The first file header after the prefix is `acceptance.yaml`, NUL, its decimal size and LF. The snapshot binds inputs, including advice and examples. It grants no permission to follow them.

## JSON record

Use a single [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259) JSON object encoded as UTF-8 without BOM. Reject duplicate member names at all depths, unpaired surrogates, U+0000, blank strings under [0001](0001-format.md), unknown fields, fractional or exponential number syntax, and integers outside the Core range. All listed fields are required unless marked optional. Compare by Core type and value. Apply documented input limits to reports too.

| Member | Meaning |
| --- | --- |
| `spec` | Exact string `gsp-report/0.1`. After JSON syntax and value restrictions, report an unknown nonblank string version as unsupported before checking the remaining fields. |
| `package` | Object with `id` and `version` from the manifest and `snapshot` as above. |
| `configuration` | Complete resolved map, even if empty. No default filling on receipt. |
| `target` | Exact manifest target or the empty object when omitted. |
| `environment` | String identifying the actual environment, including relevant platform and toolchain versions. |
| `builder` | String identifying the responsible builder, with agent or tool version when available. |
| `source` | Immutable source snapshot or revision reference as a string. For a single-file interpreted product it may equal the artifact digest. Use JSON null when unavailable and explain in `limitations`. |
| `artifact` | Digest of a single file or a frozen distribution file for a multi-file artifact. For a distribution, verify a clean extraction from that file and record the extraction environment. Use JSON null when absent and explain in `limitations`. |
| `run` | Globally unique string for the run, for example a fresh UUID or a unique reference in the producer’s namespace. A changed artifact or retry requires a fresh run. |
| `checks` | Array, possibly empty, of observations below. |
| `findings` | Optional array of additional negative observations under 0004. Each uses the observation fields below with a **requirement** ID and result `fail` or `blocked`. Multiple distinct findings may concern one requirement. |
| `limitations` | Optional string documenting missing inputs, constraints, withheld evidence or relevant limitations. Required when source or artifact is absent. |

An observation is a closed object with the following string fields.

| Member | Meaning |
| --- | --- |
| `id` | Original check ID for `checks`, original requirement ID for `findings`. At most one observation per check per run. |
| `result` | One of `pass`, `fail`, `blocked`, `unrun` under 0004. Without an artifact only `blocked` and `unrun` are allowed. |
| `observation` | What was actually seen, or the specific reason for missing evidence. |
| `verifier` | Actor responsible for this observation or status. |
| `relationship` | `self` for the builder, `independent` only under 0004, `associated` for a separate observer under shared control, or `unknown` where control is unclear. |
| `evidence` | Optional reference to supporting evidence. Treat it as opaque text. Do not open, fetch or execute it during validation. |

## Consumer procedure

1. Check syntax, versions, shapes and typed values. Reject a package ID, version, snapshot or target mismatch, an incomplete or invalid configuration, an unknown or repeated check ID, an unknown finding requirement or an identical repeated finding. If the consumer supplied an intended configuration, require an exact match against its **resolved** value.
2. Compare any supplied artifact against the digest. A mismatch or an unexpected artifact for an absent binding invalidates that pairing. Identify unverified bindings explicitly. A report can be evaluated without the bytes but cannot establish that a file in hand is the reported artifact until matched.
3. Derive missing checks as unrun. Recompute every verdict under 0004, identify any SHOULD deviations and report MAY results. Do not accept a producer-supplied aggregate in place of this procedure. Treat a declaration of independence as unverified until corroborated. Do not merge observations across runs. Label the computed verdict as conditional on the reported assertions. An evidence-backed claim requires corroboration of relevant bindings, observations and any claimed independence outside the untrusted record.
4. Preserve failed attempts under the consumer's retention policy. Keep secrets, local paths and private data out of shared records. State any evidence withheld. A new run never silently overwrites an old one.

See [an example of a blocked run](../conformance/blocked.json) and [the schema](../schemas/0.1/report.schema.json). These are informative.

## Upgrade experiment (informative)

Keep a baseline of the generated source alongside the original contract. Compare old and new requirements by stable ID, then compare user edits against the baseline. Reapply compatible edits in a staging area. Ask about conflicting intent before replacement. Require fresh authorization for expanded permissions and preserve a rollback copy.

Suppose a consumer changed maximum rows to one and a new package defaults to three. Carry forward the explicit choice if still valid. If one is no longer allowed, flag the parameter and leave the running installation untouched. Verify the staged artifact before offering replacement.

Open question — How should a package distinguish user edits from changes made by another builder when no baseline remains?
