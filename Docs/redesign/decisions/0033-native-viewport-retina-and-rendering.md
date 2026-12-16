# Decision 0033 — Native Retina sizing, navigation and surface rendering

Date: 2026-12-02 (Europe/Madrid). The user reported inferior native rendering and
an orbit that appeared anchored at a corner compared with the reference HTML.

## Reproduced cause

The native canvas lacked the reference viewport's `.webgl-host canvas` CSS sizing.
SceneEngine deliberately updates the drawing buffer with setSize(..., false),
leaving CSS sizing to the host. At DPR 2, the native host measured 980 × 560 CSS
pixels, but its canvas also displayed its 1960 × 1120 drawing-buffer dimensions.
Only a quarter of the canvas was visible. The correctly centred camera target
therefore appeared near the visible corner. Initial camera inspection confirmed
that the world-space target itself was already the model-bounds centre.

The native host now uses the same webgl-host class as the reference. At DPR 2,
canvas CSS size remains 980 × 560 while its drawing buffer stays 1960 × 1120;
sharpness is retained. The change covers native Model and native 3D result views.

A separate navigation discrepancy was found: native Isometric/Top/Front/Right
buttons used orient(), retaining a target displaced by panning. They now use the
same view() operation as the reference: orient and fit/recentre the model. The
shared pan, cursor-centred zoom and orbit gesture algorithms are unchanged. Normal
pan/zoom and intentional user home views are not forcibly reset on every drag.

## Rendering alignment

The previous native mesh averaged normals across hard edges and rendered all
logical surfaces as one multi-material object with uniform X-ray opacity and
depth writes. This impeded transparent sorting and could block interior surfaces.

Render each native logical surface with its own view-only, non-indexed triangle
copy and local bounds. Faces retain flat normals; transparency sorts at logical
surface granularity, and edges follow logical surfaces. The original indexed mesh
is retained separately for exact native face/group picking. Native vertex/index
inputs, group correspondence and solver assets are not rewritten.

Share the reference opacity/depth policy through surface-presentation.ts and its
group palette helper. Known material names use the existing reference display
colours; unknown names use a neutral fallback. Where CAD role metadata is absent,
name/orientation/height hints control opacity only. They are never persisted as
acoustic classifications. X-ray does not write translucent surfaces into depth;
shaded and wireframe modes retain the reference policy. These changes do not
smooth, heal or otherwise alter the imported acoustic geometry.

## Evidence and limits

- Six geometry/presentation contracts: untouched inputs, exact triangle copies,
  surface-local bounds, hard normals, reference palette/depth and rejected spans.
- Fifteen actual-browser checks: DPR 1/2 sizes, centred projection, input-driven
  orbit, panning plus all named views, centred zoom, display modes, resize and
  workspace camera preservation. No runtime errors or input/job changes.
- Before/after screenshots and source/build hashes are pinned in
  `gates/native-viewport-rendering.json`.

The Retina mismatch was reproduced using the same two-times density as Retina
hardware in an isolated browser. This is not a physical trackpad/Safari performance
or installed-platform qualification. Native solver runs and their scientific
qualification remain unchanged; no A07 gate is promoted.
