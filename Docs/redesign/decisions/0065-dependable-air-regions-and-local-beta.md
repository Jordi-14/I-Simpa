# Dependable air regions and local beta qualification

Approved implementation phase on 17 December 2026, tracked by issue #13.
This follows the CAD revision and desktop-host implementation in #11/#12.
The accepted Model, Calculate and Results design is retained. Decision 0064
keeps verification local and hosted Actions disabled/manual-only.

## Physical interpretation

Closed connected boundaries are classified by geometric containment. Independent
outer shells define separate air regions. A closed shell nested within air is
an excluded solid obstacle by default. A cavity inside a solid is air. An
explicit whole-boundary role can override the automatic interpretation when a
closed inner shell represents a separate room or cavity. Names, small size,
receiver groups and authored volume markers never create another Space.

Each air cell subtracts its immediate enclosed children from its volume. The
child boundaries remain acoustic surfaces exposed to that cell. A true internal
sheet counts both exposed sides in statistical absorption; a solid's boundary
counts once. Enclosed-air children get their own Space and estimates. Separate
Spaces never receive one combined statistical RT. Openings that connect air
regions are not separate rooms merely because the user gives them two names.

Volume integration reconstructs coherent orientation internally while retaining
and warning about inconsistent live face winding. No face is silently reversed,
welded, deleted or repaired. Disabling an enclosing wall does not promote its
surviving closed reflector to a new room: automatic solid classification also
consults the retained full scene. The active enclosure remains open and blocks
mesh-based calculation.

An explicit role is an undoable persisted setting. A role whose boundary no
longer exists requires review after geometry changes; preparation blocks until
it is reassigned or cleared. New `.isimpa` saves declare `air-region-roles-v1`, including automatic classification; older readers cannot silently rewrite the new interpretation. Legacy export refuses explicit roles and excluded solid domains whose air meaning it cannot retain. Snapshot role identity participates
in Room Properties' stale-estimate detection. Renaming a Space alone does not
trigger an acoustic recalculation.

Fresh and standalone TetGen preparation use TetGen's hole seeds to exclude solid
cells. Seeds are verified inside the solid cell and outside its enclosed
children, so actual air cavities remain meshed. Original scene vertices, faces,
material owners and receiver markers are retained. The SPPS numerical kernel
is unchanged. Preparation records `nested-shells-v1`, excluded-region count and
frozen role/volume metadata. Comparisons show this context alongside other
changed inputs; old captures retain their original mesh and result bytes.
This is not a new through-solid thickness/transmission formulation.

## Model checks and interaction

Check model reports errors and review warnings with stable original entity
owners. Open edges retain exact edge coordinates. Locate selects and frames
the affected surfaces or acoustic object, closes the obstructing dialog and
retains gap highlights in the viewport. Highlights clear explicitly or when
physical input revision changes. The compact panel supports severity filtering,
air/solid role review, keyboard focus and the existing method-availability data.

Checks cover open shells, non-manifold junctions, zero-area/exact duplicates,
positive-area coplanar overlaps independent of diagonal triangulation, missing
materials and acoustic objects outside detected air or inside solids. Other
3D intersections and meshing suitability still receive the actual native
preparation check. No automatic repair is inferred from a clean first check.

Placement validation runs for every mesh-based calculation, with its selected
source and receiver scope. Polygon checks use a point inside the actual domain, including exclusion holes. Concave regions retain their valid enclosed-air placement. Global Model checks inspect Model-active objects;
excluding an object from a particular run remains supported. Free-field direct
methods retain their own enclosure-independent requirements.

## Local evidence and limits

The repeatability driver runs one real SPPS job at a time, with distinct seeds,
explicit mode, extinction, duration and band settings. It retains snapshots,
raw datasets, unavailable fits, original study hash and a separate saved study.
Levels are formed after linear-energy averaging. Missing and zero-energy
samples stay explicit and cannot establish blanket convergence.

The declared project checks use p95 seed standard deviation at most 0.5 dB and
p95 refinement change at most 0.5 dB, at least three independent seeds, and no
missing or zero observations. They are sampling diagnostics, not standards or
proof of acoustic-model accuracy. Paired treatment intervals remain approximate
three-seed diagnostics without a spatial multiple-testing correction. An
unresolved sign is not a demonstrated treatment benefit. The full refined-path,
hybrid, transmission, wave and other scientific packages keep their gates.

Settings access now reads retained assets directly instead of serializing the
entire project for every lookup. Closed-boundary traversal is linear in edge
incidence, and repeated containment tests cache triangle terms. Local timings
separate document/settings work from complete UI startup, native calculation,
save, result decoding and physical device behaviour.

Dated evidence records actual pass, fail and not-run outcomes. A versioned local
candidate and an agent walkthrough support acceptance; they do not supply a
representative user's observations. Physical monitors/devices, clean-machine
installation, accessibility assessment and cross-OS qualification of these new
changes remain distinct. Prior cross-platform evidence identifies its previous
application commit and is not promoted by this phase.
