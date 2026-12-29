# Trust boundaries for a GSP handoff

This is an implementer review guide for [Core 0008](../rfcs/0008-trust.md). The host, consumer and verifier may be different parties. A genuine package can still request an inappropriate action.

## Scope and assumptions

Protect the consumer's data and credentials, the original contract, the output workspace, evidence integrity and the ability to stop work. Treat package text, dependencies, generated files and third-party reports as untrusted. A runner needs a host that can enforce its permissions. If a required boundary is unavailable, stop the affected operation and record why. A prompt or a hash cannot enforce isolation.

| Stage | What can go wrong | Required decision or practical control | Check in a disposable environment |
| --- | --- | --- | --- |
| Receive | Bytes change after inspection or refer outside the intended directory. | Obtain an immutable snapshot outside the work tree. Limit entries, sizes and recursion. Reject links and cross-mount traversal. Preserve exact names. | Present a staged directory with a link. Confirm rejection before content access. Refuse to stage names that collide on this host. |
| Parse | A loader silently converts typed choices, accepts duplicate keys or constructs objects. | Use syntax events, check all occurrences, reject tags and bound inputs before construction. | Run the reader vectors, including aliases, reserved words, duplicates, Unicode and numeric bounds. |
| Interpret | Prose, a parameter or a sample document asks for unrelated actions. | Keep data separate from host instructions. Display scopes by phase. Ignore unreferenced material. Choose explicitly which files an agent can read. | Include advice to disclose private logs. The reader only reports data and the runner stops unauthorized sharing. |
| Build | An install action accesses credentials, the network or another project. | Use an isolated, disposable worker with read-only inputs, dedicated writable output, explicit resource budgets and no ambient credentials. Review any dependency fetch separately. | With network unavailable, an offline build works or reports a missing prerequisite. No implicit scope expansion. |
| Verify | Generated tests redefine success, or a report belongs to different bytes. | Protect original checks and evidence outside builder control. Identify the exact artifact, choices and environment. Review side effects before execution. | Swap in another reviewed artifact or change a choice. The evaluator rejects the pairing. A missing observation stays unrun. |
| Share | Evidence discloses titles, paths, private prompts, personal data or secrets. | Minimize collected data, review recipients and retention, remove sensitive content and record gaps. Keep evidence references inert. | Inspect an export for synthetic sensitive labels. Confirm a reference is never fetched during parsing. |
| Upgrade | A changed toolchain, expanded permission or altered user preference goes unnoticed. | Stage separately. Compare stable requirement IDs and scopes, preserve user edits, request fresh authority and retain a rollback copy. | Reject one new setting and confirm the original installation remains usable. |

## Scope example

For [Line Tally](../packages/line-tally/gsp.yaml), a consumer can approve writing the designated output, then separately approve launching a reviewed file against isolated pipes. Neither action authorizes publication. For [Window Taskbar](../packages/window-taskbar/gsp.yaml), an operating-system Accessibility grant can reach more than disposable windows. If a test account cannot provide the necessary isolation, report the affected checks as blocked. A tool must never grant itself Accessibility or change login settings merely to get a passing report.

## Residual risks

The included readers operate on already staged local directories. They cannot establish who supplied a snapshot or defend against a hostile host changing the tree. They check file bounds and syntax. They cannot tell whether a requirement is safe, whether every check is meaningful, or whether evidence was fabricated. The replay harness uses reviewed local examples and process timeouts. It provides no general execution sandbox. Untrusted archives, remote registries, executable test formats and signatures are outside the Core. Report concerns through [the security policy](../SECURITY.md).
