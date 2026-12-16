# 0048 — Select walls by depth rather than by object-category insertion order

Date: 2026-12-05 (Europe/Madrid).
Status: fixed and verified; no geometry or solver change.

The native viewport assembled all source/receiver/region hits before physical
surface hits. This incorrectly promoted receiving planes and fitting regions
ahead of nearer walls. A real click on the fixture's Front wall selected Balcony
mapping behind it: wall distance 32.7195 m, mapping distance 33.5756 m.

The native picker now sorts area-object intersections by ray distance before
collapsing duplicate triangle hits. Exact coplanar ties prefer the physical
surface. Source and point-receiver glyph priority follows the original HTML
picker. Explicit object filters, clipping and Choose behind remain supported.
Front/back picking follows the displayed face-side mode; hiding fills retains
wire selection rather than hiding the acoustic geometry.

Verification reproduces the old behaviour with a real pointer click, then checks
the fixed click, intentional Choose behind, replacing a selected mapping, both
selection filters, and eight wall clicks across both rooms in isometric/front/
right views. Seven picking contracts and six existing viewport contracts pass.
The user's current project is recovered in the same storage with its unsaved
state, scenario, geometry, editable inputs, selection and four runs preserved.
Read-only area refreshes are recorded separately in the preservation proof.

Evidence: `web-prototype-v2/qa/native-wall-picking/`,
[verification gate](../gates/native-wall-picking.json).
