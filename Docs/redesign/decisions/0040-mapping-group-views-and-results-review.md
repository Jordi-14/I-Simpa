# Multiple mapping groups and Results view consistency

Implemented 2026-12-02 (Europe/Madrid). Scope: display/query controls in the
reviewed native web frontend and the retained HTML design lab. Native project
inputs, SPPS, recorded values and receiver estimators are unchanged.

## Decision

Replace the single mapping-group selector with a compact checkbox dropdown.
Selecting PLATEA_FRONT and PLATEA_REAR shows the stalls together; Only beside
BALCONY isolates that group. The dropdown stays open while changing checkboxes,
with All/Clear actions, captured-surface counts, search for long group lists,
keyboard operation, outside-click closing and Escape returning focus. It is a
viewport-bounded portal, so narrow toolbars and docked panels cannot clip it.
The collapsed label shows one group name, a count, All groups or No groups.

This is a display union of captured surfaces. No values are summed or averaged
between levels. A receiver keeps its original XYZ, dataset/run/sample identities,
quantity, bands and raw values. Group choices come from the captured run, not the
current Model hierarchy; unknown group membership has an explicit Ungrouped row.
No floors are inferred from elevation, which is ambiguous for raked seating.

The native Mapping surface list includes only receivers in the selected groups.
All visible surfaces is distinct from an individual receiver. An empty group
selection displays an empty view, zero visible counts and a Show all groups
recovery action. It never silently means all. Exports and spectrum inspection are
disabled until there is a visible dataset; stale values/geometry are cleared.

Frequency and manual legend limits survive group changes. Auto range continues
to follow the displayed values only when already in Auto mode. Native group
choices are retained per run during the session, including while visiting point
responses. Point-receiver choices also survive a map/echogram round trip. These
are frontend view preferences, not another native calculation or a project edit.
No persistence across a full application reload is claimed here.

## Related UI findings resolved

- The old output switch cleared the mapping-group filter. It now restores the
  run's chosen groups and the last receiver for each output domain.
- Empty filtering could leave stale sample counts and enabled exports. Empty
  selection, catalogue loading and value loading now have distinct behavior.
- Native CSVs, figures, hover labels and value tables lacked group context.
  CSVs include group identities, SVG metadata includes the selected/displayed
  groups and legend/frequency state, and mapping tables show surface/group/patch.
- Run selectors and Results history showed oldest work first with little useful
  identification. They now show newest first, retaining original run numbers and
  source counts; history includes captured band counts.
- At narrow widths, closing Result details left a reserved empty column. The map
  now reclaims that width. The filter menu remains usable at 1600/1280/1024 px.
- Calculate's navigation and details could describe Outputs while Method settings
  was visible. Scroll tracking now updates section context, restores the chosen
  section on return and removes the redundant scroll offset.
- The 3D legend overlapped the viewport navigation hint. It now leaves that
  footer clear.
- Rapid filter changes could keep querying discarded surface selections. Stale
  requests now stop between datasets; their results cannot replace the current
  selection. This is query cancellation, not result resampling or new caching.

The design lab uses the same filter and union semantics, preserving old single-
area query interpretation. Its synthetic results remain synthetic. Full native
Compare/report integration, scientific/platform qualification, large-data
performance qualification and A07/A06 remain separate planned work.

## References and evidence

The interaction follows established grouped-view/isolation patterns:

- [ODEON grouped grid surfaces](https://odeon.dk/product/whatsnew/previous-versions/odeon-14-features/)
  explicitly covers separate floors and balconies, with view-scoped statistics.
- [EASE 5 selection sets, §11.6](https://www.afmg.eu/sites/default/files/2025-05/EASE_5-TE_UsersGuide.pdf#page=124)
  supports combined selection sets.
- [AutoCAD layer isolation](https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-LT-MAC/files/GUID-E24B9866-9538-43BF-A3DF-AA7E2341C624.htm)
  supplies the familiar isolate-selected-groups interaction.

Evidence: [mapping-group-views.json](../gates/mapping-group-views.json) and
`web-prototype-v2/qa/result-groups-browser.mjs`,
`result-groups-demo-browser.mjs`, `result-group-contracts.mjs`. Review covered
Model, Calculate and Results, real captured Laboratori maps, three window widths,
multiple/empty/ungrouped selection, filtered exports, old-query compatibility and
retained sample heights/values. A local read-only proxy prevented project edits,
job submission or cancellation during browser review. Existing user jobs continued.

A final loading review found another existing race: opening Results before jobs
arrived could leave the workspace empty, and a selected running job did not
refresh when it completed. Selection now follows late-arriving history without
stealing an explicit choice, and the catalogue refreshes when the selected job's
result availability changes. A pending selected run is labelled awaiting results;
it cannot impersonate a completed run in the selector. A display-only component
fixture exercises both transitions using actual captured native values.

## Next interface candidates

The next useful Results interaction is direct cell inspection in 3D, linked to
its receiver/group, band values and table row. Native maps would also benefit
from source markers, but those must use captured source poses rather than current
Model positions; the current result geometry contract does not expose a source
pose overlay. These are recorded follow-ups, not represented by invented markers
or additional controls that have no native data binding. Native Compare/report
bindings remain the existing planned integration work.

The selected run is also synchronized with the workspace capture header. Failed,
cancelled and interrupted jobs without usable results show their actual terminal
state rather than promising that results will eventually appear. The loading
fixture checks the failure transition as well as late history and completion.
