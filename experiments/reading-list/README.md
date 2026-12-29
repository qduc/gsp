# Reading List · A partially verified browser build

**Required verdict · blocked** · Seven checks passed. TEST-8 needs a human accessibility review. [Report](report.json) · [Acceptance procedures](../../packages/reading-list/acceptance.yaml) · [Build contract](../../packages/reading-list/README.md)

On 29 December 2026 a fresh gpt-6.2-sol builder received the five package files, a blank output location and instructions to produce one offline HTML file using localStorage for Chromium. It recorded the defaults `initial_filter="all"` and `confirm_removal=true` before generation. The [artifact](index.html) is the submitted file. See the [current edition index](../../spec/0.1/README.md). The pilot used the Core and Report profile at Git revision `75805c76f9f72eecd3b44655cbce0368a6290cce`.

The coordinator reviewed the source and exercised the page with [Playwright](replay.py) under shared project control. The test server served only the reviewed bytes on a random loopback port. The disposable profile blocked service workers. Request routing permitted only GET for the document at the selected origin. We inspected the app's destinations and observed nine local document requests and no others. These controls apply to this reviewed app and browser context. They do not isolate a general-purpose browser from the host.

## Results

| Checks | Observation |
| --- | --- |
| TEST-1 to TEST-4 | The page worked locally, displayed title markup literally, kept duplicate entries distinct and honored confirmation and cancellation. |
| TEST-5 and TEST-6 | Filters responded to changes in order. The configured selection returned on reload. Status changes and removals survived a full Chromium restart with the same profile and origin. |
| TEST-7 | The fixture made storage writes fail while reads stayed available. Failed add, toggle and removal attempts kept the last saved state and showed a visible error. Retrying added the retained title once. |
| TEST-8 | Keyboard and role checks exercised adding, filtering, marking, canceling and removing. The original check asks a human to assess keyboard focus and accessible information. That review remains outstanding. |

The first harness attempt stopped at a digest guard while the builder completed its final edit. We reviewed the completed file before execution. A subsequent trial stopped when the page’s content security policy blocked the harness’s string-based wait. The harness now observes dialog visibility without changing the application or its policy. The report covers the final complete replay. No prior observation was carried forward.

## Reproduce

From a trusted checkout, review the HTML and harness first. Use Python 3.12, [the project tools](../../tools/README.md), Playwright for Python and an installed Chromium on PATH. If `chromium` is unavailable, install Playwright’s Chromium separately. Browser execution needs permission to use loopback and a disposable profile.

```sh
python3 -m pip install playwright==1.62.0
python3 experiments/reading-list/replay.py
python3 tools/gsp.py report packages/reading-list \
  experiments/reading-list/report.json --choices '{}' \
  --artifact experiments/reading-list/index.html
```

Replay completion means the automated probes completed. The human check stays blocked. To perform it, serve just the reviewed HTML on loopback, open it in a fresh test profile and follow TEST-8 with a keyboard and a screen reader or browser accessibility inspector. Preserve the original report and record a separate complete verification run for any new overall claim. The build assumes a single active tab. Simultaneous writers and non-default configurations were outside this exercise.
