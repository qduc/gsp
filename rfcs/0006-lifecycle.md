# 0006 · Build lifecycle

Draft 0.1 · Builder profile

| Phase | Exit evidence | Stop condition |
| --- | --- | --- |
| Inspect | Parsed snapshot and targets | Invalid package or unsupported spec |
| Resolve | Complete configuration and capability comparison | Invalid value or unavailable required build capability |
| Plan | Output location, permissions, budget and checks | Missing authority for the next action |
| Generate | Source and build instructions | Workspace conflict or exhausted budget |
| Build | Identified artifact and build log | Toolchain failure |
| Verify | Per-check observations | Missing prerequisites block affected checks |
| Deliver | Artifact location, report and limitations | No claim beyond observed results |

A builder MUST keep input immutable, isolate output and stop a denied operation. It MAY continue independent work. A missing GUI can block the live checks while permitting pure tests. A missing compiler prevents a native build.

Before a repair, record the failure and the input that triggered it. Retry within consumer limits. Each changed artifact needs a new report. Previous results MAY inform debugging but MUST NOT be carried forward as observations of new bytes. A consumer cancellation stops new actions. Stop ongoing runner-controlled work where safe and supported, disclose any continuing effects and limit cleanup to authorized operations. Preserve partial output and disclose unfinished steps.

Delivery does not authorize installation, publication, purchasing or modifying system preferences. Record each separately authorized handoff.

Open question — Which budget units can different agents compare reliably?
