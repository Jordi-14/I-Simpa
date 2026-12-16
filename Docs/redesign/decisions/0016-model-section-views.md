# Decision 0016: Model section views

Date: 2026-11-30 (Europe/Madrid).
Status: implemented in the browser prototype as a bounded part of A02's remaining
Model feature coverage. Native integration, broader Model editors and design
acceptance retain their existing qualification states.

The user accepted the recommended next task: section/clipping controls for
inspecting and selecting inside complex imported rooms. Retain the existing
Model | Calculate | Results shell and navigation controls.

## View controls and meaning

Model supports one axis-aligned section plane at a time. Choose world X, Y or Z,
set its position in metres with the numeric field or slider, and use Flip side
to keep coordinates at or below the plane (≤), or at or above it (≥). Position
is bounded by the current model's coordinate range. Invalid numeric entries
leave the previous section intact and show an inline correction message.

An optional plane helper shows the plane's location. Blue intersection lines
mark where the visual cut crosses model surfaces. These are display annotations,
not new boundary edges or acoustic objects. Existing enclosure diagnostics still
describe the original geometry.

The cut has no physical cap. It does not add or remove a surface, open a volume,
change material assignments or source/receiver inputs, invalidate a captured run,
or alter calculation geometry. It changes presentation only and does not create
a project-edit Undo entry.

Closing the section controls hides their panel while the section remains active.
An active-section badge continues to show the axis, retained side and position;
Show whole model turns clipping off. This provides a visible recovery action
even when the controls are closed.

## Inspection and selection

Ray hits, hover, Choose behind, selection highlights and selection-box bounds
respect the retained fragments. Faces removed by the cut must not remain
selectable through their original triangles. Concave surfaces use their
triangulated fragments for the display intersection; the mathematical helper's
single-polygon clipping operation is bounded to convex polygons/triangles.

Source and point-receiver symbols are hidden when their centres lie outside the
retained half-space. Their stored definitions and inclusion in a calculation do
not change. Sectioning is distinct from the Model Hide and Disable commands.
Camera orbit, pan, zoom, perspective/orthographic projection and cube navigation
remain available without changing the plane's world coordinates.

## Split, detached and other views

Model's section settings are shared by its split and detached viewports. Each
viewport controls whether its section-controls panel is open, so closing one
panel does not force controls open elsewhere or silently remove the shared cut.
The detached viewport continues to use its live renderer and the same section
state. Results and the CAD import/update preview retain their own independent
views and do not inherit Model's presentation cut.

Opening a different Study, or changing the model's coordinate extents, resets
sectioning to disabled. A plane left at another project's coordinates must not
make a newly opened or revised model appear missing. The default is a disabled
Z plane at the current model's height midpoint, retaining the lower side, with
the plane helper hidden.

Save model image exports the live primary Model renderer, including when it is
detached. An active section is stamped into the PNG so a cutaway cannot be
mistaken for the complete model in an exported image. This does not change the
separate result-figure export workflow.

## Scope and evidence

This implements section/clipping inspection only. Normal visualization, topology
repairs, fitting-zone editors and the other outstanding Model workflows remain
separate work. No task, beta, A07, native, scientific or platform gate is promoted.

Locating a real boundary opening restores the whole model before framing the
issue, so a visual section cannot conceal required enclosure diagnostics.

The sibling prototype's `qa/section-contracts-results.json`, browser workflow
records and `qa/verification.json` identify the actual checks, build and standalone
artifact. These are supporting browser-design evidence, not native geometry or
acoustic qualification.

Verification: TypeScript and the 1,660-module single-file build pass. Fourteen
analytical clipping checks, 25 new browser section checks, 66 default-mode
selection/navigation/window/3D-results regressions and nine production offline
checks pass (114 current checks). The shader pixel check verifies rendered removal;
Study equality and enclosure checks verify view-only isolation. Geometry buffers
are reused during plane movement. The planning validator passes 993 consistency
checks with all task/qualification states retained.
