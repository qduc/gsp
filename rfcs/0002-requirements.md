# 0002 · Product requirements

Draft 0.1 · Core

The requirements file has exactly one key, `requirements`, containing a nonempty sequence. Each item has exactly three string fields.

```yaml
requirements:
  - id: UI-1
    priority: MUST
    statement: On first launch, display Hello in the main window.
```

IDs use ASCII and match `^[A-Z][A-Z0-9]*-[1-9][0-9]*$` and MUST be unique within the package's requirements and checks combined. Preserve IDs across editorial changes. Retire an ID when its observable meaning changes and never recycle it within the same package ID. A change to the observable behavior tested requires a new check ID. Changing a test procedure alone need not replace the requirement.

The priority is MUST (required), SHOULD (expected with explained deviations) or MAY (optional). Every requirement MUST be covered by at least one check, including optional behaviors. The checks own the links so there is only one graph to maintain.

Statements SHOULD specify the trigger, observable result and relevant boundaries. “Fast” leaves the verifier guessing. “Restore a minimized window when its button is selected” names an action and outcome. A platform constraint can legitimately restrict implementation.

A guide cannot weaken a requirement. When a check contradicts a statement, report a specification conflict and block that claim until resolved. A builder MUST NOT silently edit the original contract to match the artifact.

Open question — Should replacements carry machine-readable links to retired IDs?
