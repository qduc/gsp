# Generative Software Package (GSP)

Give two coding agents the same package. They may choose different implementations. Can an independent person tell whether both delivered the product?

GSP makes that question testable. A package describes observable behavior, the choices a user can make, the authority a build needs and the evidence a verifier should collect. A package can travel as a directory without a registry, marketplace or particular AI service.

**Draft 0.1** · Local design proposals, open to revision. These are project RFCs. No external standards body has endorsed them.

## Try it on a real app

1. Inspect [Window Taskbar](packages/window-taskbar/README.md) and its [manifest](packages/window-taskbar/gsp.yaml). It targets Swift 6 on Apple Silicon.
2. Run `ruby --disable-gems tools/check.rb packages/window-taskbar` with Ruby 2.6+ and Psych. This checks the example's structure and references without executing its instructions.
3. Give a coding agent just that directory as read-only input and an empty output workspace. Ask it to implement the package, record its configuration and report evidence for each check. Keep the original app out of context.
4. Have another person or runner exercise the [acceptance checks](packages/window-taskbar/acceptance.yaml) against that exact build. Compare the observed outcomes and any missing evidence.

No generated build has been certified. The checker is a development aid for trusted local fixtures. Run `ruby --disable-gems tools/test.rb` for mutation tests.

## Drafts

| RFC | Question |
| --- | --- |
| [0000 · Model](rfcs/0000-model.md) | What travels between creator, builder and verifier? |
| [0001 · Format](rfcs/0001-format.md) | How do I read a package without executing it? |
| [0002 · Requirements](rfcs/0002-requirements.md) | What must the product do? |
| [0003 · Configuration](rfcs/0003-configuration.md) | Which choices belong to the customer? |
| [0004 · Verification](rfcs/0004-verification.md) | Which claims does the evidence support? |
| [0005 · Composition](rfcs/0005-composition.md) | How could packages fit together? |
| [0006 · Lifecycle](rfcs/0006-lifecycle.md) | When does the builder stop or retry? |
| [0007 · Provenance](rfcs/0007-provenance.md) | How can we reproduce and upgrade a build? |
| [0008 · Trust](rfcs/0008-trust.md) | Who authorizes an action? |
| [0009 · Distribution](rfcs/0009-distribution.md) | How could a registry deliver a package? |
| [0010 · Interoperability](rfcs/0010-interoperability.md) | What can different agents exchange? |
| [0011 · Intent compiler](rfcs/0011-intent-compiler.md) | How does a conversation become a reviewable GSP package? [Finalization checklist](rfcs/0011-checklist.md) |

Read 0000–0004 and 0008 first. Composition and registry drafts explore future extensions. There is no archive format, hosted registry or agent runtime in this repo.

## Changing the draft

Propose one observable change, show a package or counterexample, describe the effect on existing readers, and add a fixture when a tool can detect the difference. Keep unproven design choices visible as open questions.
