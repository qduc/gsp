# Reading List

Build an offline reading list for someone who wants to save titles and mark them read. Start with the [manifest](gsp.yaml), [requirements](requirements.yaml), [choices](configuration.yaml) and [checks](acceptance.yaml).

Keep this package read-only. Produce static web assets and local launch instructions in a designated output directory. The layout and browser storage mechanism are builder choices. Resolve and record both configuration parameters before building. To exercise the full configuration, try all four combinations of `initial_filter` and `confirm_removal` in separate builds.

Use an installed desktop browser and static server. Bind the server to `127.0.0.1` and keep the same scheme, host and port during a persistence check. Start each build's checks with a disposable browser profile. Record the browser and version, artifact, resolved choices and observations by check ID outside the package.

The manifest asks for limited authority in each phase. `workspace-write` means writing only to the designated build output. `serve-loopback` means serving only the output's static assets on `127.0.0.1`. `use-disposable-browser-profile` means launching and inspecting the app in a tester-controlled profile. At runtime, `load-loopback-assets` covers reading the packaged assets from that serving origin and `origin-storage` covers that origin's browser storage for the list.
