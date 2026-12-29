# 0001 · Directory and manifest

Draft 0.1 · Core

A package is a directory rooted at a regular file named `gsp.yaml`. Readers MUST treat paths as relative to that root, case-sensitive, slash-separated ASCII segments containing letters, digits, dot, underscore or hyphen. Empty segments, single or double dot segments, links and special files are forbidden. Reject paths that alias on the destination filesystem. A referenced file MUST exist. Readers MUST NOT execute content during inspection.

Structured files contain one UTF-8 YAML document. Only mappings with unique string keys, sequences, strings, booleans and decimal integers are supported. Reject aliases, anchors, explicit tags, merge keys and duplicate keys. Quote ambiguous strings such as versions and dates. Readers MUST reject unknown fields in defined records and unsupported spec versions. All strings are nonblank. Lists contain unique entries unless otherwise specified.

## Complete minimal manifest

```yaml
spec: "gsp/0.1"
id: example/greeting
version: "1.0.0"
name: Greeting
requirements: requirements.yaml
verification: acceptance.yaml
```

All six keys are required. The id has two lowercase ASCII components separated by a slash, each starting with a letter and continuing with letters, digits or hyphens. The package version is three dot-separated nonnegative decimal integers without leading zeros. It evolves independently of the spec. The last two fields point to [0002](0002-requirements.md) and [0004](0004-verification.md) files.

| Optional key | Shape and omission behavior |
| --- | --- |
| guide | Path to UTF-8 Markdown advice. Omit for no guidance. |
| configuration | Path to [0003](0003-configuration.md) definitions. Omit for no choices. |
| target | Nonempty map of string constraints from os, minimum_os, arch, toolchain. Omitted constraints are unspecified. |
| capabilities | List of builder capability names. Default empty. |
| permissions | Map of action requests by phase per [0008](0008-trust.md). Default empty. |
| license | Text identifying creator-supplied terms. Omission makes no licensing assertion. |

Unknown capabilities or targets may be structurally valid. A builder unable to interpret them MUST report them before attempting the affected work. An unreferenced file has no instructional authority.

Open question — Should a future wire representation require canonical JSON for machine-readable records?
