# CAD groups and receiving domains

Date: 2026-12-02 (Europe/Madrid). Scope: bounded native web adapter and Laboratori deployment; full initial CAD room import and revised-geometry reconciliation remain separate work.

## Classification and deployment

The Laboratori ASCII DXF uses the standard `EASE-AREAS` layer for audience areas.
AFMG documents this layer in its [EASE 4 DXF import/export reference](https://www.afmg.eu/sites/default/files/2021-06/EASE%204%20-%20DXF%20Import%20and%20Export.pdf).
The drawing also contains custom `AE_EASE_SETUP` XDATA, version `v1`, whose
`RECEIVER` records retain area name, source identity and group. This XDATA is a
project-specific convention, not an AFMG standard. A receiver role or the reserved
layer classifies a receiving domain; colour never determines acoustic role.
The drawn XYZ coordinates are used directly: the additional 0.7 XDATA value is
preserved in the reference, not added to the already elevated geometry.

For this file, 572 physical CAD polygons occupy 15 active layers and 66 receiving
polygons occupy PLATEA_FRONT (26), PLATEA_REAR (20) and BALCONY (20). Frozen/off
architectural layers are excluded from physical-face classification. Mapping
faces are measurements, not boundaries or absorbing/reflecting material surfaces.

File → **Import CAD groups & receiving areas…** uploads a bounded ASCII DXF,
previews counts and unmatched surfaces, then applies one undoable command. It
retains room geometry, material assignments, sources and existing listeners.
Existing CAD handles provide correspondence; otherwise matching is conservative
and geometric. Ambiguous matches remain unassigned with a review message. Native
object IDs survive grouping. Exact reimport does not duplicate receivers; changed names/groups update without replacing their IDs or grid spacing; changed
receiver polygons require explicit reconciliation. This command does not create
an arbitrary new room or replace an existing room's geometry.

The initial Laboratori bridge uses the already verified EASE-face/CAD-handle
bindings, pinned to DXF SHA-256
`12f6e21a72063bb6310bad04774d2668bd52bb796a1c01654efc4211d5a2fff6`.
Split EASE polygons and panel backs/edges inherit their originating CAD layer.
Existing reviewed semantic folders are retained; CAD handle, original layer and
binding evidence remain attached to each native surface. No new material
assignments are inferred from these folders. Future imports can reuse those
handles without the one-time EASE bridge.

CLI equivalent: `scripts/import_cad_layout.py --project study.proj --dxf layout.dxf
--output separate-copy.proj --spacing 0.5`. Omit `--output` for preview only.

## Native polygon sampling

Legacy SPPS cutting-plane receivers accept a three-point parallelogram. For each
planar CAD polygon the adapter creates a real orthogonal covering grid in that
plane, with the original polygon retained as workbench metadata. The native
solver calculates all cover cells. The captured config freezes the exact polygon
and group, so result adoption never consults live, potentially edited geometry.

Native cell triangles are clipped against the frozen polygon. A clipped piece
retains its native parent's level: this assumes uniform level within that cell;
it is not a new integration of energy over a smaller sampling kernel. Refine the
grid and check convergence when that approximation matters. No interpolated SPL
or synthetic edge samples are introduced. Native raw files remain intact.

The planar-native-cell-v2 clipping policy snaps numerical boundary distances
before classifying intersections. A regression covers near-zero distances that
previously extrapolated beyond a source edge. Clipped dataset identities include
the policy version. Patch sample IDs retain the source CSBIN face index and piece index, also exposed in map inspection and CSV export. Geometry and quantity provenance disclose this derivation.

## UI and persistence

Model shows CAD folders and a separate Receivers → Mapping surfaces hierarchy.
Group selection and visibility act on real native objects. Colour by group uses
the group path. Selected receiving polygons have clear blue contours. Their
worksheet exposes grid spacing, calculation inclusion and group; Properties
shows original polygon coordinates. Editing a cover rectangle is not exposed as
editing its polygon.

Results expose captured outputs and real captured receiving groups. Historical
listener-only runs remain listener-only. Frequency aggregation and explicit
manual legend limits retain the accepted behaviour across group/surface changes.

Project uploads allow 256 MiB so a saved study with completed raw runs can reopen; DXF references remain limited to 64 MiB. Existing expanded-archive/member limits remain in force.

The native `.proj` copy retains the CAD reference bytes, stable IDs, grouping and
polygons, plus completed runs and raw results. Save/reopen is checked through a
separate service instance. Original AE files are unchanged. The legacy GUI can
read the ordinary cover rectangles, but it does not interpret workbench polygon
clipping or custom group attributes; a legacy re-save is not qualified to retain
those extensions. This is not a production CAD, platform or scientific gate.

Evidence: `../gates/cad-receiving-domains.json` and the `Native workflow review/
Laboratori audience study` folder in the workspace.
