# Native scenarios, linked inspection, comparisons and reports

Date: 2026-12-03 (Europe/Madrid). Implements the user-approved phase under
[Decision 0041](0041-native-comparison-rules.md). This is a working native
integration in the reviewed React workbench, with real SPPS data. Production,
scientific and platform acceptance remain separate.

## Authority and persistence

One Python study owns independent scenario documents and one undo history.
Duplicate the active scenario; retain object UUID lineage, qualify every reference
by scenario, and preserve independent geometry/material/source/receiver/settings
inputs. Switching scenarios does not copy their new edits into another case.
Undoing an edit from another scenario activates its owner. Unapplied editor drafts
still use the existing Save/Discard/Keep editing guard.

`.isimpa` schema 1 negotiates the required `native-study-v1` feature. A versioned
study catalog records scenarios, active case, comparisons and report definitions;
logical member maps reference the existing content-addressed asset store. It
retains originals and unknown optional data. All captured runs belong to the study,
with their original scenario/run identities and frozen inputs. Failed, cancelled
and interrupted runs retain logs; a portable snapshot of an unfinished run is
explicitly interrupted and does not start a process on open. Recovery checkpoints
use the same complete study bundle. Checked legacy export refuses a multi-case
study or saved definitions instead of dropping them.

## Captured inspection

Click an actual patch in Plan/XY or 3D mapping to inspect its captured receiving
surface, group, patch identity, centroid in native-world metres, complete captured
band spectrum and raw values. Display triangulation does not invent a finer
measurement. Source markers use names, positions and directions in the frozen run
configuration; current Model edits do not move historical markers.

## One comparison policy

Python `comparison.query` serves the workspace, CSV, report figures and metrics.
Choose any two retained runs, including two runs from one scenario. The two maps
share captured group selection, actual common bands, spatial extent and a colour
scale when measurement bases permit it. Manual limits remain manual. Difference
maps are signed **B − A**, with an independent symmetric scale. Compatible native
cells match receiver lineage, measurement support and geometry; missing/zero-energy
level ratios remain unavailable and contribute to explicit exclusion counts.

Source/material/room changes are alternatives, not blanket hash-equality failures.
Quantity, calibration/reference, weighting, summation, propagation component,
band definitions, receiver support and timing remain meaningful checks. Different
recorded durations use a common integration window only when retained native time
records support its exact reconstruction. No hidden simulation or interpolation
fills missing observations or time. Renamed groups follow matched receiver
membership. Cross-project alignment and changed-support conversion are unavailable
until explicitly qualified.

Receiver comparisons preserve native timing and independently assess EDT, T20,
T30, C50, C80 and integrated SPL. Unsupported fits retain their reason. Different
native bin widths use separate bin-energy charts; normalized Schroeder decay may
be overlaid. Peak-relative inspection does not normalize the reported absolute
metrics. The interface and report distinguish contextual inspection from a
supported automatic numerical delta.

Changed-input summaries compare the frozen material coefficients/assignments,
sources, point/mapping receivers, environment, room identity and numerical settings.
Several changes are listed together; no causal claim or invented uncertainty is
attached to one particular edit.

## Reports and demonstration

Save a named comparison. Build a report from selected maps and/or a point-response
section, with notes, optional changed inputs and patch values. HTML contains inline
figures/styles, captured calculation details, coverage, reasons and provenance;
Print/PDF works offline. Save retains the definition and checksummed rendered HTML.
Reopening exports the exact saved report bytes rather than silently regenerating
an old report under new code.

The [workflow guide](../native-studies.md) and
[gate record](../gates/native-studies.json) identify actual tests and screenshots.
The agent demonstrated Laboratori with Baseline versus an independently edited
60% absorbing roof case: 45 changed assignments, two fresh 1 kHz/3 s SPPS runs,
linked 2D/3D inspection, shared stalls maps, difference/response views, report,
PDF and full `.isimpa` reopen. These deliberately short 15,000-particle/source runs
show integration; their noisy patch differences are not a convergence study or
proof of acoustic performance.

SPPS propagation and covering-grid receiver estimation are unchanged. Decision
0037's polygon-aware estimator, other engines/quantities, cross-project conversion,
full legacy catalog, representative-user A07, desktop A06 and scientific/platform
qualification remain open. No production package state is promoted by this phase.
