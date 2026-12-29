# GSP project charter

Generative Software Package (GSP) is a project to make software described for generation portable and testable. A creator should be able to hand the same package to different builders, and an independent verifier should be able to evaluate what either one delivered from observable evidence.

## Scope

- Define how a directory describes product requirements, consumer choices, requested permissions and acceptance checks.
- Define what readers, builders and verifiers can claim about a particular package, configuration, environment and build.
- Maintain examples and checks that expose ambiguities and help independent implementations compare results.
- Investigate extensions such as composition, distribution and intent compilation through RFCs. Their status and any requirements they introduce belong in the applicable specification.

The project leaves implementation choices, tools, services and business models to participants. An implementation can use the package format without a particular model, registry or marketplace. Authorization for side effects belongs to the host and the consumer.

## Status and participation

The 0.1 text is a candidate Public Working Draft. This is a non-binding project draft that invites implementation and comment and may change. Its technical requirements describe what a particular conformance claim means. No external standards body has endorsed the draft, and the project operates no certification program. Participation and conformance claims grant no intellectual property rights. See the applicable terms in [Licensing](LICENSING.md).

The project starts under founder stewardship. Anyone may propose changes and review public proposals when those channels are available. The [governance process](GOVERNANCE.md) explains how changes are decided and how stewardship can pass to others. The [contribution guide](CONTRIBUTING.md) explains how to get involved.
