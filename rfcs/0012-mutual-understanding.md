# 0012 · Mutual understanding before a build

Draft 0.1 · Exploratory · Interaction guidance

> **Person** · Build me something like Ticketmaster.
>
> **Agent** · Shows a seat map and a door check-in list for the same play. “Which part would you keep?”
>
> **Person** · I don't know.
>
> **Agent** · Shows two friends trying to sit together. They can pick a pair on the map or take the best available pair.
>
> **Person** · Just the map. It's for a school play. Nobody pays.

The agent now has enough to try something useful. The person never had to describe a ticketing system.

## What the person sees

1. **Start with the outcome.** For a clear request, build it. If different interpretations would change the product, show a small, reversible example with fictional data. Use a working interaction when practical. Label sketches honestly.
2. **Make it easy to react.** Hold the example steady and change the behavior that matters. Ask at most one short question. The person can point to a detail, correct the premise, combine ideas, reject them all or delegate a choice.
3. **Change the example when someone is unsure.** Zoom in on a single moment or show the result of one action. Avoid another round of abstract questions. If examples stop helping, leave the decision open and offer a reversible next step.
4. **Build what became clear.** Keep unrelated decisions intact. Show the result first. Mention any material gaps, cost or risk before the person relies on it. Make the full contract and evidence available on request.

Use a form the person can perceive and operate. Two short descriptions can convey the same choice as two pictures. For a command-line tool, one input and two possible outputs can be enough.

## What the agent keeps

Keep the [compilation record](0011-intent-compiler.md) private. Distinguish the person's words, the agent's proposed examples and any actual decision. Retain enough context to interpret “that one, without the checkout.” If the reference is ambiguous, point to the specific detail that needs confirmation.

Viewing a sketch, clicking through a sample, silence and uncertainty grant no authority. A preference for the map says nothing about the sample venue, colors, payment provider or guest data. Respect the scope of any delegation and the [separate authorization needed for external actions](0008-trust.md).

## Try the approach

In the [optional driver](../tools/agents.md#visual-exploration), compare a clear brief with an ambiguous reference. Check that a clear brief can proceed immediately. With the reference, try “I don't know” twice, then keep one detail. Look for a different example, no invented answer, and a final package that stands on its own without the sketches.

This proposal introduces no package fields, required user interface or new conformance claim.
