# Publishing GSP 0.1

**Current state** · Local candidate for Public Working Draft 1. No release date, final approval or certification has been recorded. This checklist separates preparing a proposal from accepting a standard.

## Before the first public working draft

| Decision | Candidate recommendation | Record needed |
| --- | --- | --- |
| Rights | Verify the provenance of the original text and Window Taskbar example. Approve licenses for prose and implementation materials. Review the separate question of standards patent commitments. | [Licensing scope](../LICENSING.md), authorized notices, full texts, contribution terms and any exclusions |
| Stewardship | Start with one accountable editor and a transparent review process. | Named editor, adoption of the [charter](../CHARTER.md) and [decision process](../GOVERNANCE.md), and a place to record objections |
| Reporting | Test a private security channel and identify a private conduct contact. Identify an alternate when available. | Working instructions in [SECURITY](../SECURITY.md) and [conduct](../CODE_OF_CONDUCT.md). Never include private details in a public issue. |
| Review | Invite creators, parser implementers, builders, verifiers and privacy reviewers. Allow at least 14 calendar days under the proposed process. | UTC opening and closing dates, a public issue or discussion and [review instructions](review.md) |
| Release | Authorize one exact revision and destination. | Commit ID, versioned release URL, archived source and reading copy with checksums |

Coordinate license, governance, contact and status updates across the landing page, index, participation files and release notes. Reconcile any alternative terms before accepting contributions. Do not present a proposal as an adopted commitment.

## Technical preflight

Start from a clean, trusted checkout on Linux. Use Python 3.12, Ruby 3.3 with Psych and Node.js 24. Dependency installation needs network access or a local cache. The replay and separate browser exercise execute reviewed examples. Use an isolated environment and no credentials.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r tools/requirements.txt -r site/requirements.txt
npm ci --prefix experiments/reader --ignore-scripts --no-audit --no-fund
python3 -m unittest discover -s tools -p 'test*.py'
ruby --disable-gems tools/test.rb
python3 tools/conformance.py -- python3 tools/gsp.py validate
python3 tools/conformance.py -- ruby --disable-gems tools/check.rb
python3 tools/conformance.py -- node experiments/reader/check.cjs
python3 tools/site.py --check
python3 experiments/line-tally/replay.py
python3 experiments/intent/replay.py
```

Run the separate [browser exercise](../experiments/reading-list/README.md) with its additional prerequisites. Record actual tool versions, skipped or blocked checks and the disposition of every difference. A limited browser run and the native macOS example do not establish cross-platform conformance. Verify that the examples still match their recorded reports. Preserve old reports and create fresh runs for changed artifacts.

## Build a review archive

From a clean Git checkout with the site dependencies installed, run `python3 tools/archive.py`. The tool reads one trusted commit, builds the reading copy from its exported files and writes a fresh ZIP under `dist/`. It prints the ZIP digest. No tag or network publication is involved.

Extract into an empty folder. The archive root contains `source/`, `reading/index.html`, `REVISION.txt` and `SHA256SUMS`. Run `sha256sum --check SHA256SUMS` there. Compare the revision in both trees with the intended commit. Compare the external ZIP digest through a trusted channel. A matching internal manifest detects accidental changes and cannot authenticate the publisher. Run the preflight from the extracted source as a final check.

## Freeze and announce

1. Review [the changes](../CHANGELOG.md) against the previous revision. Record the edition, rights decisions, review period and any material unresolved questions. Confirm that the reading copy and source identify the same revision.
2. Generate the [offline site](../site/README.md) and archive the selected commit. Verify links and checksums after extracting into a clean location. Keep secrets, caches, dependency trees and private evidence out of release assets.
3. After explicit approval, publish a signed annotated tag such as `v0.1.0-wd.1` and a prerelease referencing that commit. Publish the versioned reading copy and assets, including checksums and the full license terms. Check that every separately distributed copy carries its own approved notices and texts. Preserve the original tag, bytes and permanent links. An error needs dated errata or a new revision.
4. Open the public review with [the invitation](review-invitation.md) adapted to the actual URLs and closing date. Record each substantive concern, evidence, decision and unresolved objection. Reopen affected questions after material changes.

## Beyond the working draft

Before advancing, obtain independent review and at least two independently developed implementations of affected behavior under the proposed governance rules. Obtain a review of security, privacy, participation and intellectual property. Exercise a reader not derived from the project code and an end-to-end build under separate administrative control. Resolve or explicitly scope out any disagreement that can change a conformance result. Document compatibility commitments and migration for published inputs.

A stable 1.0 is a separate decision. A hosted registry, intent compiler and marketplace are optional projects. Consider a neutral standards host if multiple organizations need shared control. A project vote or release does not confer recognition from another body.
