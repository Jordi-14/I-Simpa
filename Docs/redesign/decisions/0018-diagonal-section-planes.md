# Decision 0018: Diagonal section planes

Date: 2026-11-30 (Europe/Madrid).
Status: browser section-design extension under A02. Actual implementation checks
and the standalone build are recorded in the prototype verification manifest.

The user requested X = Y, X = Z and Y = Z as additional section-plane choices.
Extend the existing compact toolbar from [Decision 0017](0017-section-toolbar.md)
and the view-only clipping rules from [Decision 0016](0016-model-section-views.md).
Retain one active plane at a time, the current shell and the existing X/Y/Z views.

## Plane and offset meaning

The selector is labelled Plane and includes X, Y, Z, X = Y, X = Z and Y = Z.
Diagonal choices describe an orientation, with Offset measured as a signed
perpendicular distance in world metres. Offset zero is the literal equality
plane; a nonzero offset translates that plane without changing its orientation.
The X/Y/Z choices retain their existing world-coordinate Position meaning.

| Choice | Unit world normal | Signed coordinate q |
| --- | --- | --- |
| X | (1, 0, 0) | X |
| Y | (0, 1, 0) | Y |
| Z | (0, 0, 1) | Z |
| X = Y | (1, −1, 0) / √2 | (X − Y) / √2 |
| X = Z | (1, 0, −1) / √2 | (X − Z) / √2 |
| Y = Z | (0, 1, −1) / √2 | (Y − Z) / √2 |

The section position d defines q = d. For example, a 1 m perpendicular offset
from X = Y means X − Y = √2 m, rather than X − Y = 1 m. This normalization keeps
the slider, numeric offset, helper drawing and hit tolerance in the same units.
Keep-below retains q ≤ d; Flip side retains q ≥ d. At zero diagonal offset,
readouts may simplify to X ≤ Y or X ≥ Y and the equivalent other pairs. Nonzero
readouts and exported section labels identify the normalized coordinate and metres.

Project the model bounding-box corners onto the chosen unit normal to obtain the
valid position range. When a diagonal plane at zero cuts the bounding-box interior
(minimum < 0 < maximum), initialize at zero. Otherwise initialize at the projected
range midpoint. This covers translated rooms and boundary-touching cases without
starting on a plane that merely touches an edge/corner or misses the room. The
user may enter zero when it lies on a valid range boundary. X/Y/Z continue to
initialize at their current world-range midpoints.

## Shared rendering and inspection

Rendering, ray/behind selection, point-symbol visibility, convex-fragment clipping,
selection bounds, cut-intersection lines and the optional plane helper must use
the same normalized plane. Concave faces continue to use their triangulated
fragments. The helper remains a display annotation without acoustic object
identity or a generated cap.

The numeric field and slider retain range validation, deliberate numeric commit
and Escape cancellation. The compact toolbar keeps the model unobstructed, wraps
on narrow viewports, and travels with split/detached views. Off/On, Close, the
active recovery badge, project/extents resets and opening-location diagnostics
retain the meanings defined by Decisions 0016/0017. Full kept-side equations stay
available when a compact badge must truncate visually.

## Data and qualification boundary

The new xy/xz/yz identifiers belong to transient viewport state. No project-file
schema, geometry, material, source/receiver input, enclosure, captured run or
calculation definition changes. This is section inspection, not a geometry cut,
cap or numerical acoustic feature. No task, beta, A07, native, scientific or
platform qualification gate is promoted. Broader Model editors remain separate
work. The sibling prototype's `qa/verification.json` records actual evidence.

Current verification: TypeScript and the 1,660-module single-file build pass.
Thirty-six analytical checks, 49 browser rendering/picking/section checks and
18 production offline checks pass (103 current checks). Each diagonal is tested
against GPU pixels, ray selection, helper/contour planarity, Flip and unit-normal
offsets; split/detached/export cases use a diagonal. Prior X/Y/Z behavior and
Study/enclosure isolation remain covered. Planning consistency passes 995 checks
without task or qualification state changes.
