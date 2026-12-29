# 0001 · Directory and manifest

Draft 0.1 · Core

## Snapshot and paths

A package is a directory containing a regular file named `gsp.yaml` at its root. Inspect a stable snapshot as data. Inventory the entire tree, including unreferenced entries. A root that is itself a link, symbolic links, regular files with more than one hard link, special files and entries other than directories and regular files are forbidden. Do not follow links, traverse mount points or execute content during inspection. Apply the limits in [0008](0008-trust.md).

Paths are case-sensitive, relative to the package root, with ASCII slash separators. Every path in the inventory as well as each reference follows these rules. Each segment matches `[A-Za-z0-9_.-]+` in full and is neither `.` nor `..`. Reject empty segments, absolute paths, backslashes and references with different spelling or case. If a host cannot represent inventory names distinctly and safely, report unsupported and refuse to materialize the tree there. For example, a case-sensitive host may distinguish `A` and `a` while a case-insensitive one cannot. Match against the inventory before opening a reference. Every reference denotes a regular file. The manifest, requirements, verification, configuration and guide, when present, MUST designate distinct files. Only declared structured records are parsed as YAML. Unreferenced files can contain arbitrary bytes.

## Record syntax

Each structured file is exactly one [YAML 1.2.2](https://yaml.org/spec/1.2.2/) document in UTF-8 without a leading byte order mark. Use YAML syntax and scalar presentation styles with the following GSP resolution rules **instead of** a library's implicit schema. Use a representation that preserves key occurrences, tags, anchors and scalar style until checked. Reject lines starting with a percent sign in column one and literal U+0085, U+2028 or U+2029 anywhere in YAML source to avoid parser-dependent line handling. Quoted escapes can represent these characters. Reject directives, anchors, aliases, explicit tags, merge keys (including a key named `<<`) and duplicate keys at any depth. Comments and optional document markers have no semantic effect.

Mappings have unique string keys. Sequences have unique entries unless specified otherwise. Compare values by type and value, strings by exact Unicode scalar sequence, lists in order and maps independent of key order. Do not normalize case or Unicode. All strings including keys must contain a character outside the Unicode White_Space set (U+0009–000D, 0020, 0085, 00A0, 1680, 2000–200A, 2028–2029, 202F, 205F, 3000). Reject U+0000 and surrogate code points in decoded strings.

Resolve scalars after YAML escape processing and folding, in this order. Patterns use ASCII character classes and full matches unless described as prefixes.

1. Quoted and block scalars are strings. The empty plain scalar is invalid.
2. Plain `true` and `false` are booleans.
3. A plain `[+-]?(0|[1-9][0-9]*)` is a decimal integer. Its value MUST lie between −9007199254740991 and 9007199254740991 inclusive. Signed zero denotes zero.
4. Reject other plain scalars with prefix `[+-]?([0-9]|[.][0-9])`. Reject `~` and any ASCII case variant of `null`, `true`, `false`, `yes`, `no`, `on`, `off`, `.nan`, `.inf`, `+.inf` or `-.inf` not already resolved above.
5. All other scalars are strings. No other types are permitted.

Quote versions, dates, numeric-looking text and reserved words intended as strings, including parameter names such as `"on"`. Every record is closed. Reject unknown fields at any depth in a supported version. All single-valued manifest fields except `target` and `permissions` are strings unless a list is specified.

## Complete minimal manifest

```yaml
spec: "gsp/0.1"
id: example/greeting
version: "1.0.0"
name: Greeting
requirements: requirements.yaml
verification: acceptance.yaml
```

All six keys are required. The `spec` value is exactly `gsp/0.1`. The `name` is a display string. The id has two lowercase ASCII components separated by a slash, each starting with a letter and continuing with letters, digits or hyphens. The package version is three dot-separated nonnegative decimal integers without leading zeros. It evolves independently of the spec. The last two fields point to [0002](0002-requirements.md) and [0004](0004-verification.md) files.

| Optional key | Shape and omission behavior |
| --- | --- |
| guide | Path to UTF-8 Markdown advice. Omit for no guidance. |
| configuration | Path to [0003](0003-configuration.md) definitions. Omit for no choices. |
| target | Nonempty map of string constraints from os, minimum_os, arch, toolchain. Omitted constraints are unspecified. |
| capabilities | List of string builder capability names. Default empty. |
| permissions | Map of action requests by phase per [0008](0008-trust.md). Default empty. |
| license | Text identifying creator-supplied terms. Omission makes no licensing assertion. |

Unknown capabilities or targets may be structurally valid. A builder unable to interpret them MUST report them before attempting the affected work. An unreferenced file has no instructional authority.

Open question — Should a future wire representation require canonical JSON for machine-readable records?
