# Decision 0008: Complete clipped mapping cells and linked 3D results

Date: 2026-11-28 (Europe/Madrid).
Status: browser implementation complete; user review pending.
Extends Decision 0007. No native solver qualification is implied.

## Problem

Centre-only inclusion discarded cells intersecting the receiver boundary when the
nominal grid centre lay outside. The old renderer then drew world-XY squares
clipped against a union of receiver polygons, which did not represent inclined
cell geometry and could bleed across another surface's footprint. SVG raster
seams were also visible. A plan projection alone hid the separate elevations of
stalls and balcony mappings.

## Complete cell coverage

Include every grid cell with a positive-area intersection with its receiving
polygon, subject to geometric tolerance and the 20,000-cell prototype budget.
Triangulate the polygon and clip each triangle against the grid square. Retain
all convex clipped fragments, so concave quadrilaterals and thin slivers are
covered without crossing a notch or filling an aisle. Reject zero-area contact.

Values represent calculation points, not area averages. Reuse the cell centre
when it belongs to the clipped region. Otherwise place the calculation point
inside the largest clipped convex fragment. This avoids placing a new receiver
outside its mapping polygon or in a concave notch. The clipped pieces determine
the display footprint; moving the representative point does not move the cell.

Authored grids use metre spacing in the receiving plane. Original EASE grids
retain their exported XY spacing/phase and original calculation-point positions.
Cell fragments are lifted barycentrically through the captured polygon triangles,
preserving their elevations and tiny imported CAD rounding differences. Entity
rotation/translation is then applied consistently to points and fragments.

New runs store the actual representative XYZ, clipped world-space fragments,
cell area, partial-boundary flag and sampling-version identity. Original sample
IDs/positions remain intact; extra cells have deterministic surface/grid IDs.
Theatre verification retains all **1,328 original EASE positions** and adds
**876** cells, for **2,204** complete coverage cells across 66 surfaces. There are
1,494 partial cells, including partial cells whose original centres were already
inside. This does not change the EASE source geometry or input files.

Calculate and Model report planned coverage counts. Model also distinguishes
original imported points. Budget validation includes added boundary cells before
execution. Creating/editing a receiver regenerates the same complete-cell policy;
existing imported source points remain preserved as original data.

## Gap-free plan display

Render captured clipped polygons, not axis-aligned display squares. Each surface
has its own unique clip path. Adjacent cells have no ordinary grid lines; a small
same-colour raster overlap covers SVG antialias seams inside that surface's clip.
It cannot colour outside its receiver boundary. Selecting a cell adds its outline.
No colour interpolation or nearest-value padding is presented as calculated data.

Old results without complete-cell metadata display only their recorded samples,
with a rerun note. Missing edge values are never invented to complete an archive.
A new run is required to obtain the additional boundary-cell values.

## Linked 3D mapping

Results offers **Plan / XY** and **3D mapping** views of the same captured field.
The 3D layer uses exactly the same clipped fragments, values, band, legend, scope
and selected sample. All coloured triangles are merged in one read-only mesh.
Changing quantity/band updates a reusable colour buffer without resetting camera
or rebuilding the mesh. No interpolation between different cells is introduced.

Use the existing navigation cube, printed face labels, perspective/orthographic
projection, right-drag orbit, scroll zoom and Shift-scroll / Space-drag pan.
Camera/Home state is separate from Model. The 3D renderer starts on demand and
keeps its camera while switching to Plan and back; a hidden view does not render
WebGL frames. Room context is a lightweight wire enclosure which can be hidden
without changing the request, values or camera. Click a visible cell to inspect
the same captured sample in details, spectrum and table. Results cannot transform
or mutate the editable Model.

Plan figures remain SVG. Exporting a 3D figure captures PNG with quantity, band,
run/scenario, synthetic-data label and legend. CSV remains a query-specific
numeric export. Hiding the 3D view cannot accidentally make Plan export a PNG.

## Verification and production boundaries

Analytic tests cover triangular, skew, concave, thin, vertical, inclined, reversed
and transformed receiving polygons, area completeness, inside representative
points, legacy results and allocation limits. All 66 native polygons have complete
area coverage; the largest area residual is below 5e-10 m². A browser raster test
checks 52,665 eroded interior pixels with zero white holes/seams. Browser tests
cover linked 2D/3D values/selection, actual mesh colours, camera/projection/orbit,
GPU buffer reuse, context visibility, view switching, PNG/SVG export and unchanged
Model entities. Standalone/offline execution is checked separately.

These checks qualify browser geometry and interaction only. Demo values remain
synthetic. Production sampling/clipping belongs to the authoritative Python job
services under the existing native-engine adapters. Native estimators must state
point versus area semantics, valid receiver positions, units, sampling convention
and convergence. Versioned captured footprints cannot be rebuilt from today's
editable model or silently substituted into historical results.
