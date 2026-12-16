# Decision 0022 — Command placement and contextual tools

Date: 2026-11-30. Status: implemented browser direction; A07 remains pending.

The fitting-zone toolbar shortcut exposed inconsistent creation discovery. Use
scope first, task second, frequency third. A shortcut may duplicate a command but
must never be the only route for a comparable object type. One Model / Calculate /
Results frontend remains; no alternative layout or quality preset is introduced.

| Surface | Responsibility |
| --- | --- |
| File/Edit/View/Tools/Help | Project lifecycle, general editing, panel/view access and specialist commands |
| Model Create menu and toolbar shortcut | One shared inventory: source, point receiver, mapping surface, fitting zone, rectangular room, point receiver array, source line and source/model import |
| Tree + shortcuts | Same creation actions beside their object families; empty fitting-zone family stays discoverable |
| Model command bar | Create, select/filter, move/rotate/copy/measure, Project data, Check model and Undo/Redo |
| Project data | Materials, room properties, scenarios, geometry revisions and original imports; established File lifecycle paths remain available |
| Viewport toolbar | Named views, fit/split/navigation, Choose Behind, color/style and Display |
| Display menu | Hide/isolate/show, selected-face normals and source aiming guides; checkbox states exposed; empty-selection operations disabled |
| Selection Properties | Coordinates, materials and contextual specialist edits such as Reverse normals and Edit fitting zone |
| Selection worksheet | Bulk edits of the selection, independent open/close state |
| Calculate | Output/scope/method/frequency/review setup, scoped details/reference and run action |
| Results | Single run, Compare values, Compare responses, reports and context-relevant exports/inspectors |
| Global Calculations | Persistent execution activity/history, not editable setup |

## Findings resolved

- Creation was split between toolbar and tree-only entries: one shared catalog now
  drives both menu and toolbar; tree shortcuts dispatch the same action IDs.
- Fitting zones vanished when empty: category and creation shortcut remain visible.
- Generic Array implied arbitrary object duplication: creation is named Point
  receiver array; removed from transformation buttons. Source line stays distinct.
- Model editing, libraries and room information were interleaved: project data has
  a labelled menu; selection transforms remain together.
- Fit/split and selection visibility were separated from viewport controls: moved
  to the viewport toolbar / Display menu.
- Expert normal/aim controls crowded the view bar: scoped Display menu, with
  Reverse normals remaining in selected-surface Properties.
- Plan receiver / mapping surface naming differed between entry and editor:
  consistent Mapping surface creation labels.
- Compare runs changed meaning depending on the current plot: Compare values
  always opens scalar comparison; Compare responses opens energy overlays.
- Response/advanced views showed unrelated disabled scalar export tools: hidden
  there; View menu excludes incompatible scalar inspector/panel actions.
- Calculate/Results View menus offered commands for hidden Model viewports:
  those model-only entries are now scoped to Model.
- Laptop viewport controls clipped horizontally: toolbar wraps and reserves its
  height above the canvas. Long captured-run context cannot cover activity access.

## Review evidence and limits

See the current prototype qa/verification.json for build hashes and exact fresh
versus carried checks. Review covers command inventories, actual pointer and
keyboard paths, all creation editor families/tree shortcuts, desktop/laptop
layout, calculation and result scope, source workflows, project/CAD lifecycle and
production offline behavior. The established Source editor, Material browser,
Room Properties, request details and captured result details keep distinct roles;
they share project state rather than maintaining competing copies.

This review resolves the enumerated placement findings. It is not proof that no
usability issue can remain. Representative-user comparison, physical inputs,
contrast/text scaling, remaining legacy design routes and native/platform
qualification still retain their A07/later-gate requirements.

Final evidence: 104 fresh checks (29 hierarchy/layout/empty-state, 38 source,
23 lifecycle/CAD and 14 production offline), TypeScript and the 1,675-module
standalone build passed. Exact hashes and carried evidence are in the manifest.
Empty-group visibility is disabled; empty Results hides exports and disables
reports until a run or retained report definition exists. Locked selection
transforms are disabled. The checks include compact 1024×768 and ordinary
1280×800 / 1512×982 layouts.

## User clarification WR-04 — selection consistency

The user reported that clicking a second plane accumulated selection unexpectedly.
Plain clicks must replace; Command/Ctrl-click explicitly adds/removes. One shared
selection-gesture helper now covers model viewports, Project structure, named
selection sets and Choose behind. The obstructed-object picker carries the initial
modifier intent. Framed selection retains explicit modifier addition and Shift
removal. Neither selection nor these presentation changes edit acoustic inputs.
This supersedes previous AutoCAD-style cumulative viewport-click behavior.
