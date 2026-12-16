# Decision 0017: Section controls above the canvas

Date: 2026-11-30 (Europe/Madrid).
Status: browser presentation refinement under A02. The user approved the compact
section-toolbar proposal after finding that the floating card obscured the model.

This refines the control placement in
[Decision 0016](0016-model-section-views.md). Its clipping, selection, shared-state,
geometry and qualification boundaries remain in force.

## Layout and controls

Replace the floating card with a compact horizontal toolbar immediately above
the 3D canvas. It reserves a small strip of layout height instead of covering the
room being inspected. The controls provide axis, numeric position in metres,
slider, kept-side flip, plane visibility, section On/Off, Help and Close.
Supplemental explanations stay behind Help. Narrow viewports wrap the controls
into two short rows with no horizontal content overflow.

Off shows the whole model while leaving the toolbar and chosen position
available. On resumes that same section. Close hides the toolbar without
disabling an active section; the existing active badge and whole-model recovery
action remain reachable. These actions retain their distinct meanings.

Each viewport owns its toolbar visibility. Split and detached Model viewports
continue to share the section settings, and the toolbar travels with its viewport.
Selecting another object must not reopen a closed toolbar or reset its values.

## Viewport integration

An outer `.model-viewport` flex column contains the toolbar and inner `.viewport`.
The renderer host, cube, labels, selection picker and other canvas overlays remain
inside the inner viewport. SceneEngine measures that remaining canvas area, so
rendering, pointer coordinates and projection aspect account for the toolbar's
height, including when it wraps or the window changes size.

The toolbar leaves the model unobstructed during ordinary adjustment. Help may
appear on demand above the canvas; it must remain readable rather than being
clipped to the toolbar row. A model-image export still captures the renderer and
its active-section stamp, without including the toolbar controls.

## Scope and evidence

This changes presentation and layout only. The existing section mathematics,
clipped rendering and picking, whole-model recovery, geometry, materials, volume,
calculation inputs and captured results retain their meanings. It does not add a
cap or a project-edit Undo entry.

The sibling prototype's `qa/verification.json` records the actual build and checks.
No task, beta, A07, native, scientific or platform gate is promoted by this layout
refinement. Normals, repairs and fitting-zone editors remain separate work.

Current verification: TypeScript and the 1,660-module standalone build pass.
Twenty-nine section/rendering/layout checks, 15 production offline checks and
16 detached-window regressions pass (60 current browser checks). Layout checks
verify toolbar bounds above the canvas, unchanged camera pose, renderer continuity,
correct picking after ResizeObserver settles, focus return and narrow wrapping.
Planning consistency passes 994 checks; task and qualification states are retained.
