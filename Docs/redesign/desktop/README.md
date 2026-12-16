# Intel Mac desktop alpha

The desktop alpha embeds the existing React/Three.js workbench in an AppKit /
WKWebView host. Python remains the project and job authority; the existing C++
SPPS, TetGen and classical-theory binaries are bundled. It is not the earlier
Qt-widget launcher.

## Run

Open `build/desktop-polygon-alpha/I-Simpa Alpha.app` (build `20261215.1`) in Finder. Quit
an already running earlier alpha before launching the updated bundle. The build is an
x86_64 local alpha for the tested macOS 26 machine; the bundled engines currently
require macOS 26. It is ad-hoc signed, not Developer-ID signed or notarized.
No checkout, Node installation, separate Python installation or internet
connection is required at run time. The app can be moved as a whole.

File → Open accepts `.isimpa` and legacy `.proj`. Finder document events use the
same guarded open route. Legacy originals always require a separate `.isimpa`
save. Save As chooses a new destination; later Save updates that native study
atomically. Disk failures leave the prior file intact and the study modified.
Native recent files store actual file paths. Applied inputs and runs are also
checkpointed in `~/Library/Application Support/I-Simpa Alpha/session`.

Save now detects files changed externally or moved since opening. Reopen the
changed file or use Save As to choose the intended destination. Each open copy
keeps its own destination and version; an older open copy cannot silently
overwrite a newer saved one. A broken recent-files index is recoverable and
does not invalidate a successfully saved project.

View → Navigation device selects Automatic, Trackpad or Mouse. Automatic pans
precise scrolling and zooms discrete mouse wheels; Shift-scroll and Space use
pan, pinch zooms, and right-drag orbits. Override Automatic for a Magic Mouse if
you prefer wheel zoom. Browser design testing remains explicitly trackpad-only.

Panels can detach into native windows. Closing a panel returns its contents to
the main workbench; Restore panel layout recovers misplaced panels. Screen-change
handling constrains windows left outside available screens. Physical multi-monitor
unplug/replug and device feel still require human acceptance.

Closing protects pending field edits, offers Save/Don't Save/Cancel for modified
studies, and requires an explicit choice for active calculations. Shutdown
cancels owned work; the backend also exits when its host pipe closes. Reopening
recovers checkpoints without silently rerunning a completed/interrupted job.
A service or web-content crash offers recovery rather than silently presenting
an empty study. Raw results, original assets and extension data retain their
existing compatibility and scientific limits.

## Build and development

Use the canonical [clean-checkout build recipe](../reproducible-build.md). The complete frontend now lives in `src/workbench-web`, and the builder discovers NumPy and Shapely from the locked virtual environment.

For frontend iteration, keep using Vite / the local browser service. A development
launch may set `ISIMPA_DESKTOP_FRONTEND` to a built HTML file; shipping builds use
their bundled HTML. The normal host has no arbitrary-JavaScript test endpoint.
Native QA builds use the compile-time `DESKTOP_QA` flag and an isolated local
request directory. Dialog selections/alert choices are injected only in that QA
build; evidence distinguishes these from physical user actions.

## Qualification boundary

This is an Intel alpha implementation and machine validation, not blanket A06,
A07, scientific or production acceptance. Windows, Linux, native Apple Silicon,
older macOS, notarization, physical input/monitors/accessibility and the full
external-project/plugin corpus remain explicit qualification work. No capability
is retired. The numerical control compares identical frozen inputs with a
retained older 1.4-derived native SPPS binary; it does not claim an independently
downloaded official release or general convergence/calibration validation.

The [desktop reliability evidence](../gates/desktop-qualification-20261214.json)
adds fresh-mesh corpus runs, native lifecycle/navigation tests, forced host-loss
recovery and local performance observations. [Decision 0055](../decisions/0055-desktop-reliability-qualification.md)
defines the checks and their acceptance limits. Physical-device and clean-machine
acceptance are still required.

## Polygon-aware SPPS mapping

New receiving polygons use `spps-polygon-area-v1`. In Properties → Edit receiving
polygon, **SPPS sampling** explicitly changes an older definition. Existing
captures retain their estimator. A new run is required; switching the definition
is undoable. Physical cell area and estimator are available in captured-cell
inspection. Tables/CSV count cells, independently of display triangulation.

Pressure sampling rejects a point emitter coplanar with the receiver plane;
separate the source/plane or use a compatible method. Classical theory retains
its own estimator. The [phase evidence](../gates/polygon-sampling-20261215.json)
records independent references, native controls, actual UI and Laboratori project
round trips, with the remaining scientific/platform/human qualification explicit.
