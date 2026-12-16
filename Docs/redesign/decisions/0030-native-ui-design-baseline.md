# Decision 0030 — The HTML workbench is the native UI baseline

Date: 2026-12-02 (Europe/Madrid).

The user requires the native view to follow the approved HTML workbench, retaining
the enhanced frequency selector and explicit auto/manual legend behaviour. Native
execution is a data/command adapter, not permission to introduce another design.

## Shared presentation

Menus, accessible context menus, and the Model/Results command ribbons are shared with the design
workbench (`workbench-chrome.tsx`, `workbench-menus.ts`, `context-menu.tsx`). Both use the same commands, order, labels,
icons, grouping and CSS. Native Calculate reuses the full output catalogue and
baseline sheet/section/inspector styles. Adapter capabilities determine which
outputs can execute; unavailable commands stay in their expected locations with
specific explanations. No synthetic result or pretend native implementation is
used to make an unavailable action appear functional.

The native Model uses the baseline selection filter, grouped command strip,
project categories, Properties/Source editor, worksheet, display toolbar and
navigation cube. Source placement, power and directivity have their expected
tabs. Materials opens the Library / In use / Custom browser with real native
material editing, cloning and assignment. Display-only hiding, material/group
colours, shading and Choose behind do not change acoustic inclusion. Geometry
remains protected. Source/receiver numeric position edits retain the existing
native commands. The native mesh uses the shared reserved-space section toolbar,
including all nine axis/diagonal planes; clipping affects display and picking,
never the frozen calculation geometry. The model stays mounted across workspaces
to preserve camera/projection state.

Calculate follows Outputs → Sources & receivers → Method settings → Frequencies →
Review & run, with the baseline contextual inspector and optional project
reference. Supported output checkboxes reach the existing native request IDs;
point responses, surface levels, or both pass current capability validation.
Source/receiver scope remains all active native objects; request-only subsets are
not connected. Activity/progress/logs/cancellation live in the separate Calculations
panel, rather than replacing the calculation-design workspace.

Results follows the baseline Single run / Compare / Report / inspection / export
ribbon, capture/scope controls, quantity tabs, frequency controls, canvas and right
inspector. Total SPL maps and point-receiver echograms are explicit. Unsupported
separate direct/decay/clarity maps do not become fabricated outputs; point-derived
parameters remain available under Echogram. The inspector explains the selected
quantity, frequency coverage, weighting, receiver scope and units. Manual legend
limits stay fixed across frequency, surface, run and workspace navigation until
Auto range is explicitly selected. The inset legend and figure fit the canvas.

All captured surfaces uses actual native triangles and values, with rebased
indices and retained dataset/receiver/cell identities. Common capture, geometry,
coordinate frame, quantity and band-definition/convention checks prevent mixing
incompatible data. No interpolation or resampling occurs. CSV retains per-cell
identities; SVG exports and native 3D PNG snapshots retain selected frequency,
units/weighting, legend bounds and recovered-exit caveats. Run history and the
captured-run breadcrumb stay synchronized.

## Binding gaps remain explicit

This establishes the presentation baseline; it does not claim complete native
feature parity. Native scenario management, geometry updates/creation, source and
receiver creation/import, saved selections/fitting editing, direct-field and
surface decay outputs, scalar/response comparison and report generation still
need their qualified adapters. Their baseline controls are unavailable with
explanations. Existing native edits, SPPS preparation/execution, actual results,
separate-copy saving and reopening remain authoritative Python operations.

The original HTML remains a design reference with synthetic/saved-path data; it
is not another product-layout option. New adapter bindings must fill these same
UI locations rather than introduce new native-only pages.

## Evidence and limits

See `gates/native-ui-baseline.json`, the browser comparison screenshots and
`native-ui-baseline-review.html` in Native workflow review. Reviews use actual
Elmia results and an isolated synthetic reference for presentation comparison.
The review does not submit a native calculation or apply input edits; temporary
selection changes are restored. Original captures and native result units remain
unchanged. Scientific convergence, measured agreement, full lifecycle/draft
recovery and installed-platform qualification remain open. No A07 state is
promoted by this UI change.
