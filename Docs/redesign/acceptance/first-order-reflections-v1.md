# First-order reflection acceptance profile

Frozen before calculation tests, 16 December 2026.

Analytical point-pressure controls: relative complex pressure error ≤1e-10,
absolute null residual ≤1e-10 Pa, path length/bounce coordinate error ≤1e-8 m,
arrival time error ≤1e-9 s, phase error ≤1e-7° away from numerical nulls.
Independent sampled RIR controls use the established unfiltered 321-tap PRA
0.11 pipeline: ≤0.05 dB, ≤0.5° above 1% of the fixed input reference pressure,
and ≤1% of that pressure for absolute complex error at every sample. No fitted
output normalization or receiver peak alignment. Keep failed references and
discretization limitations visible; never loosen tolerances after comparison.

Required cases:

1. Single rigid plane: independent mirror distance, physical bounce, travel time,
   pressure magnitude and phase, including an explicit complex coefficient.
2. Material absorption/scattering/transmission assumptions, exact complex CSV,
   normal/opposite side response, missing frequencies and passive bounds.
3. Finite panel, hole and disconnected components; a specular point outside the
   polygon is no centre-ray reflection. Label that as model scope, not silence
   for a real finite-boundary wave problem.
4. Coplanar tessellation/face splits and winding: invariant physical path/field,
   no duplicate triangle-edge paths; preserve face/group ownership for filters.
5. Source/receiver same-side rule, blockers on each leg, two-sided sheets,
   non-convex scene and exact/borderline boundary cases with explicit exclusions.
6. Box first-order image-source field: direct, reflected-only and coherent sum;
   independent inputs, gain/delay/polarity and cancellation. Compare pressure
   before deriving level; no sum of two complete maps or statistical tail.
7. Mapping point agrees with a point receiver at its exact frozen coordinate.
8. Real serial jobs: progress, cancellation, corrupted-output rejection, trusted
   retry and recovery. Preserve prior direct/SPPS captures and source inputs.
9. UI: create/run, choose component, select arrival, highlight physical route,
   filter faces/groups, optional Haas, manual scales, CSV/figure/report, scenario
   changes and save/reopen with definitions. Filters do not remove geometry.
10. Laboratory demonstration: qualify direct visibility for retained actual
    theatre boundaries against an independent geometry implementation, then
    calculate first-order paths at original listeners and representative mapping
    samples. Retain original hashes, historical runs and IDs. State source and
    boundary approximations; no full-room or manufacturer qualification.

Run heavy tests serially in task-owned storage. Retain version/hash provenance,
raw numerical arrays and screenshot evidence. Candidate, complex sample,
point-path and visibility-work budgets must fail explicitly rather than drop
unreported paths. Preserve the accepted interface and all older workflows.
