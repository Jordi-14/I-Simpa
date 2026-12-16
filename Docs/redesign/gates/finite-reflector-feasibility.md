# FP-01 — Finite-reflector feasibility: go / no-go

Date: 2026-11-29. State: **pending**. Owner: science / independent numerical review.
Prerequisite: S02 independent reference corpus. This is not a work package.
Production S20–S23 and higher-order/theatre optimization require a recorded go.
S01/S04 topology contracts and bounded S02 experiments can proceed earlier.

## Decision evidence

Freeze the experiment, intended validity range and tolerances before comparing
results. Record evaluator/formulation and reference identities/versions, source
calibration, phase/time sign and origin, boundary assumptions, exact geometry,
material/impedance model, receiver coordinates, discretization, error estimates,
resource budget and reproducible commands. The reference must be independent of
the candidate implementation; an image or another use of the same formula does
not independently validate it.

Use the following bounded order, not an unrestricted theatre simulator:

1. **Geometry check (FP-G01):** the plan's supporting plane, mirrored source,
   nominal point, path length and exact first-zone contours at 50/500/5000 Hz.
   `finite-reflector/geometry-fixture.json` supplies the original coordinates.
   This verifies candidate geometry only; no pressure is inferred from overlap.
2. **Pressure experiment (FP-P01):** one calibrated ideal monopole and one
   finite rigid reflector. A tractable starting fixture is a 1 m square rigid
   plate, top at z=0 and thickness 0.02 m, in free space; source (-2,0,2) m and
   receivers (0,0,2), (1,0,2), (2,0,2), (3,0,2), (4,0,2) m. Nominal points cross
   the finite plate edges. Use an independently qualified wave/boundary solution
   or calibrated reference measurement with compatible definitions. Declare the
   plate's other faces and ownership of edge effects. Begin with a bounded
   frequency range and mesh/order refinements feasible for the reference.
3. **Boundary/hole sweep:** add a centred 0.01 m square opening and a distinct
   0.01 m × 0.5 m slit, both through the declared thickness; compare intact,
   opening and shrinking-opening limits. Refine the actual opening geometry;
   a wavelength-only mesh estimate cannot qualify it. Freeze any change to the
   reference model or target range in a new experiment revision.

Separate total pressure, free-field pressure and the scattered contribution
using calibrated complex quantities and a consistent reference. Predetermine
absolute complex-pressure tolerances near nulls, relative magnitude/phase
criteria where meaningful, transition continuity, convergence and reference
uncertainty. Numerical tolerance values, exact reference data and execution
budgets are **not yet established**. Their absence prevents a go decision.
The large 13 × 22 m candidate-geometry patch does not force an unbudgeted full
wave solve at every requested frequency; FP-P01 is a separately defined,
tractable pressure test, and does not qualify the large case automatically.

## Recorded outcome

- **Go:** the independent pressure/boundary cases, declared accuracy/range,
  convergence, uncertainty and bounded resource evidence pass; review identifies
  the adopted evaluator, remaining restrictions and excluded physical regimes.
- **No-go:** required evidence fails. Keep the production gate closed and revise
  the formulation, reuse choice or experiment scope. Do not claim Q5.
- **Inconclusive:** missing phase/calibration/reference/geometry resolution or
  compute evidence. Keep the gate pending and record the missing inputs.

A revised, narrower scope needs a new reviewed experiment revision; do not remove
failing cases after comparison and retain the old claim. Scalar reflector loss,
Fresnel overlap, pressure-looking plots and the geometry checker alone cannot
pass this gate. This is not a general low-frequency room-solver qualification.

The task ledger owns gate state and decision/evidence references. A go requires
an explicit decision record, independent reference evidence and scientific
review. No source provider, native kernel or dependency is adopted here. EDtoolbox
is a reference candidate within its documented external **convex Neumann** scope,
with MATLAB and additional dependencies; it is not an arbitrary interior-room
solver. Gate definitions and geometry-only checks do not change task states.
