# Decision 0034 — Stable X-ray overlap compositing

Date: 2026-12-02 (Europe/Madrid). The user identified angle-dependent dark patches
where five reflectors overlap the projection of F64: three were dark at one angle,
four at another. Logical-surface sorting introduced in 0033 is insufficient for
this class of overlapping/intersecting transparent geometry. Object-centre depth
cannot establish one valid alpha-blend order for every overlapping pixel.

## Rendering policy

Use one order-independent X-ray compositor for both native and design viewports.
A floating-point accumulation target sums lit surface colour multiplied by optical
thickness, and optical thickness itself. For alpha a, thickness is -log(1-a).
The composite uses the thickness-weighted average colour and coverage 1-exp(-sum).
The operator is commutative: equal-colour coverage is exact; mixed layer colours
are an inspection approximation rather than physically ordered glass/refraction.
This follows the bounded-memory blended-OIT approach described by McGuire/Bavoil:
https://jcgt.org/published/0002/02/09/ . No stochastic grain is introduced.

Ordinary background/opaque depth is rendered first; it occludes transparent
surfaces. Standard surface lighting and clipping remain in the accumulation
shader. Contours, markers and selection helpers are drawn afterward against the
retained opaque depth. The display grid does not write depth. Shaded and wireframe
modes retain their normal renderer. Double-sided X-ray surfaces contribute once
per rasterized face. Materials/visibility, render target, clear state and renderer
size are restored, including during image export. Cached material variants are
released when source materials or the viewport are disposed.

The pass requires floating-point colour attachments. Unsupported graphics devices
receive a specific X-ray capability message and can use Shaded/Wireframe; the
application does not disable browser protections or pretend that ordinary blending
has become order independent. Accumulation uses bounded half-float storage.

This is a view-only change, not a special ordering rule for F64 or a reflector
preset. Geometry, acoustic assignments, stored calculations and picking identity
are unchanged. Genuine increased coverage from more overlapping layers still
changes the composite; the defect is the artificial dependence on draw order.

## Pixel and regression evidence

A large wall plus five reflectors reproduced up to 30/255 channel-value change
when only draw order was reversed under ordinary blending. The corrected pass
changed at most 1/255 at three camera angles and with clipping enabled. An opaque
occluder retained its exact red centre pixel. Reversing all 615 logical surfaces of
the actual Laboratori model, including F64, changed at most 1/255 (mean absolute
change 0.00312/255), consistent with half-float accumulation rounding.

Seven transparency/export checks, fifteen native viewport regressions and six
geometry/presentation contracts pass. Tests preserve the user's selected F64 face
and perform no native calculation/input edit. Screenshots, pixel measurements and
source/build hashes are in `gates/xray-transparency.json`. Existing scientific,
physical-input and installed-platform qualifications remain open; no A07 gate is
promoted by the display correction.
