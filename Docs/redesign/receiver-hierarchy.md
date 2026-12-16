# Model receiver hierarchy and the EASE audience areas

Accepted 2026-11-27 after review of the Laboratori prototype.

## Navigation rule

The Model tree has **Surfaces**, **Sources** and **Receivers** roots. Existing
CAD/organizational groups remain below the relevant root. Receivers separates
**Point receivers** and **Mapping surfaces**. Detected Spaces remain a distinct
section and appear only for multiple enclosed air regions; receiver groups,
audience levels and sampling surfaces cannot create Spaces.

Point receivers include the seven named listener positions used for individual
echograms. They also support spectra and applicable per-point metrics. Mapping
surfaces define finite sampling domains for SPL, C50 and other supported maps.
Metrics are selected in Results; do not create separate SPL/C50 receiver types.
The Model worksheet shows selected receiver definitions rather than duplicating
all their calculation samples as individually authored point objects.

## Restored project data

The original EASE FAR defines **66 audience patches**: 26 front-stalls, 20
rear-stalls and 20 balcony patches. Preserve their saved 3D polygons and the
original nominal **1.2 m** receiver height. Their elevations follow audience
levels, so a global Z = 1.2 m plane would be incorrect.

The project already has a **0.5 m XY sampling export with 1,328 samples**, clipped
inside and interpolated over those polygons. This is a prior derived sampling
export, not EASE's native area mesh. The demo reuses it and labels its source.
These virtual receivers do not contribute enclosure boundaries, material area,
absorption or geometric volume. They may be selected, shown/hidden, moved,
rotated, copied, disabled and edited independently from physical faces.

The seven unchanged demo listener positions now use the original **EASE FST
coordinate frame**. The previous prototype used the report's Z_DWG_m column;
the original FST and report Z_EASE_m values establish the correct positions for
this EASE model. Original coordinate tuples are verified in the FST. FAR source
hashes are checked and saved polygons agree with the DXF EASE-AREAS vertices
within 0.01 mm. Provenance is stored alongside the embedded fixture.

Receiver-model migration is versioned separately within prototype JSON. For the
named legacy theatre fixture, add the 66 missing definitions once. Correct a
listener only when its complete position still matches the old seed position;
preserve user-modified points, names, assignments and custom receivers. Other
projects do not acquire demo audience areas.

## Interaction and results

- Mapping Properties shows grid spacing, nominal source height, sample count,
  sampling area and world coordinates. Pose changes move the samples with the
  plane. Editing spacing/corners regenerates a planar grid, with atomic undo.
- Plus actions create a point receiver or a finite plan receiver from the actual
  ordered boundary: three corners form a triangle, four a quadrilateral. Full scene
  face bindings and safe CAD reimport remain production acceptance work.
- **View mapping** opens the corresponding captured patch. Results selects
  receiver type, group and patch, keeping map cells, probe, table, comparison and
  CSV in the same domain. Default to front stalls for the example because Plan/XY
  can overlap balcony and rear-stalls levels.
- **Inspect echogram** opens the selected point's time-response view when the
  captured method supplies time data. The prototype supplies a clearly labelled
  synthetic normalized energy echogram, not pressure-waveform data or real
  traced ray paths. C50/receiver spectra and maps are synthetic too. This is not
  native EASE/SPPS/TCR execution or numerical qualification.
- Surface-receiver inclusion is independent of display visibility. Disabling a
  virtual receiver cannot open the room; the existing physical-face enclosure
  review rules remain unchanged.

## Evidence and remaining work

[Source and workflow checks](../../../web-prototype-v2/qa/receiver-workflows.mjs)
cover the hierarchy, original polygons and samples, EASE point coordinates,
unchanged volume, sampling edits/transforms, independent inclusion, SPL/C50 map
domains, point echogram inspection, point/plan creation and legacy migration.
See [prototype README](../../../web-prototype-v2/README.md) for build and checks.

Relevant parity groups: P07, P16–P18, P22–P23 and P27–P31 in
[legacy-parity.md](legacy-parity.md). Production work still includes original
format readers, complete supported metrics/bands, time conventions, engine
export, scene-surface bindings, sampling qualification, ray/path outputs and
the authoritative Python application-service integration under Decision 0002.

Verified prototype revision: TypeScript and the production build pass. The
[verification record](../../../web-prototype-v2/qa/verification.json) records
151 automated checks, including 24 receiver workflows, 21 offline checks and
the retained geometry, editing, window, navigation and cube checks. The source
DXF/FAR/FST and standalone bundle hashes were verified. Actual acoustic-engine,
EASE-meshing and production-platform qualification remain pending.

## Polygon creation and planar completion — 2026-11-28

The user accepted support for triangular and irregular four-corner mapping
boundaries, including concave quadrilaterals. The creator now edits actual XYZ
corners in boundary order, with a normal-to-plane preview, area and sample count.
Add corner explicitly adds a blank fourth row; no fourth corner is inferred
from three inputs. Draw boundary collects three/four corners in the preview and
closes explicitly; Rectangle is an explicit two-opposite-corners shortcut.
Preview handles move corners within the sampling plane. Numeric XYZ supports
inclined planes. Drawing can undo its last point or cancel back to the draft.

For a four-corner boundary, when eleven coordinates determine a unique twelfth
value, calculate that missing value wherever it occurs: D Z, A Y, etc. Mark it
Auto while keeping it editable. Changing the other eleven updates it; clearing
another coordinate transfers the calculation while retaining the previous value.
An explicit override is allowed and the completed boundary is validated normally.

The user's final clarification is authoritative: if no unique constraint exists,
keep manual entry available through completion, without a special notification
or guessed value. This includes three complete collinear points. Ordinary
completed-boundary validation still rejects crossed edges, duplicate corners,
zero area and nonplanarity. A boundary with three collinear consecutive corners
may have a valid triangular footprint and is accepted when manually completed.

Sampling is clipped to the authored boundary, including concave notches. New
receivers remain virtual and cannot alter room geometry, material areas, volume,
Space detection or the approved source definitions. Existing saved quads and the
66 EASE receiver boundaries/samples retain their data; the new creator does not
reinterpret old three-point construction parameters.

The [polygon contracts](../../../web-prototype-v2/qa/mapping-polygon-contracts.mjs)
cover shapes, sample inclusion, all twelve possible missing coordinate positions,
quiet manual fallback, inclined planes and invalid inputs. The
[browser workflows](../../../web-prototype-v2/qa/mapping-polygon-workflows.mjs)
exercise entry, autocomplete/override, drawing, dragging, undo, rejection,
unchanged volume/source definitions and save/reopen.

This is browser authoring/sampling evidence. Native I-Simpa's regular cutting
plane and scene-bound receivers still require a qualified export path for
arbitrary virtual polygon boundaries. Do not add reflecting enclosure faces
merely to represent a receiver or claim native calculation equivalence here.
