# 0059 — Direct plus first-order specular reflection workflow

Approved 16 December 2026: geometry/visibility, one-bounce reflection calculation,
captured path viewer, maps/comparisons and free-software validation end to end.

The new method is `coherent_early`, algorithm `coherent-first-order-v1`.
It reuses the qualified calibrated direct kernel, source processing, signal
groups, polygon receiver samples, immutable serial jobs and Results services.
The direct method and legacy SPPS calculation retain their identities and math.
Direct, reflected-only and coherently combined early quantities remain distinct.
Independent signal groups sum mean-square pressure; they have no total phase.

Physical patches are connected coplanar unions, grouped by pressure-boundary
response. Original surface/material/group ownership remains at each bounce.
Display triangles do not create separate reflection paths. Patch polygons retain
holes and disconnected components; ambiguous patch-edge centre hits are excluded
and counted. Opaque reflection requires source and receiver on the same side,
a specular point within the finite patch, and two unobstructed physical legs.
Actual enabled geometry controls visibility; hiding a model object is separate.

Coincident equal-response faces merge as one physical boundary. Overlapping
coplanar areas with conflicting responses fail preparation explicitly. Winding
reversal and re-tessellation do not change a symmetric physical patch identity.
Original ownership can list both faces at an internal CAD seam, but the path is
counted once. This is separate from changing the material or physical polygon.

Reuse/adoption: the pinned Pyroomacoustics 0.11.0 implementation and public API
were evaluated in the preceding free-software phase and inspected for this one.
Its Room/image-source pipeline provides the independent closed-room reference.
Its room-membership convention and generated-wall identities are not a direct
adapter for open CAD scenes with disconnected/two-sided panels and stable native
face/group ownership. Retain the already bundled GEOS physical-polygon adapter
and a bounded first-order image construction over those patches; reuse the
existing pressure kernel rather than introduce another source/phase evaluator.
No third-party implementation is copied. This does not select a custom
higher-order room or finite-boundary solver.

Boundary choices are explicit: rigid pressure reflection +1, or an acknowledged
opaque specular magnitude `sqrt(1-alpha)` with zero reflection phase assumed.
Absorption is interpolated linearly in log frequency with held endpoints.
Scattering, transmission and diffuse-incidence conversion are outside that
approximation. Unknown material phase never becomes measured phase. Optional
material-side complex pressure CSV overrides retain exact frequency samples,
original text/hash and side. The initial local-plane model bounds |R|≤1.

Path records retain source/input/receiver identity, surface/group ownership,
patch, physical vertices, length, incidence, complex pressure and geometric plus
explicit-channel arrival time. Arbitrary calibration/filter group delay cannot
be represented as one resolved impulse arrival. Point receivers retain individual
paths; maps retain component fields at their exact frozen sample coordinates.
Hiding paths in the viewer is an inspection filter, not a new simulation.

The existing optional assignment Haas curve remains a labelled approximate
visual aid, disabled by default; it is not an audibility/compliance verdict.
Reflections and SPPS room responses remain separate. No diffuse/statistical
tail is added and no hybrid total is claimed. Higher orders, diffraction,
finite-footprint wave effects, cabinet near field, manufacturer source accuracy
and room modes remain outside this milestone.

All settings, boundary data, component datasets, inspection choices, captures,
comparisons and reports must survive `.isimpa`. New required-feature negotiation
prevents silent legacy loss. Tests and independent references precede any scoped
qualification claim; A06/A07 and wider scientific task closures remain separate.

Resource limits are explicit: two million reflection candidates, one million
complex receiver/input-frequency samples, forty thousand possible saved point
paths, two million point-path-frequency samples, and three hundred million
triangle/visibility tests. These reject the calculation instead of silently
dropping paths. The optional all-route 3D overlay draws at most 1,000 routes and
labels that display limit; captured values and filters retain the complete set.

Result adoption is atomic across components. A corrupt late component removes
partial dataset publication; the failed run and diagnostics remain in history,
including after reopening or controller recovery. Frozen retries retain the
original inputs and require trusted installed worker/dependency hashes.
Capability probing reuses one direct preparation and caches the full probe by
document revision and selected actor scope; changing either invalidates it.
