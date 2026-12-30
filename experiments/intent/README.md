# From a sentence to a stopwatch

> Use GSP and build me a stopwatch

On 30 December 2026 a fresh gpt-6.2-sol agent received that entire brief through a temporary local adapter. The driver ran the equivalent of `make "Use GSP and build me a stopwatch" --agent ./bridge --verifier ./bridge`. The adapter exchanged requests with the live agent over local pipes. The same agent performed the three stages, so the [report](report.json) labels the checks as self-verification. The installed Codex CLI in this test environment could not authenticate a separate nested session. The trial used the [executable interface](../../tools/agents.md#adapter-contract).

The [recorded translation](intent.json) treats “Use GSP” as a workflow instruction. It connects the product request to a single elapsed-time requirement and two behavioral checks. The driver validated the package and passed its contract to the builder. The builder chose a browser interface with [HTML](app/index.html), [CSS](app/stopwatch.css) and [JavaScript](app/stopwatch.js). It added resume and reset without making either mandatory for other implementations.

The driver created a ZIP, supplied it to the verification stage and checked the returned digest and observations. Generation required one attempt and no author decisions. In the browser the idle readout held at zero, then counted two seconds. After Stop it held the same value while the clock advanced three more seconds. The test used an offline intercepted loopback origin. Direct file navigation was blocked by browser policy. No service was published.

## Replay locally

Use the [Python dependencies](../../tools/README.md#inspect-and-resolve-with-python). From the repository root, run the following to keep a copy of the package, app and ZIP in a new folder.

```sh
python3 experiments/intent/replay.py --output .gsp-stopwatch
python3 tools/gsp.py report .gsp-stopwatch/package experiments/intent/report.json \
  --artifact .gsp-stopwatch/build/artifact.zip --choices '{}' --require-pass
```

The [replay](replay.py) uses the recorded model response and original files. It recompiles the package, rebuilds the ZIP and compares the snapshot, source and artifact against the original report offline. Omit `--output` to use a temporary directory. This tests reproducibility of the handoff. A new model invocation can produce a different implementation.

For a fresh behavioral test, inspect the source and harness first. Use an isolated environment with Playwright for Python 1.62 and Chromium. The following command executes only the reviewed app after checking the ZIP digest.

```sh
python3 experiments/intent/replay.py --browser
```

The test routes three local files into a disposable offline browser context, controls the monotonic clock and checks the visible digits. It also exercises keyboard resume, a minute boundary and reset. It prints fresh observations without rewriting the recorded report. These checks cover the recorded conditions and leave real-world drift, very long durations and other browsers open for review.

## Other trials

In a simulated conversation a fresh agent received “Use GSP and build me something like Ticketmaster.” It showed event discovery and seat selection. After “I don't know” it compared a suggested pair with choosing two seats on a map. Neither step emitted a contract. The next reply narrowed the product to a school play, two adjacent seats and undo, with no sign-in, payment or real reservations. The resulting offline chart passed six self-checks in Chromium. Replaying the responses through a fresh starter produced the same app bytes.

The [starter](../../docs/build.md#one-time-setup) includes an illustrative version of that comparison in `Show-me.html`. Its two sketches use fictional data. The private run is excluded.

We also installed the project skill in fresh workspaces. A CSV totals program passed four required checks, including late invalid rows producing no partial output. After a request for a top-N option, its revised version passed eight checks and nine default-mode comparisons against the original. A packing planner passed four of six checks. Browser policy blocked both direct-file procedures. Its corresponding offline loopback checks, including persistence across restarts, succeeded separately.

A first compiler trial repeated “active window” without resolving the sibling-window case. We added guidance to compare plausible interpretations against concrete examples. A fresh trial asked which window should minimize and emitted the package after receiving the answer. A separate incompatible layout brief produced a 3,900-point minimum against a 1,440-point row, then compiled after the author allowed multiple rows. These trials illustrate why valid structure alone cannot establish that a model understood the request. Only the stopwatch recording is included for replay here.
