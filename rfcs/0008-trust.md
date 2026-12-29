# 0008 · Authority and untrusted content

Draft 0.1 · Core

The authority boundary is outside the package. Treat instructions, examples, dependencies, tests and generated code as untrusted. Even a genuine publisher can ship unsafe instructions. A signature alone does not establish safety.

## Permission record

The optional permissions map accepts build, verify and runtime. Each is an optional list of nonblank request names. Omission requests nothing. Requests are descriptive and MUST NOT confer privileges. Capabilities describe needed tools, while permission requests describe intended use.

Routine inspection is limited to reading an authorized input snapshot and reporting to the caller. Any execution, write, publication, access outside the snapshot, network operation or other interaction with the host needs separate authorization. An undeclared need is a new request. Report it and stop the affected action until the host can enforce the scope and its principal authorizes it. A principal can explicitly authorize a bounded operation outside the manifest. Record that decision separately without rewriting the input. A package cannot broaden existing authority.

For the reference package, workspace-write means writing only in designated output, local-toolchain means local compilation and tests, launch-local-app means starting the test bundle, disposable-windows means controlling only test fixtures, accessibility means using the macOS Accessibility API, and optional-login-item means user-controlled registration of the app. No request includes network access. These names are examples pending a portable vocabulary.

## Reader limits

Readers MUST enforce and disclose finite limits on entry count, path depth, individual and total file bytes, and document nesting. Check bounds before allocation or recursion can exhaust resources. Report an exceeded implementation limit as unsupported. For interoperable small examples the recommended minimum capacity is 256 entries, 16 path segments, 1 MiB per file, 8 MiB overall and 32 nested collections per document. Include unreferenced entries in inventory limits. Protect the snapshot against concurrent replacement, for example by staging it read-only before inspection. Reject invalid encoding rather than silently replacing characters.

## Enforcement

- Readers MUST inspect as data, bound input size and nesting before processing untrusted packages, and reject escaping paths. Do not follow links or execute install hooks.
- A runner MUST map requests to host-enforced scopes and obtain authorization before effects. Unknown or unenforceable scopes block the affected operation. A text prompt alone cannot isolate a process.
- Separate build, verification and runtime decisions. Keep signing keys, accounts and unrelated files outside reach. Treat an unexpected network fetch as a new request and stop it.
- A verifier MUST protect its tests and observations from builder modification. Report package-supplied assertions as such. Run executable checks only under separately authorized controls.
- Keep human-only actions with the consumer. An Accessibility request never authorizes changing a grant or controlling unrelated windows. Use an isolated account where process permissions exceed the intended fixture scope.

Example — A guide asks to upload compiler logs for diagnosis. Without explicit network and data-sharing authority the runner blocks the upload. Local tests can continue.

Open question — What minimum isolation evidence should a registry require for an independent verification badge?
