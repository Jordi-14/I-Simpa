# Surface-normal review — 2026-11-30

A07/P10 browser follow-up. Stock UI reference: surface/group context action
“Invert face normal” in e_scene_groupesurfaces_groupe_vertex.h and
 e_scene_groupesurfaces_groupe.cpp. This action is orientation editing, not automatic
hole filling, triangulation or topology repair.

Model → Display → Selected face normals toggles arrows on selected visible surfaces. The arrow follows
world-space vertex winding toward the front side. It is view state, shared across
split/detached Model views, with no acoustic input changes. Section clipping hides
arrows whose anchors are cut away and clips the remaining helpers. No arrows
participate in object picking. Turning Normals off removes the helpers.

Select individual surfaces or a tree group, then Properties → Reverse normals. The review
explains front/rear semantics and requires unlocked surfaces with Protect geometry
off. Reversal reverses each polygon's winding as one undoable command. Positions,
vertex locations and material labels stay unchanged. A two-sided panel's physical
front/rear therefore changes; no automatic finish swapping is implied. Invalid or
mixed non-surface selections cannot be applied. Captured runs retain old inputs.

Checks cover winding direction, room volume, protected/atomic failure, finish
labels, Undo/Redo, portable studies and browser arrow/review actions. This does not
qualify native export, automatic orientation consistency or mesh repair. A07/P10
remains partial until group membership and topology/repair routes are reviewed.

Review: select a visible wall and enable Normals. Turn off Protect geometry and
reverse it; inspect the arrow direction, Undo, then Redo. Repeat on a panel with
different front/rear finishes. Check protected and locked selections, split views
and sectioning. Do not infer the correct room-facing orientation solely from the
camera's viewpoint; front is defined by the stored winding.

Visibility refinement: normal helpers use solid plum shafts/heads and
an origin marker. They render after translucent room surfaces at full opacity,
retaining section clipping and direction. This is view-only; input geometry,
materials and calculation definitions are unchanged.

Owner refinement: reduce length by 20% from the initial bold version, slim the
shaft/head/anchor, and use muted plum. Full overlay visibility is retained.
