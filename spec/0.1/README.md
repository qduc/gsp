# Generative Software Package 0.1

**Candidate Public Working Draft 1** · Package identifier `gsp/0.1` · English

A GSP is a directory that describes the observable behavior of a software product, the choices a consumer can make, the authority its construction and use may need, and how to check a build. Two implementations may share no code and still meet the same contract. A package can also be read and verified by people without a model or online service.

This is a project draft for implementation and comment. It may change before adoption. Cite the **repository revision** with a draft claim. A moving branch or the package identifier alone cannot identify this edition. No external standards body has endorsed it.

## Reading this edition

This page and the following six chapters **at the same revision** form the normative Core. The RFC filenames are local project identifiers. Examples, rationale, checklists, open questions and material explicitly marked informative do not add obligations. The terms MUST, MUST NOT, SHOULD, SHOULD NOT and MAY have the meanings in [BCP 14](https://www.rfc-editor.org/info/bcp14) ([RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174)) only in capitals. Imperative instructions and field definitions in normative procedures are required unless qualified. A product requirement's priority applies to the product, separately from obligations on a tool.

| Chapter | Implement when you need to |
| --- | --- |
| [0000 · Model](../../rfcs/0000-model.md) | Identify actors and the unit being compared |
| [0001 · Directory and manifest](../../rfcs/0001-format.md) | Inventory files, decode YAML and locate records |
| [0002 · Requirements](../../rfcs/0002-requirements.md) | Describe obligations and maintain stable identities |
| [0003 · Configuration](../../rfcs/0003-configuration.md) | Validate choices and resolve consumer inputs |
| [0004 · Verification](../../rfcs/0004-verification.md) | Collect observations and compute verdicts |
| [0008 · Trust](../../rfcs/0008-trust.md) | Separate requested actions from authorized actions |

Use the text for conformance decisions. [Schemas](../../schemas/0.1/README.md), tools, [fixtures](../../conformance/README.md) and product guides are informative aids. Report any disagreement with the text. Where normative rules conflict, identify the clauses and block the affected claim pending resolution.

## Claims

Identify the role, edition, supported profiles, implementation version, limits, scope and evidence. An actor serving several roles satisfies the obligations of each claimed role. Claiming a role requires support for all applicable Core rules within stated resource limits, including the trust rules. Document any departure from a SHOULD and its consequences.

| Role or subject | Minimum scope of a claim |
| --- | --- |
| Structurally valid package | A fixed directory passes the reader rules. This says nothing about feasibility, rights, safety, coverage quality or a delivered product. |
| Creator | Supplies a structurally valid package, maintains requirement identities across revisions and checks the meaning of statements, choices and procedures for consistency. |
| Reader | Inventories a snapshot, parses every referenced record, checks types, identities, references and coverage, and distinguishes invalid, unsupported and unreadable input. Does not execute package content. |
| Resolver | Takes validated definitions and user selections, rejects invalid choices and produces the complete typed map. |
| Builder | Uses a validated read-only snapshot and resolved choices, reports limitations, respects external authority and identifies output separately from input. An unsuccessful build can still follow this process. |
| Verifier | Protects the original checks, records observations with their bindings, applies the verdict algorithm and discloses its relationship to the builder. |
| Product | A claim of required conformance names the package snapshot, full configuration, target, environment, exact artifact and verification run. It requires a **pass** under 0004. Scope it to the tested conditions and disclose all known gaps. |

A runner is any actor that performs effects. Every runner follows 0008. A consumer selects settings and may authorize actions within its authority. These functions need no separate software. A publisher MUST distinguish a structural result, a self-check and an independently verified product. A passing test suite alone establishes none of the untested obligations.

## Reader outcomes

A reader MUST report one of the following outcomes or equivalent distinguishable states. A tool may stop at the first decisive problem. Report the file or stage and reason where available. Never proceed to building from an outcome other than valid.

- **Valid** means the complete structure passed for the stated snapshot.
- **Invalid** means a known format rule was violated, including an unknown field in a supported record.
- **Unsupported** includes an unrecognized specification version or a documented resource or platform limitation. Do not guess another version. Use the shared directory and record syntax of 0001 to decode the complete manifest before inspecting its discriminator. Invalid syntax, a non-map manifest, or a missing, non-string or blank `spec` is invalid. An unknown nonblank string is unsupported before any version-specific field, reference or coverage checks. For example, an extra string field with an unknown version is unsupported, but a forbidden null scalar fails decoding first.
- **Unreadable** includes an I/O error or inability to obtain a stable snapshot. Retry from a safe snapshot.

Unknown target values, capabilities or permission names by themselves do not make a package structurally invalid. A builder reports unsupported needs before attempting affected work. An unresolved product ambiguity blocks the relevant verification claim, even if a reader accepts the package.

## Optional profiles

Claim each separately. A profile cannot relax Core rules. Core packages need no profile declarations or additional fields.

- [0006 · Build lifecycle](../../rfcs/0006-lifecycle.md) defines stopping, retries and delivery.
- [0007 · Report exchange](../../rfcs/0007-provenance.md) defines a JSON encoding, snapshot digest and artifact bindings. Core verification requires the information in 0004 and permits other encodings.
- [0010 · Agent exchange](../../rfcs/0010-interoperability.md) describes the information needed for a handoff.

[Composition](../../rfcs/0005-composition.md), [registry distribution](../../rfcs/0009-distribution.md), [intent compilation](../../rfcs/0011-intent-compiler.md) and [mutual understanding](../../rfcs/0012-mutual-understanding.md) remain exploratory. There is no standard archive, network protocol, generation algorithm, registry, permission vocabulary or certification program in this edition.

## Compatibility

The `spec` value selects a format. The package's own `version` identifies a creator revision and carries no automatic compatibility guarantee. An extension that adds a field to a closed record needs a format understood by both parties. Do not drop unfamiliar fields and claim compatibility. Preserve a published snapshot and record corrections separately under the [change process](../../GOVERNANCE.md#specification-changes-and-errata).

## Try a handoff (informative)

Open the [minimal package](../../conformance/minimal/gsp.yaml), then compare [Line Tally](../../packages/line-tally/README.md) with its [verification exercise](../../experiments/line-tally/README.md). See the [implementation guide](../../tools/README.md) for a reader, resolver and report evaluator.
