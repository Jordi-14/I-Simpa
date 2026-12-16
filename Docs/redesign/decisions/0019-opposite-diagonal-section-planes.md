# Decision 0019: Opposite diagonal section planes

Date: 2026-11-30 (Europe/Madrid).
Status: browser section-design extension under A02. Actual checks and the
standalone artifact are recorded in the prototype verification manifest.

The user requested X = −Y, X = −Z and Y = −Z in addition to the diagonal choices
from [Decision 0018](0018-diagonal-section-planes.md). Add them to the existing
Plane selector, giving nine orientations in total. Retain one active section
and the compact toolbar from [Decision 0017](0017-section-toolbar.md).

## Plane and offset meaning

Use the same signed perpendicular world-metre convention as Decision 0018.
The new planes use normalized sums rather than differences:

| Choice | Unit world normal | Signed coordinate q |
| --- | --- | --- |
| X = −Y | (1, 1, 0) / √2 | (X + Y) / √2 |
| X = −Z | (1, 0, 1) / √2 | (X + Z) / √2 |
| Y = −Z | (0, 1, 1) / √2 | (Y + Z) / √2 |

The offset d defines q = d. At zero, these are the literal equalities displayed
in the selector. Nonzero offsets translate the plane without changing its
orientation. Keep-below retains q ≤ d and Flip side retains q ≥ d. Zero readouts
may simplify to X ≤ −Y or X ≥ −Y and the equivalent other pairs; nonzero readouts
and exported labels identify the normalized sum and metres.

Project the model bounding-box corners onto the unit normal for the valid offset
range. Initialize at zero only when the projected range strictly straddles zero;
otherwise use the range midpoint. In a positive-coordinate room, an opposite
diagonal's zero plane may only touch an edge or corner. The midpoint supplies a
useful initial cut without changing zero's meaning, and zero remains editable
when it lies on the valid range boundary. Translated-room behavior follows the
same rule.

## Shared behavior and scope

The transient identifiers are `xny`, `xnz` and `ynz`. The existing generic plane
definition continues to drive rendering, ray/behind selection, point-symbol
visibility, fragment clipping, cut contours, helper drawing, badge equations and
PNG export. Split/detached sharing, numeric validation and cancellation, On/Off,
Close and whole-model recovery retain their current meanings.

This adds orientations to the same controls. It does not add an interface layout,
cap, acoustic surface, file schema, project-edit Undo entry or calculation input.
Geometry, materials, enclosure and captured data retain their meanings. No task,
beta, A07, native, scientific or platform gate is promoted. The prototype
verification manifest records actual evidence; broader Model editors remain
separate work.

Imported floating-point noise below one nanometre at a projected range endpoint
is normalized to zero in the control bounds. This keeps exact zero equality
reachable in the real theatre without changing any model coordinates.

Verification: TypeScript and the 1,660-module standalone build pass. Sixty-one
analytical checks, 70 browser section checks and 21 production offline checks
pass (152 current checks). Each new opposite diagonal is checked for exact-zero
meaning, useful initial positioning, GPU/ray agreement, planar helper/contours,
Flip and perpendicular offsets. Prior choices, shared views, exports, enclosure
and Study isolation remain covered. Planning consistency passes 996 checks with
all task/qualification states retained.
