# Window Taskbar · Reference package 01

Build a small Mac utility for someone switching among many documents. A click on a visible title should take the user straight to that document. Keep each window individually actionable even when horizontal space runs out.

This package distills the Window Taskbar working tree into an independent build exercise. It includes no original app sources or icons. Read [the manifest](gsp.yaml), [requirements](requirements.yaml), [parameters](configuration.yaml) and [checks](acceptance.yaml). No sibling checkout is needed.

## Build brief

Use an empty writable project outside this package. Produce Swift Package Manager sources, tests, a repeatable local build script, an arm64 app bundle, launch instructions and an evidence report. Use an original icon and a distinct bundle identifier for test builds. Keep generated files and reports outside this input directory.

Resolve the five defaults before coding. For a second run try `{row_height: 38, minimum_width: 101, maximum_rows: 1, keep_visible: manual, badges: false}`. Both runs must support live preference changes. Use isolated preferences for each run.

## Implementation notes

1. Start with pure Swift identity, ordering, visibility and geometry. Reconcile handles within process lifetimes. Titles are labels. Treat failed enumeration differently from a successful empty list. A minimized standard window may reappear with a dialog subrole, so check minimized state while filtering.
2. Serialize Accessibility operations away from the main actor. Try a 250 ms refresh with one scan in flight and bounded per-app queries. Recheck live focus immediately before minimizing. If a target vanishes, abandon its action. Prefer ordinary close and quit requests.
3. Render a nonactivating accessory panel on the main actor. Start 6 pt above the visible bottom, with 12 pt side clearance, 6 pt inner padding, 3 pt gaps, 156 pt preferred title width and a 32 pt overflow control. Reserve menu space before measuring rows. Freeze the menu or drag snapshot until interaction finishes.
4. Keep a separate visibility ranking. One workable rule decays scores by 0.85 per focus switch and adds one to the new focus. Ignore polling repeats. Rank a promoted item above fresh arrivals, then by score, breaking ties in manual order. Filter manual order by the winning set. Keep history in memory. Exclude menu-only apps before ranking.
5. When enabled, read Dock status labels about every two seconds through Accessibility. Avoid collecting message contents or retaining window titles in reports. Use the system login-item service for explicit opt-in.

## Verification handoff

Run pure tests first. Launch the actual bundle through Launch Services for visual and behavioral checks. Use disposable documents only. Never alter another installation, Dock preferences or permission grants. A tester handles permission changes and login checks separately. Record blocked checks when those prerequisites are missing.

The shelf targets the primary display. Cross-Space activation depends on macOS and the owning app. Unsupported custom panels, thumbnails, commercial licensing, multi-display shelves and automatic updating are outside this exercise.
