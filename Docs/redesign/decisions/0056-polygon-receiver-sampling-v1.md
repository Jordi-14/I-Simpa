# 0056 — Polygon-aware SPPS receiver sampling v1

Date: 15 December 2026. Status: implemented; qualification evidence is scoped to
the cases and platform recorded in the accompanying gate.

This implements Decision 0037 within the existing application and SPPS fork.
It changes passive measurement, not emission, propagation, reflection,
absorption, scattering, atmospheric loss or particle extinction.

## Measurement and representation

Python intersects the planar polygon, including exclusion holes, with each
regular grid cell. Disconnected fragments in a cell share one measurement and
the sum of their retained physical areas. GEOS constrained triangles carry the
domain to the core; invalid or nonplanar domains are rejected, not repaired.

SPPS records only crossings within those retained pieces, using its existing
intensity/pressure incidence weighting and time bins. Output is divided by the
actual retained cell area. Segment ownership is `(0,1]`; a selected cell records
once even on a shared triangulation edge. A scale-aware floating-point test
prevents tiny fragments from becoming oversized detectors.

The engine retains CSBIN-compatible drawing triangles. Typed datasets contain
one value row per physical cell, with `sampleGeometry.sampleIndices` mapping
drawing triangles to measurements. `sampling` records the estimator/version,
domain and cell areas, and parent raw-face indices. Inspections use area-weighted
cell centroids. Tables, CSV, comparisons and reports count cells, independently
of drawing tessellation; 2D/3D inspection selects the cell's pieces together.
CSV, SVG, PNG iTXt metadata, reports and `.isimpa` retain the measurement definition.

## Capability and compatibility

The native binary advertises `spps-polygon-area-v1` through `--capabilities`.
Application preflight rejects a requested sampler missing from that binary.
Newly authored or imported receiving polygons use v1. Existing receiver
definitions retain `legacy-cover-grid-clipped-v2`, including when the attribute
is absent. The receiving-polygon editor exposes an explicit, undoable **SPPS
sampling** choice; changing it requires a new calculation and leaves old captures
unchanged. Independent draft coordinates remain guarded during that change.

The `.isimpa` manifest requires `polygon-sampling-v1` whenever active/inactive
scenario or capture XML contains it. Older readers reject that required feature.
Legacy `.proj` export refuses to disguise a new live sampler. Classical theory
retains its own declared covering-grid measurement and units; its outputs do not
inherit an SPPS polygon capability.

Different estimator definitions remain available side by side, with a shared
scale when their quantities permit it. They do not receive automatic cell
differences. Identical v1 measurement definitions compare physical cells rather
than their triangulation.

## Scientific boundary

Pressure-mode v1 rejects a source coplanar with the receiving plane within 10 µm.
A native direct-field observation showed zero on that plane even away from the
emitter: crossing density divided by incidence cosine is undefined at this
grazing configuration. Both application and native preflight reject it before
producing results. The legacy route retains its historical meaning.

Clipping uses double precision; native coordinates and CSBIN retain their
existing float32 limits. Laboratori exposed drawing slivers that collapse at
float32 precision. The typed reader validates the raw coordinates, reconstructs
float64 drawing geometry from the immutable cell definition, and preserves every
recorded value. The CSBIN file requires its accompanying captured definition; it
is not a standalone self-describing polygon-measurement format.

Small/empty cells remain sampling limitations, not
interpolated values. More cells require sufficient particles. The independent
solid-angle experiment qualifies integrated normal intensity and grid invariance
within its frozen statistical bound; it is not proof of convergence in every
theatre cell or an extension to coherent/wave physics.

The old/new control preserves decoded legacy geometry and numerical values,
point/total response bytes and particle-loss counters. Unused broadband receiver
name bytes in the old writer were uninitialized. New writes zero those bytes;
this serialization correction can change a file hash without changing its data.
Original archived files are not rewritten.

## Evidence and retained gates

The frozen references are in
[polygon-sampling-v1.md](../acceptance/polygon-sampling-v1.md). Drivers are
`qualify_polygon_sampling.py`, `check_polygon_convergence.py` and
`qualify_laboratori_polygon.py`, with frontend ownership/provenance checks and
actual-pointer browser tests in `qa/polygon-sampling-*`.

The [verification gate](../gates/polygon-sampling-20261215.json) identifies the
actual builds, results, original hashes, screenshots and remaining limits.
Native platform lanes beyond the tested Intel Mac, human acceptance, independent
official-GUI parity and the wider S17/scientific programme remain open. No A06,
A07, production or whole-science gate is automatically promoted.
