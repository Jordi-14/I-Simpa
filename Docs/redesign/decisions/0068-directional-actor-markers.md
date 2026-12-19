# Directional source and point-receiver markers

Approved 17 December 2026, following owner feedback on beta 20261217.15.
Tracked by issue #22, stacked on the distributable beta in PR #21.

A solid dot remains exactly at each acoustic coordinate. A translucent sphere
and flared horn identify a source; a translucent ovoid and nose identify a point
receiver. Their forward axes follow the existing aiming vectors. The horn is a
fixed display symbol, not a beamwidth or directivity plot. A receiver's visual
heading is its existing orientation reference, not a claim of directional hearing.
Missing or zero vectors do not acquire an invented direction ornament.

One Three.js marker implementation serves the native model and the reference 3D
scene, including orthographic, captured native 3D and detached views. Symbols
retain a modest screen size across zoom and viewport resolution. Existing actor
colours remain intact; a separate blue ring highlights the exact selected point.
Longer aiming references appear on selection or through the existing display
control. Labels retain their visibility/font/scale settings and use their actual
text width for readable placement and picking. Guides have no hit area.

Shells use about 50% opacity and single-sided faces with no depth writes. The
solid dot and selection ring render after their shells. Native hide/disable,
section and picking behaviour remains in force. Reference-scene positioning
stems and source-up guides remain available with selection/aiming controls.

Only display objects change: no physical surfaces, source/receiver coordinates,
orientations, directivity data, project schema or native calculation definitions
are replaced. Tests cover axial/oblique/vertical alignment, anchored positions,
pixel size in perspective/orthographic views, camera-facing selection, invalid
directions and ghost-free picking. Browser checks click actual anchor pixels and
retain input/dirty-state equality, with screenshots from the existing theatre.

The owner reports that the previous installer works well. This is recorded as
successful installer use on the owner's Mac; another clean machine and the full
physical/accessibility walkthrough remain separate acceptance observations.

## 18 December — quieter default palette

Owner feedback found the legacy bright red/green too harsh. One shared display
palette now uses muted amber (`#b0824d`) for sources and blue-green (`#56878b`)
for receivers. Labels use darker related inks (`#775b3c`, `#3d646a`), with lighter
inks in the existing dark reference view. Solid centres and translucent shells
keep their existing opacity and orientation behaviour.

Known legacy default colours are mapped only for presentation. Stored project
colour values are not rewritten; non-default custom fills remain as assigned.
The native and reference 3D views use the same presentation function. Tests also
check that palette changes leave stored colour values and dirty state unchanged.
