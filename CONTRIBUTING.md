# Contributing to GSP

**Current status · feedback only.** The project is preparing a public review. Until the rights holders approve [contribution terms](LICENSING.md), please report observations and questions separately from patches. Maintainers should defer incorporating submitted text, code or fixtures. No contributor agreement is in effect.

Start with the [0.1 specification](spec/0.1/README.md) and the [review guide](docs/review.md). When the feedback channel opens, identify the revision, role, minimal conditions and decisions that differed. Remove private content and follow the [security policy](SECURITY.md) for sensitive findings.

## Proposed process once contribution terms are in place

Use the repository’s issue or pull request tracker when available. For an editorial fix or a localized tool correction, a pull request can stand on its own. For a change to conformance, authority or interchange, start with an issue or draft RFC and link it from the pull request.

- Point to the specification version and passage, or the tool and version you used.
- Explain the observed problem and proposed behavior. Provide a small, shareable example or counterexample.
- Describe the effect on existing packages and implementations, including what might need to migrate.
- Include a fixture or describe how two independent implementations could compare results.
- List open questions and any review you need.

Install the [tool dependencies](tools/README.md#inspect-and-resolve-with-python) and run `python3 -m unittest discover -s tools -p 'test*.py'` for changes to the tools, fixtures or tested rules. Include the relevant results and identify any manual checks. Remove secrets, personal data and material you lack permission to share. When reporting a possible vulnerability, follow the [security policy](SECURITY.md).

Read the [code of conduct](CODE_OF_CONDUCT.md), [governance](GOVERNANCE.md) and [licensing status](LICENSING.md) before contributing. Submit only work you have permission to share under the applicable contribution terms. Discuss contributions that may raise ownership or licensing questions with a maintainer before posting the material.
