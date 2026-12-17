# Shared workbench desktop hosts

Updated 17 December 2026. macOS uses AppKit/WKWebView with Intel and native Apple
Silicon packages. Windows and Linux use Qt WebEngine. All hosts use the canonical
React/TypeScript/Three.js frontend and Python authority. The original engines,
geometry libraries and dependency identities travel with each package.
[Current scope and evidence](../current-status.md)

## Run the recorded local candidate

The latest recorded Intel candidate is **20261217.10** from application commit
`ab3f31e073fe0ac4f5674c38a9ed637a0a3fe548`. On the original development machine its
build output is `build/dependable-beta-candidate-10/I-Simpa Beta Candidate.app`.
A clean checkout builds its own bundle using the
[reproducible recipe](../reproducible-build.md). Generated app paths identify
local outputs; the [qualification record](../gates/dependable-beta-20261217.json)
contains their exact identities.

Quit an older preview before opening a different candidate. The qualified local
Intel host is macOS 26 with native x86_64 engines. The local signature is ad-hoc.
Developer-ID distribution, notarization and clean-machine installation remain
acceptance work. The bundle contains its own Python, engines and input resources.

## Files and recovery

File → Open accepts `.isimpa` and legacy `.proj`. Finder document events use the
same guarded route. Legacy originals require a separate `.isimpa` save. Native
Save As chooses a destination and Save updates that study atomically. Recent
files retain actual paths. External-change and moved-file checks protect newer
saved versions. Applied commands and runs are checkpointed in the host workspace.
The default macOS workspace is under
`~/Library/Application Support/I-Simpa Alpha/session`.

Modern `.isimpa` files preserve scenarios, captures, comparison/report definitions,
assets and required feature identities. Air/solid roles use
`air-region-roles-v1`. Legacy export checks whether its core-input profile can
retain the requested study semantics.

Closing offers Save/Don't Save/Cancel for modified inputs and an explicit choice
for active work. A lost host or backend can recover its checkpoint and captured
run state. The local fault test verifies unsaved input recovery, saved-file
protection, cancellation of a continuing captured process and a successful new
calculation. [Local beta evidence](../gates/dependable-beta-20261217.json)

## Input and panels

View → Navigation device selects Automatic, Trackpad or Mouse. Automatic pans
precise scrolling and zooms discrete mouse wheels. Pinch zooms, Shift-scroll or
Space pans, and right-drag orbits. Device overrides cover personal preferences,
including a Magic Mouse. The browser design demo retains trackpad controls.

Panels detach into native windows and close back into the workbench. Restore
panel layout recovers misplaced windows. The renderer follows the canvas's
current document. After minimizing the main window, click the detached viewport
to focus it and change its view. Native tests verify Front-to-Top redraw with
the child visible, plus offscreen recovery and panel restoration after restart.
Physical unplug/replug and device feel remain part of the
[acceptance walkthrough](../acceptance/local-beta-20261217.md).

## Mapping and air domains

New receiving polygons use `spps-polygon-area-v1`. Properties → Edit receiving
polygon exposes SPPS sampling for an explicit upgrade of an older definition.
Captures retain their estimator. A new run freezes the revised definition.
Classical theory retains its method-specific estimator.

Detected Spaces describe enclosed air. Nested solid components are excluded
from its volume, with an explicit air/solid role for ambiguous boundaries.
Internal sheets retain their exposed sides. Check model locates geometry,
assignment and placement findings. [Air-region decision](../decisions/0065-dependable-air-regions-and-local-beta.md)

## Build and qualification

Use the [canonical build recipe](../reproducible-build.md). Optional portable
hosts use the separate `requirements/desktop-qt.txt` lock. macOS development can
set `ISIMPA_DESKTOP_FRONTEND` to a built HTML artifact. Native QA builds use the
compile-time `DESKTOP_QA` flag and an isolated request directory.

Windows Server 2022, Ubuntu 24.04 and native Apple Silicon macOS 26 passed their
recorded package/window/calculation checks at application commit `bc72910`.
The later candidate `ab3f31e` has the recorded local Intel evidence. Those
revisions keep their own platform scope. Current-revision physical devices,
multiple displays, accessibility and clean installation remain open.
[Platform matrix](../gates/platform-qualification.md)

Routine verification is local. Hosted workflow entries remain disabled and have
manual-only triggers. [Actions policy](../decisions/0064-local-verification-and-actions-budget.md)
