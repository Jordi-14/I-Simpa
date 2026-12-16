# Decision 0012: Full UI review and expanded-scope design readiness

Date: 2026-11-29 (Europe/Madrid).
Status: corrections implemented and remaining design work recorded from the
user-requested agent review. No representative-user or production gate passes.

Retain **Model | Calculate | Results**, with comparison inside Results. The
shell has suitable destinations; the frontend design is incomplete for the full
plan. The [full review](../reviews/2026-11-29-full-ui-review.md) records reproduced
defects, priorities and concrete future destinations. Its
[matrix](../reviews/full-ui-readiness.json) accounts for all 70 work packages,
35 legacy capability families and EP-01–32, including tasks whose responsibility
is evidence/integration rather than another user-facing panel.

## Interaction corrections

- Restore valid prototype inputs after reload independently of the project
  name. Open/reset replaces the whole record, including omitted optional fields;
  retain incoming extension data and atomic Undo.
- Preserve/export exact unreadable or future local-save bytes. Explain recovery
  and keep current edits session-only while the original is protected. This
  bounded guard does not implement native migration/recovery.
- Show environment, request/settings, bands, geometry, sampling, noise, source
  assets/spectra and material-definition changes. Exclude presentation-only
  colours, visibility and protection from acoustic-change claims.
- Enforce object locks for surface activation and every affected joined corner.
  A mixed invalid batch commits nothing.
- Share definition/correspondence checks across comparison views and CSV.
  Unverifiable approaches or changed captured cell footprints have unavailable
  differences with explanations. Keep absolute inspection reachable. Production
  typed estimator/calibration/coherence checks and CAD/sample correspondence
  remain required beyond these conservative preview guards.
- Select/name the actual captured spectrum-overlay run. Label the summary as
  an unweighted mean of pointwise differences, not an area/power SPL change.
- Reflow floating panels on resize. Menus own focus, arrows and Escape without
  clearing selection. Hidden viewports and focused interactive controls do not
  consume model navigation shortcuts.
- Inspect echogram only when captured; reject duplicate imported band IDs.

## Design work required by the complete plan

Continue the agreed browser project-opening/import/update/save/recovery work.
Fill fitting-zone/scene-bound receiver, sections/repair, material-library and
scenario gaps. Before freezing A04/S01/A07 frontend contracts, exercise concrete
signal/DSP/array, complex/invalid/directional response, STI, finite-path and
wave-resource cases within the existing workspaces. Backend unavailability can
remain explicit while input, error and inspection design becomes concrete.

Complete job failure/rerun/storage, response/reference comparison, parameter
studies and reports/portable packages. Preserve one query and one Python-owned
production project/command authority. The React fixture store and four-metric
union are not production scientific contracts. Avoid mandatory study-objective
wizards, competing UI presets or extra primary workspaces.

This supports A02 and identifies A07 work; it changes no task state, scientific
milestone, language boundary or release qualification. The verification manifest
records exact current checks/artifact hashes separately from carried history.
