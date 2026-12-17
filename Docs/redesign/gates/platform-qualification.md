# Required desktop platform qualification

Updated 17 December 2026. All four lanes retain their full acceptance criteria.
Recorded automated passes are tied to the source revisions below.

| Required lane | Recorded environment and source | Observed automated evidence | Remaining lane acceptance |
| --- | --- | --- | --- |
| Windows | Windows Server 2022 x86_64, Qt WebEngine, `bc72910` | Seven native UI checks, self-contained fresh TetGen/SPPS and exact save/reopen | Later candidate revision, physical devices/displays and clean-machine/product acceptance |
| macOS Intel | macOS 26 x86_64, AppKit/WKWebView, candidate `ab3f31e` | 383 local backend tests, 12 native window checks, packaged theatre values and recovery | Clean installation, distribution signing/notarization, accessibility and representative-user/device/display acceptance |
| macOS Apple Silicon | Native arm64 macOS 26, AppKit/WKWebView, `bc72910` | Twelve native window checks, packaged fresh TetGen/SPPS and exact save/reopen | Later candidate revision, physical devices/displays and clean-machine/product acceptance |
| Linux | Ubuntu 24.04 x86_64, Qt WebEngine under Xvfb, `bc72910` | Seven native UI checks, packaged fresh TetGen/SPPS and exact save/reopen | Later candidate revision, physical graphics/devices/displays and clean-machine/product acceptance |

Windows/Linux automation used software graphics. Intel/Apple Silicon backend
and native engine checks retain their own recorded scope. The native Intel
window walkthrough used one built-in Retina display with simulated offscreen
recovery. Physical monitor unplug/replug remains open.

The [shared-host record](everyday-beta-20261217.json) and
[local candidate record](dependable-beta-20261217.json) preserve source, job,
package and result identities. Routine checks now run locally under the owner's
Actions budget. The workflow entry points remain disabled/manual-only.
[Verification policy](../decisions/0064-local-verification-and-actions-budget.md)

## Evidence required per lane

- Record OS/version, hardware/architecture, graphics environment, package revision,
  host/webview version, Python runtime and native dependency/engine identities.
- Cold install, offline launch and clean shutdown without a developer checkout
  or separately installed development toolchain. Record platform signing and
  installer behavior; macOS packaging must document signing/notarization status.
- Open representative old projects and preserve unknown extension data; exercise
  bulk material edits, undo/redo, acoustic objects and industrial fitting zones.
- Direct DXF import and revised-DXF update with units, transforms, diagnostics,
  correspondence/conflict review and acoustic-data preservation.
- Real calculation and valid outputs, responsive UI, cancellation, failure and
  restart; demonstrate frozen-input isolation and relevant engine/mesher support.
- Linked maps/plots/tables, exact numerical export, compatible comparison and
  report workflows at the beta where each becomes available.
- Safe save/reopen, interruption recovery, relocation, Unicode/spaced paths,
  platform path separators and case behavior; interchange the same study across
  the supported platforms without changing scientific meaning.
- Native file dialogs, keyboard/focus, text scaling/high-DPI, monitor changes,
  representative large-model rendering/picking and resource cleanup.
- Python extension API and supported legacy workflow parity. Numerical checks
  compare effective inputs and validated outputs, with appropriate stochastic
  tolerances; do not require byte-identical stochastic runs across platforms.

## Gate boundaries

A07 defines minimum OS/version, architecture, Linux distribution/package and
hardware test targets without dropping a required lane. A06 records a viable
host, renderer, transport and dependency/packaging strategy for each lane with
foundation smoke evidence. Each beta repeats its affected platform checks and
records failures or unavailable environments honestly. B6-01 through B6-04
complete performance, accessibility, compatibility and packaging qualification
on all lanes; B6-05 and R02 require linked release evidence for all four.

Record pass/fail/not-run per check, command/manual procedure, package/commit,
logs/artifacts, limitations and owner. A not-run required check prevents claiming
that lane qualified; continue other unblocked work. No platform pass is inferred
from framework support claims or success on a different CPU/OS.

## Development iteration and compatibility

Decision 0003 makes the browser the ordinary frontend development/review loop.
Project-lifecycle screens follow existing-study workbench design and can also be
prototyped on the web. This ordering removes repeated desktop compilation from
UI iteration, not the installed/offline checks above. Headless/read-only legacy
fixtures and bounded service/engine experiments can resolve relevant risks early.
A06, B6 and R02 still require their actual native-platform evidence.

Apply [COMP-01 through COMP-12](legacy-compatibility.md) to the relevant lane,
including old archive reads, safe upgraded copies, historical results and the
three extension-compatibility lanes. An unavailable test environment remains
not run; success in a browser cannot substitute for those checks.
