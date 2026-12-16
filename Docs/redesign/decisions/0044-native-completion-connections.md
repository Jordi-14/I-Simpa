# 0044 — Complete native geometry, reusable libraries and result connections

Date: 2026-12-03 (Europe/Madrid).
Status: implemented subsets; full preservation acceptance remains open.

The 35-family / 246-case inventory remains authoritative. Nothing is removed or
waived by these additions. Desktop packaging has not started.

- Use constrained planar triangulation for exclusion holes and partial bindings.
  Pin Shapely 2.1.2, check area and coverage, and reject invalid rings. Do not repair
  a physical boundary silently. A receiving hole does not remove a room wall.
- Rebinding uses reviewed parent lineage and coplanar coverage. Where an old
  partial binding crosses a newly triangulated face, subdivide that face and
  preserve the original covered region. Missing support requires explicit rebind.
- Reusable spectra/directivities have identities separate from scene objects.
  Application definitions remain immutable. Copy to the user library to edit;
  update all explicit spectrum references atomically. Preserve each actor's global
  level and per-band attenuation by default. Do not interpolate absent imported
  spectral data without a user action.
- Rotate positions and source aiming together around an explicit arbitrary axis.
  Keep computed source-direction fields protected from generic property edits.
  Axis-aligned fitting cuboids still require a scene-bound region for inclination.
- Store detected-space names against boundary identity, rather than a face-array
  offset. Detect only actual closed boundary components. Manual volume markers do
  not make open geometry into an enclosure.
- Acoustic surface activation is independent of viewport visibility and geometry
  protection. Preserve inactive original faces in the document. Warn before a
  deactivation reduces detected enclosed volume. Block calculation outside the
  remaining closed active enclosure. Do not export this state silently to .proj.
- Treat classical Direct, Sabine and Eyring maps as separate steady-field native
  quantities. Select one quantity for inspection/comparison/reporting. Do not
  treat a classical table as an echogram or mix all three maps into one selection.
- Custom clarity/definition windows and decay intervals reuse the guarded energy
  analysis. STearly requires an explicit stage-reference declaration; Strength G
  requires a matching calibrated free-field 10 m reference. These declarations do
  not confer measurement qualification. Missing directional/STI prerequisites
  remain unavailable.
- Raw table plotting supports compatible-unit curves and reference overlays.
  Reference curves keep their sampling. Archive/restore and aliases do not change
  original binary files. Save plot definitions with source checksums. A raw
  surface record without an established pressure basis must not acquire an SPL
  or Strength calibration merely by opening a parameter dialog.
- Register child-editor busy state with its containing dialog. Close waits for an
  outstanding native mutation; unapplied drafts remain guarded independently.

`.isimpa` declares `receiving-holes-v1` and `surface-activation-v1` when used. Older
readers must reject these required features instead of silently changing them.
The polygon-aware SPPS estimator is still a separate approved implementation;
clipped cover-grid values retain their documented sampling approximation.

The browser demonstration found two additional correctness requirements: changing
a physical output must reload its data even when the receiver/domain/frequency
are unchanged, and saving a plot must register busy state before reading its
previous definitions. Numerical UI checks compare displayed values with separate
backend queries. Classical executables must be rebuilt from the corrected shared
64-bit exporter; degenerate/nonuniform cut grids are rejected against the frozen
receiving-plane support, while original files remain downloadable.

Geometry implementation reference: [Shapely constrained triangulation](https://shapely.readthedocs.io/en/2.1.0/reference/shapely.constrained_delaunay_triangles.html).
