# RFC 0011 finalization checklist

[Compiling natural language into GSP](0011-intent-compiler.md) · Exploratory draft 0.1

**Ready for Final** means an independent implementer can decide when to ask, block or emit, and a reviewer can tell whether the resulting package preserves the author's intent. This is a proposed work plan for RFC 0011. It does not change the obligations of GSP 0.1 readers.

**Start here** — Resolve the distinction between `blocked` and `invalid`. An uncovered requirement currently triggers E003 and also fails structural validation. Two compilers could return different results for the same input.

Check each item when its evidence is available. Link the decision, fixture, test result or review beside it. For a deferred item, record why it can wait and where it will be tracked. Reopen affected items whenever the contract changes.

## 1. Settle the compiler contract

- [ ] Define the minimum inputs for a new package and an edit. Specify who supplies the package ID, name, version, target and baseline, and what happens when metadata is missing.
- [ ] Define what counts as a material claim. Show how to preserve conditions, exceptions, negation, quantities and units, and how to distinguish examples, preferences and obligations.
- [ ] Specify whose decisions count when sources disagree. Cover corrections, revoked delegation, conflicting authors, unanswered questions and deliberate implementation freedom.
- [ ] Map accepted claims to MUST, SHOULD, MAY, configuration, advice or explicit exclusion. Show how to trace derived test expectations, defaults and permissions back to a decision.
- [ ] Resolve the portable record question. Choose a shared encoding or specify the minimum information independent tools must preserve. Define stable claim IDs, source revisions, decision history and package snapshot identity.
- [ ] Resolve the semantic equivalence question. Give reviewers a comparison procedure and examples of harmless paraphrasing, weakened requirements and newly invented constraints. Define how to report uncertain judgments.

## 2. Specify failure, recovery and edits

- [ ] Give each diagnostic a stable meaning, required fields, severity and resolution. Decide when questions block unattended runs and when a warning must become a question.
- [ ] Publish a decision table for `blocked`, `invalid` and `emitted`, including simultaneous errors, failed validation and partial writes. State what survives each outcome.
- [ ] Show one complete sequence from ambiguous brief through clarification to emission. Include the initial record, answer, updated record and resulting package.
- [ ] Work through “Never minimize on click again” against the emitted example. Show retired IDs, retained IDs, replacement checks, invalidated evidence and the proposed semantic diff.
- [ ] Define behavior for stale baselines, concurrent edits, cancellation and rejected changes. Verify failure leaves the last accepted package intact and preserves unrelated files.
- [ ] Define how private source references, redaction, retention and remote model access work. Test that quoted instructions cannot authorize side effects, leak secrets or expand permissions. Review against [RFC 0008](0008-trust.md).

## 3. Make the draft testable

- [x] Validate the four files embedded in section 4 with [the package checker](../tools/check.rb). The example has two requirements and three checks. This establishes structural validity only.
- [x] Turn that extraction into a [repeatable regression test](../tools/test.py). Check the JSON record, claim destinations, source references, diagnostic fields and absence of private records from the emitted directory.
- [ ] Convert all seven section 6 exercises into versioned fixtures. For each, specify inputs, decisions, expected status, required diagnostics, allowed variations and forbidden outcomes.
- [ ] Add negative fixtures for every diagnostic, including E002 overconstraint and E003 missing coverage. Include a case where a valid package changes the author's meaning.
- [ ] Add edit fixtures for unchanged input, paraphrases, changed numbers or negation, rejected defaults, stale baselines and rollback. Compare behavior and IDs rather than exact wording.
- [ ] Add a second domain outside desktop utilities to expose assumptions specific to Window Taskbar. Include a choice that the author intentionally leaves to the builder.
- [ ] Separate mechanically checked assertions from human judgments. Publish a scoring guide with examples and a way to record disagreements and revise ambiguous fixtures.

## 4. Test independent interpretations

- [ ] Run a minimal compiler prototype or documented agent workflow against the fixtures. Record input revisions, model or tool versions, answers, manual interventions and per-case results.
- [ ] Give another implementer the RFC and the same inputs without the first implementation's outputs. Compare decisions, diagnostic consequences, preserved intent, permissions and checks using the scoring guide.
- [ ] Repeat unchanged inputs and apply a feedback edit. Investigate differences in IDs or obligations. Turn every confirmed specification ambiguity into a regression case.
- [ ] Give a fresh builder only the emitted Window Taskbar example. Independently test sibling focus, a focused text field and unavailable focus. Confirm the checks catch both “never minimize” and “minimize any sibling.” Classify failures by translation, implementation or verification.
- [ ] Publish a redacted results summary including blocked and disputed cases. Re-run affected cases after revisions. Record any remaining limits on interoperability claims.

## 5. Review and mark Final

- [ ] Cross-check terminology and obligations against [the model](0000-model.md), [format](0001-format.md), [requirements](0002-requirements.md), [configuration](0003-configuration.md), [verification](0004-verification.md), [provenance](0007-provenance.md) and [interoperability](0010-interoperability.md). Document any required version change.
- [ ] Label normative rules and illustrative examples consistently. Give every MUST a test or review procedure and every SHOULD an example of an acceptable exception.
- [ ] Request independent author, implementer, verifier and privacy reviews. Record findings, resolutions and any remaining objections in the repository.
- [ ] Close both RFC open questions with decisions or explicit scope exclusions. Resolve all outstanding issues that could change conformance. Identify who accepts the final revision.
- [ ] Re-run the fixture suite, package checker, existing checker tests and link checks on the candidate revision. Link the results and confirm all earlier evidence still applies.
- [ ] Record acceptance, date, version and compatibility notes. Update the RFC status and [draft index](../README.md) together, and preserve an immutable reference to the accepted text.

## Separate follow-up work

A production CLI, marketplace integration, graphical editor, formal English grammar and support for every model can evolve independently. If the decision record gets its own RFC, specify the minimum handoff required by 0011 before deferring the encoding.
