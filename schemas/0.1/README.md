# JSON Schemas for GSP 0.1

These standalone [Draft 2020-12](https://json-schema.org/draft/2020-12) schemas are informative. Each uses local references only. No network resolution is needed. Apply the schema matching the **role** specified in the [manifest](../../rfcs/0001-format.md). Filenames other than `gsp.yaml` are author choices.

| Input | Schema |
| --- | --- |
| Decoded `gsp.yaml` | [Manifest](manifest.schema.json) |
| Decoded `requirements` file | [Requirements](requirements.schema.json) |
| Decoded `verification` file | [Verification](verification.schema.json) |
| Decoded `configuration` file, if present | [Configuration](configuration.schema.json) |
| Optional `gsp-report/0.1` JSON record | [Report](report.schema.json) |

Before validating, bound the input, preserve and check duplicate keys, apply the [Core scalar rules](../../rfcs/0001-format.md#record-syntax) and reject unsupported syntax and types. JSON Schema sees decoded values. It cannot recover the difference between `1` and `1.0` after conversion, check the original Unicode encoding or prevent a YAML loader from executing tags.

After validation, check exact file identities, coverage, unique IDs, typed membership of defaults and selections, intended configuration, report bindings, known findings and verdicts as applicable. Assess evidence and authorization separately. A schema pass is a partial check. See [the common suite](../../conformance/README.md).

## Editor example

Point an editor's YAML extension at a local copy. For example, the following workspace setting targets the three examples when this repository is the workspace root. Extension-specific diagnostics can differ from GSP when the extension uses another scalar resolver or schema dialect. Do not add schema fields or directives to a package.

```json
{
  "yaml.schemas": {
    "./schemas/0.1/manifest.schema.json": "packages/*/gsp.yaml",
    "./schemas/0.1/requirements.schema.json": "packages/*/requirements.yaml",
    "./schemas/0.1/verification.schema.json": "packages/*/acceptance.yaml",
    "./schemas/0.1/configuration.schema.json": "packages/*/configuration.yaml"
  }
}
```
