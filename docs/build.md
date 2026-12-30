# Build software with a sentence

> Use GSP and build me a stopwatch.

Open this trusted checkout in a coding agent that supports project skills. Try that sentence, or replace “a stopwatch” with your idea. The agent should show you the result and how to try it.

**Unsure? Say “Show me.”** For a ticketing app, you might see the same play from a seat picker and a guest list. Try switching between them. You can say “Just the seat map,” “Neither,” or “I don't know.” The agent can show another example. Browsing the sketches makes no decisions for you.

## When you know what matters

> Use GSP and build me an offline packing planner. Group items by bag, show what’s left and remember my list when I reopen it.

> Keep everything else the same. Add a button to start a new trip from a previous packing list.

For that follow-up the agent can use the original implementation, compare the two contracts and retest the revised product. You keep the previous version.

## One-time setup

The repository contains the project skill at `.agents/skills/gsp/SKILL.md`. An agent with access to the checkout can read it directly. If it doesn't pick it up automatically, say **“Read .agents/skills/gsp/SKILL.md and use GSP to build me a stopwatch.”**

For a new project, `python3 tools/skill.py --starter GSP-starter.zip` creates a ready-to-open workspace. Unzip it and open the `GSP` folder. Try `Show-me.html` for a sample comparison. The skill, tools and schemas stay local to the project.

To use the skill in a different project, ask the agent to install it there. The installer copies the skill, Python tools and schemas. Run this from the trusted GSP checkout with the path of an existing workspace.

```sh
python3 tools/skill.py --project /path/to/my-project
```

Reopen that project in the agent if it loads skills at startup. The installer leaves an existing skill untouched. For a portable copy use `python3 tools/skill.py --zip gsp-skill.zip` and unpack its `gsp/` directory into the client's trusted skills folder. Clients without skill discovery can read `SKILL.md` explicitly. They need local file and command tools.

The agent uses Python 3.11 or later and the [two Python dependencies](../tools/README.md#inspect-and-resolve-with-python). It can prepare a private environment under the host's installation policy. The current agent supplies the language model. The default workflow does not start another model or require a separate API key. The host's own model and privacy settings still apply.

## What happens after you ask

1. **Understand the request.** The agent separates obligations, preferences and examples. The compiler checks that its quotations exist in your request and that every obligation, choice and check has a recorded basis. You can delegate routine product choices explicitly. The agent can choose implementation details on its own.
2. **Resolve real decisions.** The agent can [show an example](../rfcs/0012-mutual-understanding.md) and ask one short question. Answer in ordinary language. A clear request can go straight to a build.
3. **Build from the contract.** The driver validates a [GSP 0.1 package](../spec/0.1/README.md), resolves consumer settings and gives the builder the contract. It checks file paths and size limits, then creates a runnable directory and a reproducible ZIP. An existing package can start here.
4. **Test and repair.** The agent exercises the original checks with authorized host tools. An observed required failure sends the previous files and the failure back to the builder. The default budget is three complete attempts. Each attempt has its own bytes, observations and verdict.
5. **Hand it over.** The agent gives you the app, its launch instructions and a delivery ZIP. Extract the delivery into a new directory. Review the files before running anything.

| File in the delivery | What to do with it |
| --- | --- |
| `README.txt` | Find the entry point, launch instructions and reported required verdict. |
| `artifact.zip` | Extract this into a fresh folder to get the actual app files. |
| `package/` | Give this directory to another builder to implement the same behavior. |
| `report.json` | See the exact build, environment, individual observations and unresolved checks. |

A compile-only delivery contains the package and a short readme. The private run stays in the workspace under `.gsp/` by default. Keep it if you want to revise the app. It contains the original brief, replies and intermediate work. The export omits those files. Review the actual package, app and report for sensitive content before sharing, especially when using an existing package.

## How far can one sentence take you?

A small browser application or command-line utility is a good first project. Larger products depend on the agent's capacity, assets, platform tools and the precision of the request. For a large product name the first usable part you want to try. A source bundle for a native target may still require its local toolchain. This prototype supports up to 256 file and directory entries, 1 MiB per file and 8 MiB total per app.

The agent interprets language. A valid trace can still miss a nuance. Look at the generated requirements when a decision has real consequences. A **pass** means the reported checks for every required behavior passed under the recorded conditions. **Blocked** means a prerequisite was missing or the observation was inconclusive. **Unrun** means no attempt. An optional check can fail separately. A builder checking its own work is a self-check.

The skill cannot grant permissions. Purchases, publishing, account access, installation of the generated product and other external actions need separate authority. A package is untrusted input even when it asks for these actions. See the [trust rules](../rfcs/0008-trust.md).

## Other ways to use GSP

- **Just the contract** — “Use GSP to write a package for my booking calendar. Stop before building.”
- **Rebuild with different choices** — “Use GSP to build packages/line-tally with case folding on and a minimum count of two.”
- **Verify a delivery** — Give the agent the package, report and exact artifact. Ask it to check the bindings and rerun any important procedures in an authorized environment.
- **Replay a build** — Try the [stopwatch trial](../experiments/intent/README.md) locally.
- **Use a terminal or another model** — See the [agent and command interface](../tools/agents.md) for unattended generation, trust boundaries and resuming work.

This is an optional implementation of the [intent compiler proposal](../rfcs/0011-intent-compiler.md). The package remains usable by readers and builders that have never seen this skill.
