# Invitation to review GSP 0.1

*Draft announcement. Supply the permanent release link, review channel and UTC closing date before sending.*

Can two builders start with the same description of a product and give a reviewer enough evidence to decide whether both delivered it?

Generative Software Package (GSP) proposes a small directory format for that handoff. A package describes observable requirements, consumer settings, requested permissions and acceptance checks. Different builders can choose different code and tools.

We invite review of the proposed [0.1 Core](../spec/0.1/README.md). Try [Line Tally](../packages/line-tally/README.md), implement a reader from the text, or apply the format to one of your own products. We especially want to hear about a package that two readers interpret differently, a setting that changes its meaning, a passing check that hides a real failure, or a handoff that leaves authority unclear.

The project has run local [reader](../experiments/reader/README.md) and [build](../experiments/line-tally/README.md) exercises. We welcome reproductions under independent control. Include the revision, a shareable example, what you expected, what happened and what change would resolve the difference. See the [review guide](review.md) and [participation process](../CONTRIBUTING.md). Send sensitive findings through [the security channel](../SECURITY.md).
