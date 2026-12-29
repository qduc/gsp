# 0000 · A contract for generated software

Draft 0.1 · Core

A *creator* describes a product. A *consumer* chooses settings and permissions. A *builder* produces an artifact. A *verifier* observes that artifact. One actor can perform several roles, but a builder checking its own work cannot claim independent verification.

The unit of comparison is a package snapshot, resolved configuration, target environment and artifact. For example, two taskbars can use entirely different internal window IDs. If either minimizes the wrong window, it fails the same behavioral check. Byte identity is outside this contract.

## Reading the drafts

MUST and MUST NOT are conditions of the stated role's conformance. SHOULD calls for a recorded reason when skipped. MAY permits a choice. Examples and open questions are informative. Exploratory RFCs impose no obligations on 0.1 readers.

Readers validate structure before handing content to a builder. Builders preserve the requirement contract and report unsupported capabilities. Verifiers evaluate observations independently of package validity. A registry may distribute bytes without ever building them. None of these roles implies another.

The smallest useful package contains a manifest, a requirements document and acceptance checks. Prose can guide implementation. A source tree, subscription, proprietary model, agent prompt syntax and public listing are all optional.

## Design test

Can a second builder implement a package with no access to the first build, then exchange reports without guessing what was tested? If the answer depends on private instructions, move the missing knowledge into the package.

Open question — Which kinds of products need a more precise environment description before comparisons are useful?
