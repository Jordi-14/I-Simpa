# Compact information review — 2026-11-29

The user requested a modern, familiar workbench with less repeated text.
[Decision 0014](../decisions/0014-compact-workbench-information.md) records the
implemented hierarchy; the [reference review](../research/compact-workbench-references.md)
records AutoCAD, EASE 4.4/5 and Illustrator primary documentation and inspected
manual figures. The three-workspace shell is retained.

The initial unselected Calculate sheet contains 1,003 visible characters versus
2,649 previously. Output/method selection, units and planned/unavailable state
remain controls; repeated introduction and availability prose leaves the list.
Properties, Sources, Materials, Room Properties, project/CAD dialogs and Results
follow the same hierarchy. Help and named disclosures retain secondary detail.
Native projection/omission, storage conflict and enclosure consequences remain
visible. Explicit Details opens the calculation inspector; selection respects a
closed panel.

## Current supporting evidence

The sibling prototype `web-prototype-v2/qa/verification.json` records the exact
standalone/source hashes and distinguishes this revision from older evidence.

- 26 new interaction/layout checks: keyboard Help and focus return, outside
  dismissal, owning-window bounds, explicit Details versus selection, unavailable
  methods, narrow/laptop controls, inspectors and visible metadata paths.
- 281 existing UI regressions, seeded independently and run sequentially:
  surface selection/editing, source authoring/imports/drafts, polygon receivers,
  interpolation/manual room estimates, Calculate docking/method choices, linked
  scalar/3D results, detached windows, navigation and project/CAD/native workflows.
- 14 production standalone checks with networking disabled: compact UI/Help,
  project import/recovery/export, frozen maps/comparison and protected native
  archive projection. No development hooks were available.
- TypeScript and the single-file build pass; 1,657 modules are bundled.
- 991 planning consistency checks pass; task and qualification states are unchanged.

Total current browser checks: **321**. Earlier contract/science/platform records
are historical evidence, not silently claimed as rerun for this presentation pass.
Representative-user usability, physical devices, installed platforms and native
scientific qualification remain separate.

Visual inspection includes the before/after Calculate captures, compact source
inspector, mapping Results at laptop size and the offline Recent projects dialog.
The optional walkthrough retains explanatory prose because it is explicitly
invoked. Ordinary work does not automatically open it or supplemental help.
