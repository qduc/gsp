# GSP governance

This founder-led process is proposed for the Public Working Draft. The repository history is the record of technical proposals and decisions.

## Roles and decisions

The founder, as the repository owner, acts as the initial maintainer and makes project decisions. Maintainers triage proposals, invite review, record decisions and publish releases. Reviewers assess whether a change is clear, implementable, safe and supported by evidence. Anyone can review. Independent review comes from a reviewer who took no part in authoring the change and has no material conflict of interest.

For changes to conformance, authority or interchange, the responsible maintainer opens a public proposal, seeks independent review and leaves it open for at least 14 calendar days once the proposed text and evidence are available. Give substantive revisions enough time for renewed review. Editorial fixes can use a regular pull request. A maintainer can act earlier to protect users or handle sensitive disclosures and should record the reason and invite review when it is safe to do so.

Seek agreement by addressing substantive objections in the proposal. The maintainer records acceptance, revision needed, deferral or rejection, with the rationale, the disposition of remaining objections and links to review and evidence. Record any missing independent review. Decisions that advance a text beyond Public Working Draft require independent review and evidence from at least two independently developed implementations of the affected behavior.

Anyone may ask for reconsideration in the original issue or pull request with missed evidence, implementation experience or a process concern. A maintainer records the disposition. An uninvolved maintainer handles reconsideration when available. With one maintainer, request an independent review and disclose who ultimately decided. Handle sensitive concerns through the [conduct](CODE_OF_CONDUCT.md) or [security](SECURITY.md) routes.

## Conflicts and succession

Participants disclose material financial, employment or personal interests relevant to a decision. Keep private details private and record how a disclosed conflict was handled. A conflicted maintainer steps aside for an unconflicted maintainer. A sole conflicted maintainer defers the decision until an unconflicted maintainer can take it. Necessary protective actions can proceed with the rationale recorded when safe.

The founder may add maintainers based on sustained contributions and sound judgment. Record appointments and transfers of stewardship in the repository, with named responsibilities and the successor’s acceptance. Transfer the access needed for those responsibilities before the handover completes. If the sole maintainer becomes unavailable, technical decisions wait until an authorized successor has accepted stewardship and obtained repository access.

## Specification changes and errata

Use an RFC when a proposal changes what packages or actors must do, what readers accept, what actors can exchange, or what evidence supports a claim. Include proposed text, an example or counterexample, compatibility impact, any migration and how an independent implementer can check the change. Update the [specification](spec/0.1/README.md) and affected fixtures for an accepted change. Record the RFC decision and the specification version or revision that incorporates it.

Preserve each published snapshot at a permanent reference. Link editorial errata to the published snapshot and record the correction date and affected passage. A correction that changes a validity or conformance judgment follows the RFC process. A change incompatible with a published package format or its interpretation needs a new `spec` identifier and migration notes. For example, adding a field can make new packages unreadable to an older reader that rejects unknown fields.
