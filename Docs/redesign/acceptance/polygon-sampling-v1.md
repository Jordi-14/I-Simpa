# Polygon sampling v1 — frozen acceptance references

15 December 2026; defined before implementation results are examined.

Estimator `spps-polygon-area-v1` records the unchanged SPPS weighted crossing
contribution on the intersection of each grid cell and the receiver domain.
Its denominator is the sum of retained physical areas in that cell. Disconnected
fragments in one cell form one measurement; triangulation is presentation only.
Cell ownership is floor(u × Nu), floor(v × Nv), clamped at the outer boundary.
Crossing segments are half-open (0,1] in their travel direction. Coplanar travel
does not cross. Triangle-edge inclusion is inclusive within a selected cell;
the contribution is added once even on a shared triangulation edge. Different
receiver objects intentionally remain independent measurements.

Pressure-mode qualification excludes point emitters coplanar with the receiver
plane (within 10 µm). A native observation showed zero direct pressure on that
plane even away from the emitter; a crossing/cosine estimator is undefined at
this grazing configuration. Both application and native preflight must reject
it. Legacy definitions retain their original behaviour; no values are invented.

Independent references and acceptance bounds:

- Unit square, right triangle, sloped triangle, reversed winding, concave L,
  a ring with a hole, and disconnected fragments: Python area conservation to
  max(1e-8 m², 1e-8 relative). Every triangle remains inside its parent cell/domain.
- Uniform weighted crossing density has identical normalized expected value
  at every retained area fraction. Unit right triangle with density 1+2x has
  integral 5/6 and mean 5/3; its covering square mean is 2. This differentiates
  clipped sampling from repainting a parent value. Deterministic reference
  integration error <= 1e-3 relative.
- Native full-rectangle control: relative difference <= 2e-5 against the legacy
  estimator with matching frozen trajectories/seed and bin conventions. Tiny
  values use relative comparison; zero versus nonzero is not masked.
- Passive recording: same fixed seed and physical inputs preserve point-response
  and total-energy raw output bytes and particle-loss statistics. Legacy cut and
  scene-surface outputs remain unchanged on their explicit legacy paths.
- Shared cell edges/vertices and segment joins record each intended crossing
  once. Zero-area fragments are omitted explicitly. Invalid/nonplanar/self-
  intersecting domains and unsupported engine capabilities fail preflight.
- Actual independent-seed particle/grid refinement reports variance, missing/zero
  cells, runtime and memory. Statistical comparisons use a three-standard-error
  envelope plus the declared deterministic numerical bound; runs without enough
  samples remain inconclusive, rather than passing by visual similarity.
- Save/reopen preserves estimator identity, cell areas, raw-face-to-measurement
  ownership, old captures and source files. New/legacy estimator comparisons
  retain separate views and reject automatic cell differences. Legacy export
  cannot disguise the new sampler. Explicit upgrades are undoable and require
  a new run; importing/opening an old file never upgrades it automatically.
