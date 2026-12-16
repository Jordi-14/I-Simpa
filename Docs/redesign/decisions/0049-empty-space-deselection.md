# 0049 — Plain background clicks clear selection; navigation does not

Date: 2026-12-06 (Europe/Madrid).
Status: fixed and verified in the local preview.

The native viewport handled object hits but ignored an empty hit list. A plain
left click on empty viewport space now sends an empty replacement selection,
restoring the default project/room overview. Command/Ctrl or Shift clicks on
empty space preserve the selection. Right/middle buttons do not invoke primary
selection, and navigation drags are excluded before placement/marquee handling.
This also prevents Space-drag panning from changing a selection on release.

Verification reproduces the old failure, then exercises single/multiple selection
clearing, return of the overview, modified clicks, stationary right-click,
actual Space-drag panning, right-drag orbit and middle-click. Geometry, inputs,
run data and dirty state stay unchanged.

Handoff verification also exposed UUID-ordered recovery of newly created runs.
Recovery now appends native runs in capture-time order, preserving the existing
archive's run prefix. Missing timestamps use a stable fallback. All five user
runs and their original order, the unsaved state, scenario, geometry, inputs and
selection are verified against the pre-update snapshot.

Evidence: `web-prototype-v2/qa/empty-selection/` and
[the verification gate](../gates/empty-space-selection.json). Full human,
scientific and installed-host acceptance remains separate.
