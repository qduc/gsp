# 0005 · Composition and dependencies

Draft 0.1 · Exploratory

A future builder could import the window selection rules from one package and a shelf renderer from another. A name collision is easy to detect. Two different policies for the same click are harder.

## Proposed resolution

1. Resolve each declared dependency to an exact package snapshot before exposing text to an agent. Start with exact versions. Reject cycles and inconsistent content for one identifier and version.
2. Qualify imported requirements and checks with their package id. Preserve each source's local links. Keep configuration private unless explicitly exposed by the parent.
3. Compare target constraints and required behaviors. If one package requires click-to-minimize and another prohibits it, surface both IDs and stop. Traversal order cannot determine policy.
4. Present all requested permissions by origin and phase. Approval for the parent conveys no approval for new capabilities.
5. Lock snapshots and run imported checks plus an integration check owned by the parent. A successful child build says nothing about the assembled UI.

A 0.1 author can publish a self-contained package with reviewed requirements and attribution. The core reader rejects a proposed dependencies key until a version defines resolution.

Open question — Should reusable capabilities have explicit input and output contracts before supporting arbitrary package graphs?
