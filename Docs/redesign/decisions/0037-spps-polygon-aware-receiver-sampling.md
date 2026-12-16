# SPPS polygon-aware receiver sampling

Approved by the user: 2026-12-02 (Europe/Madrid).
Status: implemented as spps-polygon-area-v1; bounded Intel qualification and
remaining limits are recorded in Decision 0056 and its evidence gate.
Owners: S01/A04 semantics, S02 independent references, S04 receiver geometry and
sampling implementation, S17 SPPS integration, B3/B4 capture/results and B6-03
legacy compatibility.

## Decision and current boundary

Extend **receiver recording in our SPPS fork** so polygon boundary cells are
calculated using the actual receiving domain. Keep the existing propagation
model and legacy receiver behaviour. The original installed I-Simpa application
is not an update target for this work.

The preserved legacy path uses a covering rectangular grid followed by polygon clipping;
a clipped display piece inherits its parent's value. Decisions 0033 and 0035
record that implemented approximation and the triangular-area cleanup. Neither
that cleanup nor its identical listener-response check implements or qualifies
this new sampler.

The approved change is a passive measurement estimator, not a room boundary,
reflection/diffraction formulation or replacement SPPS propagation engine. It
introduces no dependency on the separate finite-boundary pressure work or FP-01.

## Estimator requirements

- Intersect the receiver's planar polygon with the calculation cells. Preserve
  actual retained areas, valid geometry and deterministic sample ownership.
- Record only particle crossings inside the applicable retained domain, using
  the existing SPPS contribution/incidence weighting and time-bin conventions.
  Normalize using the actual retained measurement area, not the full parent
  square. Never scale dB by area fraction or merely repaint the old cell value.
- Specify ownership at shared edges, vertices and coplanar/grazing intersections
  so contributions are not duplicated or lost. Handle sloping planes, winding,
  concave domains, holes when supported, disconnected cell fragments and small
  or zero-area intersections explicitly. Unsupported geometry fails preflight;
  it is not flattened or healed silently.
- Keep acoustic sampling separate from rendering triangulation. S01/S04 must
  define how disconnected fragments belong to samples and how their areas and
  contributions combine. Display triangles must not accidentally duplicate
  measurements or change spatial aggregation semantics.
- Preserve source emission, propagation paths, reflection/absorption/scattering,
  atmospheric attenuation and particle extinction rules. Receivers must not
  absorb, reflect or otherwise change the traced energy, geometry or physical
  mesh. Recording must not add random draws that change propagation.
- Retain the declared existing behaviour of rectangular cut, scene-surface and
  point receivers on their legacy paths. New code cannot silently replace them.

## Capability, migration and provenance

Give the polygon sampler an explicit receiver/estimator identity and algorithm
version, separate from display clipping or tessellation versions. Capability
manifests, preflight, frozen inputs, raw outputs, result queries, CSV/figure
exports and `.isimpa` persistence must retain that identity, domain geometry,
resolution/areas, units, bands/time axes, normalization and engine/runtime hashes.

New supported polygon receivers use the qualified sampler once available.
Importing a legacy study preserves its estimator meaning and historical captures.
Upgrading an existing live sampling definition is an explicit recorded change,
with a new calculation required; opening or renaming a file cannot silently
upgrade old samples. Previous values and raw assets are never overwritten,
recalibrated or merged into the new result definition.

A binary lacking the requested polygon capability must reject the request.
Current covering-grid clipping remains an explicitly identified legacy
approximation where requested; it is not a silent fallback for a polygon-aware
calculation. Legacy `.proj` export follows Decision 0036 and must not hide an
unsupported sampler behind an ordinary rectangular receiver.

## Required validation

S02 freezes independent references and tolerances before scientific acceptance.
S04/S17 then supply implementation and real-run evidence:

1. Legacy regression corpus: existing rectangular, scene-surface and point
   receiver inputs preserve their numerical meaning and calibration. Compare
   deterministic anchors exactly where justified and stochastic/multithreaded
   outputs with documented convergence/statistical tolerances. Do not promise
   byte-identical stochastic reruns.
2. Rectangle control: the new polygon route covering a full rectangle agrees
   with the existing rectangle estimator under equivalent conditions.
3. Analytical crossing/area fixtures: uniform weighted crossing density retains
   the expected level independently of retained area fraction. Nonuniform
   independent reference cases demonstrate correct clipped-area measurement,
   not a relabelled parent-square level.
4. Topology/conservation fixtures: diagonal and sloping triangles, cell-edge and
   vertex alignments, concave/hole cases where supported, tiny/empty fragments
   and winding cases show correct area and once-only contribution ownership.
5. Passive-receiver checks: point responses and propagation/energy-loss
   statistics show no receiver-induced change to the propagation model.
6. Native convergence/resource tests: refine particle counts and grid resolution
   together, record variance/zero-energy behaviour, and measure added runtime
   and memory on representative rooms including Laboratori. Finer grids alone
   do not establish convergence.
7. End-to-end provenance and compatibility: save/reopen new and migrated studies,
   retain old captures, identify the estimator in plots/exports/comparisons, and
   reject unsupported engines or misleading legacy exports. Qualify the claimed
   platforms and scientific scope before promoting the capability.

S04 owns this bounded sampling work; S17 integrates its qualified result path
with the wider geometric-response work. This does not claim S17's other features
complete or make later coherent/wave milestones prerequisites of native parity.
Existing package states, release graphs and qualification gates remain intact.
