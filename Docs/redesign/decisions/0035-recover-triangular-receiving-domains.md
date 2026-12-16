# Recover original triangular receiving domains

Date: 2026-12-02 (Europe/Madrid). Scope: CAD annotation import and the existing native Laboratori study.

## Problem and decision

The EASE-oriented DXF represents ten originally triangular receiving faces as
three quadrilaterals each. Their `AE_EASE_SETUP` receiver XDATA contains the same
original CAD face identity in all three parts. Recover those original triangles
in the I-Simpa workbench, including on subsequent DXF imports. Mere coplanarity or
adjacency is insufficient to identify an unwanted subdivision.

The native room mesh already consists of triangles. This change concerns the
receiving layout: **30 quad parts become ten triangles**, taking 66 receiving
areas to **46: ten triangles and 36 quadrilaterals**. The resulting group counts
are PLATEA_FRONT 14, PLATEA_REAR 16 and BALCONY 16.

## Conditions and preservation

Combine only three quadrilaterals sharing the explicit original face identity,
CAD layer and receiving group. Require a connected, consistently oriented planar
union, one triangular outer boundary and equal total area. Reject holes,
disconnected/overlapping partitions, nonplanar geometry and separate identities.
The spatial tolerance is 10 µm; the three surviving coordinates come directly
from the source. Room geometry, material boundaries and acoustic assignments do
not change.

Existing native parts must also have matching sampling, inclusion, display and
opaque extension properties. Differing settings keep the parts separate with a
review message. Changed source polygons still require explicit reconciliation.
The DXF import preview reports effective areas, original CAD pieces and the
number of triangular regions joined.

Retain the first source part's entity/native IDs for the combined region. Store
all source handles, original polygons and original native XML/identities in
workbench metadata. Reimport resolves all source handles to that same receiver,
so it cannot recreate the removed partitions. Import remains one atomic command:
Undo/Redo restores the exact polygons, settings, entity ordering and selection.
Physical face identities and all seven listener identities remain unchanged.

## Calculations and archives

Historical results retain their captured 66-area layout and values. They are not
merged or averaged into the new receiving layout. A new SPPS validation run uses
the 46-area layout and yields 46 actual surface maps plus seven point responses.
Its per-run settings are frozen on a clone; the user's live settings of one
million particles and seven selected bands are preserved.

Native SPPS still calculates covering grids and the adapter clips those cells to
the frozen polygons, retaining parent-cell levels. This sampling approximation
and legacy GUI extension limitations remain as stated in the [CAD-domain import decision](0033-cad-groups-and-receiving-domains.md). No new
scientific or platform acceptance is asserted.

The cleaned copy is `Laboratori - triangular receiving areas.proj`. The previous
66-area copy and original AE/DXF files remain available. Evidence is recorded in
`../gates/triangular-receiving-domains.json` and the workspace's
`Native workflow review/Laboratori audience study` folder.

## Validation

The total receiving area remains 346.9597527751747 m² (floating-point difference
below 1e-10 m²). The matched three-band, 10,000-particle SPPS check produces
bit-identical time-bin arrays at all seven listeners compared with the original
pilot. New surface values are recalculated on the new grids, not averaged from
old results. All 46 native maps cover their receiving polygons to the recorded
float32 output tolerance (maximum relative area difference about 1.1e-6).

An independent service reopens the cleaned archive with all seven runs, the new
53-dataset validation and the old 73-dataset full run intact. This is integration
and preservation evidence; it does not establish map convergence.
