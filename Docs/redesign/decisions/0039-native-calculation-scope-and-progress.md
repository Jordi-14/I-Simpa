# Native calculation selection, progress and layout

Implemented 2026-12-02 (Europe/Madrid). Extends Decision 0038's bounded native
workflow in response to the source-selection/progress review; no release or
scientific qualification is promoted.

## Run meaning and selection

Multiple selected SPPS sources contribute to **one combined energy run**. This
is not an automatic run per source or a phase-coherent interference calculation.
Each source keeps its power, position, directivity and delay. CPU scheduling is
separate from that acoustic meaning. Source-specific responses require separate
runs with different source selections. Existing result metadata identifies
`incoherent_sum`; combined-source room parameters retain their explanatory warning.

Sources & receivers now has actual request selection: enabled source/point/
mapping checkboxes, search, include/exclude matches and selected/available counts.
Model activation remains a separate global property. Excluding a receiver does
not delete physical geometry or change the enclosure. Empty/invalid selections
block Run with a specific explanation, including each output's receiver domain.

Python validates IDs against currently Model-active objects, preserves calculation
selection as undoable native extension data, and exports only selected objects
into frozen engine inputs. It records only domains needed by selected outputs.
The run request, effective output scopes, native config, entity map and result
catalogue must agree. Capability/preflight queries use the selected source assets
and bands; an excluded source cannot unnecessarily restrict another source's bands.
New active objects default to included. Existing exclusions persist through modern
save/reopen and recovery without changing Model activation or old captures.

The wire adds typed optional `CalculationScope` to snapshots, method configuration
and capability queries, under exact development schema-SHA negotiation. `.isimpa`
files with selection data declare `calculation-scope-v1`. A legacy export with
calculation-only exclusions is refused because the stock app cannot preserve that
run-selection meaning. Exporting all Model-active actors remains the core profile.

## Progress and ordering

The active calculation has a visible progress bar in the workspace bar and in
Calculate above the section navigation. Input/mesh preparation is indeterminate;
running percentages come from SPPS, never a timer. Preparation cannot display a
previous run's Complete label. Queued work has a count and remains distinguishable
from the executing run. Opening Calculations shows active work first, queued work
next, and newest completed runs before older history, retaining original run numbers.

Service recovery can restore a verified prepared **never-started** queued snapshot
under its existing run ID. It requires queued on-disk state, no process/runner
receipt and no expected output already present. Existing runners are attached
before queued work is submitted, and the supervisor keeps serial execution.
Partially started or unverified work is not silently relaunched. Inputs and runtime
hashes still pass the existing frozen-snapshot validation.

## Presentation and checks

Method labels/inputs use bounded grid columns, wrapping names and normal spacing;
source/receiver rows and counts fit the available panel width. Shared inline-size
containment and auto margins require an explicit width for the native flex sheet's
content; otherwise the section can collapse. Method controls are checked at
1600, 1280 and 1024 px. Singular output/band/receiver labels and modern `.isimpa`
Open feedback are corrected.

Evidence is in `../gates/native-calculation-scope.json`, the new
`test_calculation_scope.py` native tests and
`web-prototype-v2/qa/native-calculation-scope-browser.mjs`. Actual short SPPS runs
cover one/two sources, point subsets, surface-only recording, preserved Model
activation, modern persistence, source-specific capability bands and queued
restart recovery. Existing propagation and receiver estimators are unchanged.

The live update also exposed a macOS framework-launcher transition: an initial
`python3` command may become a different Python.app executable path. Reconnection
now preserves the durable receipt by checking the runner PID/nonce, immutable
captured script and exact request, plus its independently observed native child.
It does not accept a matching executable basename. The existing runner/native
PIDs and all nine Laboratori run requests survived the update unchanged.
