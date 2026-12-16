# Decision 0007: Results follows the captured request

Date: 2026-11-28 (Europe/Madrid).
Status: implemented browser fix; user review pending.
Refines Decisions 0004 and 0006. Numerical engines remain unchanged.

## Reproduced failure

A Direct SPL + Total SPL run with all 27 bands, 66 mapping surfaces and no point
receivers opened a cramped Results view. At 1512 × 982, the 773 px work area
contained a 245 px probe and a 251 px completed-job card. The map was partly
covered. An arbitrary first grid sample was selected, an irrelevant Echogram tab
was visible, and Model's shared sidebar state could choose an acoustic editor
instead of result details. A prior point-receiver query could also survive into
this mapping-only run, leaving empty data or a reverberation legend on a level map.

## Single-run layout

The map is the primary spatial result. Opening a mapping run shows its overview;
no arbitrary grid sample is selected. Requested quantities are visible controls:
Direct SPL and Total SPL for the reported case, without unrequested RT/clarity
choices. Frequency controls contain only the captured bands, with previous/next
navigation and an explicit statement that each map displays one band. Calculating
all bands does not invent a broadband sum or render 27 simultaneous maps.

Receiver-domain controls appear only when both point and mapping data exist.
Mapping-group/surface filters derive from actual captured samples, not simply
from every enabled receiver object in the project. Map outlines likewise follow
the captured mapping set. Source markers follow the captured source request.

**Spectrum & values** explicitly opens inspection. Selecting another map sample
updates details and existing inspection without changing panel visibility. The
27-band spectrum remains available for the selected grid sample; a mapping-only
or level-only run does not show an inapplicable Echogram tab. Mapping and point
inspection have independent default open preferences: mapping closed, points
open. Explicitly detached inspection remains live. Comparison uses its existing
inline linked responses/table and does not duplicate that with a second docked
probe.

Completed-job activity does not automatically consume Results space. Inspect
results dismisses that docked activity view; the global Calculations action can
reopen it. Active jobs remain accessible during analysis. No job history is lost
by changing workspace visibility.

## Dataset and query transitions

A shared query normalizer is used by result opening, run selection and domain /
group / surface controls. It validates metric availability, captured frequency,
receiver domain, filter scope, selected sample and response view against the
chosen run. A mapping-only run cannot retain a point-receiver context. A metric
change resets stale legend units/ranges, while ordinary band changes retain the
chosen limits. Opening a new run resets filters and mapping selection. Selecting
a mapping cell does not change the dataset or calculation request.

Unavailable quantities or frequencies in another comparison run are shown as
unavailable and excluded from numerical differences/exports. They are not read
from unrequested synthetic fixture arrays. Switching metric while viewing a
difference retains a signed difference scale. Existing native numerical, result
integrity and scientific validation gates remain mandatory.

## Workspace-specific panels

Results owns independent **Result details** and optional **Run history** panel
identities, dock side and widths. It does not reuse Model's selected room,
material or source editor. The details panel shows a map overview until a sample
is selected, then its captured value/position, plus legend and dataset metadata.
Run history is available explicitly; a compact captured-run selector remains in
the main controls. Run labels count captured receiver data instead of all project
objects. Changes to Results layout leave Model and Calculate layout intact.
Intentionally floated/detached panels retain their role across workspaces.

Model command entry, Grid/Snap and geometry-selection controls do not occupy
Results. Narrow windows provide explicit history/details drawers; the central map
adapts to available height. CSV and SVG actions continue to export the selected
query with synthetic-data identification.

## Verification and remaining work

`qa/mapping-results.mjs` reproduces the reported run end to end, including stale
point/T20 context, zero point data, two requested quantities, all bands, surface
filtering, sample/plot/table agreement, CSV query identity, closed-panel stability,
Model editor restoration, point-receiver navigation and laptop/small layouts.
Navigation, comparison figure export and Calculate panel regressions accompany
this change. An offline standalone smoke check verifies the delivered artifact.

This remains a synthetic demonstration, not a native acoustic calculation. The
initial map was a labeled XY projection. [Decision 0008](0008-clipped-mapping-cells-and-3d.md) subsequently adds complete clipped cells and a linked read-only 3D renderer. Broadband
aggregation, complete native metric inventory, source-specific contributions,
qualified estimators and the remaining scientific/reporting work retain their
existing plan tasks and gates.
