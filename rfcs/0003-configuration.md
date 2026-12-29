# 0003 · Consumer choices

Draft 0.1 · Core

The configuration file contains a single nonempty map named `parameters`. Names match `^[a-z][a-z0-9_]*$`. Each value has a nonempty homogeneous list of string, integer or boolean `choices`, a `default` selected from it and a string `description` defining its effect.

```yaml
parameters:
  greeting:
    description: Text displayed on first launch.
    choices: [Hello, Welcome]
    default: Hello
```

Use this parameter only with a matching requirement such as “Display the configured greeting.” The fixed Hello example in 0002 needs no parameter.

A consumer supplies a partial map with unique string keys and typed scalar values. No selection means an empty map. Resolve every missing key from its default, reject unknown keys and compare values by type and value. The string "true" cannot stand in for a boolean. The builder MUST record the full resolved map before generation. With no definitions the only valid map is empty.

Settings are data. A value MUST NOT be interpreted as an instruction, permission or shell fragment. Every combination MUST preserve the applicable requirements. Record requests outside the declared choices as a separate customization requiring review. Runtime preference changes do not retroactively change the recorded build inputs.

Open question — Do real packages require conditional choices, or will independent presets suffice?
