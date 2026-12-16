# EASE material assignment comparison — 2026-11-28

User-authorized reference: [AE Lab Drive folder](https://drive.google.com/drive/u/0/folders/1U44QS72Tg_zyzUcDDbfNux7u3WClyPeL).
The files read from `AE CJ/EASE` match the local original EASE data byte for byte:

- FFC: `2cd02f37c9cc6c4c09aeb432a9dc463fb55cef1c34faeb0882007199e50a1e70`
- FVT: `08800b344b122476d30d2e6cb2fd1d3b02f0b6228d16259a6d8ea6a6b72f7122`

All eleven original MAT files were also downloaded read-only from Drive. Their
SHA-256 values match the previously embedded project curves. Each of the 231
original absorption values was checked directly against the native uint16
reflection entries (`alpha = 1 − reflection / 10000`), at the observed offsets
recorded in Material provenance.json. No Drive files or original CAD files were
modified.

## Correspondence and assignments

All 572 CAD faces receive the original EASE front/rear material references:

- 557 unique geometric vertex-set matches within 0.1 mm.
- Eight audience quads correspond to two native triangles each. Coplanarity,
  vertex/edge containment, total area and common material references establish
  coverage; no nearest-layer assignment was substituted.
- Seven panel matches are uniquely identifiable but their CAD/native vertices
  differ by 5–7 mm. The full panel residuals and areas remain recorded.

The resulting correspondence accounts for all 580 native faces. Original CAD
geometry and model object identities remain unchanged. Native labels, matching
evidence, material areas and absorption totals are stored in
[ease-material-bindings.json](../../../web-prototype-v2/src/data/ease-material-bindings.json).
This is material correspondence evidence, not a claim that the CAD and EASE
panel geometries are identical.

Front/rear references persist in prototype JSON. Room statistical estimates
count both exposed panel sides with their separate coefficients. Enclosure
faces use their assigned interior finish; retained exterior references are not
added as extra room area. Rear finish is editable in panel Properties and rear
uses appear in Materials → In use. Multi-space partition-side interpretation
and native solver exports retain their separate production qualification.

## User flow and comparison

New baseline examples contain the EASE assignments. Existing working studies
are not silently rebound on reload: **File → Apply EASE material assignments**
restores the matched original faces in one undoable edit, retaining geometry,
source/receiver positions and other objects. The standalone comparison project
can also be opened through File → Open prototype study.

Room Properties → Absorption → Calculate/Recalculate exposes the original
EASE input absorption alongside the current calculated values, with per-band
percentage differences. Maximum difference across the shared 21 bands is
**0.0105534%**. The remaining difference comes from the seven panel outlines;
the main enclosure material areas agree to displayed precision. Volume remains
approximately **3672.008 m³**.

This isolates material input agreement. Air absorption remains excluded from
the current statistical preview; its estimates are not archived ray-traced RT.
Do not adjust material coefficients merely to fit a historical curve. Compare
volume, area, coefficient/side conventions, atmosphere and the specific RT
method/run before asserting numerical equivalence to EASE.

The targeted [browser checks](../../../web-prototype-v2/qa/ease-material-workflows.mjs)
cover assignments, all original face references, absorption agreement, separate
rear edits/cache invalidation, usage discovery, undo, geometry preservation and
save/reopen. Model regression and standalone/offline evidence remain recorded
in the current [verification record](../../../web-prototype-v2/qa/verification.json).

## Atmospheric correction added

The later atmospheric revision supersedes the air-exclusion statement above.
Statistical RT now includes the 4mV loss term. ISO 9613-1 attenuation in dB/m
is converted to energy attenuation using ln(10)/10; the numerator retains the
native CTR 0.163 convention. The reference atmosphere is 25 °C, 60%, 101300 Pa.
Environment edits mark results stale and require Recalculate. Surface absorption
comparison columns remain surface-only quantities. The measured comparison with
Figure RT1 is retained in web-prototype-v2/qa/report-rt-with-air.csv. This checks
statistical previews, not actual SPPS or ray-traced receiver decays.
