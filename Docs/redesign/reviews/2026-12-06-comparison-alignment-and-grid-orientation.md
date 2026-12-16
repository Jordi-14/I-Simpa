# Comparison toolbar alignment and mapping-grid orientation

Date: 2026-12-06 (Europe/Madrid).

The comparison Output control inherited the general form field's 13 px bottom
margin. Its peers had no such margin, so Total SPL sat above the other controls.
Comparison toolbar form fields now have zero margin and a minimum width of
120 px, providing room for the label and selector arrow. This shared rule covers
mapping and scalar-value output selectors. Calculation data and geometry are
unchanged. The separate Laboratori preview retains its current scenario, edited
inputs, saved definitions and 17 runs; the 4199 working preview is not updated.

The visible grid orientation is inherited from the real sampling geometry.
`mapping_polygon.basis` uses a polygon edge to establish its local frame, and
`cover_rectangle` prepares that frame for the native cut receiver. The native
reader builds the grid along BC and BA, fitting an integral number of cells to
each span. The configured resolution here is nominally 0.5 m. Independently
defined imported polygons can therefore have differently oriented grids, even
when they are adjacent. A plan/XY projection also foreshortens inclined planes.
Changing this sampling alignment would concern a new calculation setup, not
rotation of existing captured results.

The actual accepted reference configuration has three groups: PLATEA_FRONT,
PLATEA_REAR and BALCONY. Their plane inclinations are approximately 4.5°, 6.5°
and 29.6°. The balcony's XY footprint overlaps the rear stalls by approximately
101.502 m² (and not the front stalls). Showing All groups in a plan view therefore
superposes two different elevations and grids; this contributes to the visible
triangular patchwork. The group selector can show both PLATEA groups for the
stalls, or BALCONY for that level. The 3D mapping preserves their elevations.
No sampling grid, result value, group selection or solver is changed by this
toolbar correction.

Evidence: `web-prototype-v2/qa/comparison-control-alignment/`, including browser
dimensions and screenshots at 1920 and 1280 px, build output and input/run
preservation snapshots. Geometry observations were read from accepted Run 15's
prepared `config.xml`, not inferred solely from its screenshot.
