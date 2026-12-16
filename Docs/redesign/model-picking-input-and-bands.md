# Model review: picking, diagnostics, navigation, bands and colors

Updated 2026-11-28. Implemented in the browser prototype; production geometry,
backend, physical input-device and desktop qualification remain separate.

## Obstructed objects

Use a candidate chooser with dynamic through-geometry preview, informed by
[AutoCAD selection cycling](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-LT-MAC/files/GUID-F401A2DC-0724-464E-8D0D-52B7CF02AF5C.htm)
and [Rhino's selection menu](https://docs.mcneel.com/rhino/8/help/en-us/commands/selection_commands.htm?Highlight=select+by+object+type).

The viewport's **Choose behind** tool opens a list when a click intersects
multiple visible objects. The overlap badge opens the same chooser directly;
right-click Select behind lists all candidates rather than only five. Names,
types and groups identify candidates. Hover/focus previews a candidate through
intervening shaded geometry; the selected outline remains visible afterward.
Shift+Space cycles at the current cursor location, followed by a normal click.
Camera navigation and geometry protection are independent of this selection.

Right-click preserves the current selection when any selected object is among
the ray candidates under the cursor, including an obstructed reflector. Preserve
the full batch when one selected member is hit. The context menu identifies that
selection and applies commands to it; it must not jump to an intervening face.
If no selected candidate is under the cursor, right-click selects the newly hit
object as usual. Select behind remains available to choose a different candidate.
The surface menu includes **Enable geometry edits** / **Protect geometry**.

Edit selection exposes an **Editable geometry** column for physical surfaces.
Its checkbox is the inverse of Protect geometry in Properties; turning it on
permits the existing Move/Rotate/Copy/corner commands. The header toggles all
selected physical surfaces in one undoable edit, including mixed selections
without changing sources/receivers. A partial batch shows an indeterminate state;
object locks prevent editing and must not result in a silent partial batch.

## Opening diagnostics

Replace the centered modal with a movable, nonmodal review panel, preserving
access to orbit/zoom. Fade the proposed changed face and draw red 4-pixel lines
and endpoint dots with depth testing disabled. **Locate opening in 3D** frames
the actual diagnostic bounds. After Apply, the persistent opening badge and
red geometry remain available until the enclosure is repaired or the operation
is undone. The ordinary open-enclosure/method validity rules do not change.
The visualization is not a new mesh-repair or intersection algorithm.

## Device navigation and the current browser demo

[Decision 0020](decisions/0020-device-navigation-and-trackpad-demo.md) supersedes
this document's earlier vertical-scroll-zoom / horizontal-only-pan browser rule.
For the current frontend review, every unmodified scroll gesture pans in both
axes. Pinch and explicit Ctrl/Command-wheel zoom. Right-drag and Option/Alt-left
drag orbit; stationary right-click opens context on release. Space/middle drag,
Shift-scroll and explicit navigation buttons remain useful alternatives. A small
vertical component in a sideways gesture cannot change its action to zoom.

Production keeps device-appropriate controls: trackpad two-finger pan/pinch zoom;
mouse wheel zoom with middle/Space pan; Magic Mouse vertical surface zoom with
Shift-scroll/Space pan. Use actual host information only when verified, retaining
an override if needed. Pixel deltas and smoothness are not reliable hardware IDs.
Physical Mac/Windows trackpad, mouse and Magic Mouse feel remains to be tested.
No Auto detector or Mouse/Trackpad preference is added to the browser demo.

## All third-octave bands and selected interpolation

The editor, environment/noise inputs, room preview tables and simulation frequency
controls expose the native material database's 27 nominal bands:
50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250,
1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000 and 20000 Hz.
Result queries distinguish the supported band set from bands captured in a run.

Match the user's EASE workflow: enter known coefficients, select desired band
rows (Shift-click extends a range), choose the coefficient column and press
**Interpolate**. Fill selected blank bands between known frequency anchors using
interpolation linear in coefficient/dB value against log frequency. Outside the
known range, repeat the nearest known value: with 4 kHz = 0.5, selected empty
8 kHz, 10 kHz and higher bands become 0.5. Apply the same rule below the lowest
known band. Keep entered values and unselected bands unchanged. One known anchor
is sufficient; without any known values, leave the spectrum empty. Filling only
happens on the explicit Interpolate action, not automatically during migration.
Use Clear selected values explicitly before replacing populated targets. Draft
interpolation remains local until the material is saved as one undoable edit.

Room Properties → **Noise** provides the same selected-band workflow, with an
**Interpolate** action above the table that stays visible while scrolling.
Use the row checkboxes, Shift-click for a range or Select all noise bands.
Interpolate fills selected blanks, interpolating interior gaps and holding the
nearest known level at either end; it is one undoable
project/Space edit. Clear selected values explicitly removes populated targets.
An inherited Space spectrum is read-only until **Use project default** is
unchecked; editing the Space override must not alter the project default.

Existing six-band custom coefficients retain their original frequency identities;
other bands migrate to explicit missing values. Incomplete materials can be saved,
but missing required selected-band inputs prevent calculation. Room preview
metrics are unavailable at those bands and plotted curves have gaps. Illustrative
library examples are separately expanded with labelled interpolation/end-value
assumptions; these are not manufactured or laboratory datasets. This does not
qualify native source/material import, signal processing or engine equivalence.

## Manual room estimates and live geometry checks

Absorption totals and Sabine/Eyring previews require **Calculate** initially.
After geometry, surface inclusion, panel side behavior or used absorption inputs
change, show **Changes have happened** and **Recalculate**. Retain the last
calculated numbers with an explicit previous-calculation label; never present
them as current. Each Space retains its own input signature and snapshot.
Whole project recalculates all detected Spaces and compares them individually;
there is no combined project reverberation time. Selecting a Space or moving
the panel between dock, float and a separate browser window reuses its snapshot.
The prototype cache is session-only; reloading the page or opening a study in a
new session requires Calculate. Closing/reopening the panel retains its cache.

Geometry closure checks, enclosed volumes and editable inputs stay live. Reuse
geometry checks for unchanged geometry rather than rerunning topology work for
noise, display or selection edits. Opening/invalidating the enclosure immediately
makes volume and room estimates unavailable and blocks applicable new runs,
even when an older calculated snapshot exists. Undo to identical calculated
inputs may restore their current status without recalculation.

Selection, object/Space names, display colors, visibility and source/receiver
edits do not invalidate these statistical previews. Noise and environment fields
are stored immediately. Noise does not enter these formulas; atmospheric
absorption does. Temperature, humidity and pressure changes require Recalculate.
Other future calculations must include the inputs they actually use in their
dependency signatures. Recalculate here does not start a ray
tracing run. Production calculation authority and qualification stay with the
planned backend; this is the browser interaction and cache policy.

## Display colors

A material has a default display color. Materials → **Project display color**
sets a project override without duplicating a reference material or editing its
acoustic coefficients; Use default color removes the override. Custom editing
also defines the custom material's default color. Properties → **Group display
color** sets a group override, starting from supported CAD colors or the stable
fallback palette. Color by Material/Group chooses which appearance to render.
Changing colors never changes material assignment, absorption or calculation
inclusion. Frozen project snapshots retain their own display definitions.

## Verification

[Band contracts](../../../web-prototype-v2/qa/band-contracts.mjs) check native
frequency identity, sparse migration, selected interpolation, nearest end values,
true-zero anchors, empty spectra and untouched values. [Feedback workflows](../../../web-prototype-v2/qa/model-feedback-workflows.mjs)
exercise the picker/preview, wide persistent diagnostics, navigation, colors,
selected/range interpolation, incomplete data and calculation gating. Browser
checks are distinct from physical-device, native numerical and platform proof.

[Noise/room workflows](../../../web-prototype-v2/qa/noise-room-workflows.mjs)
verify selected/range noise interpolation, undo/redo, inheritance, manual
calculation and stale/current states, per-Space dependencies, retained separate
windows and immediate invalidation when an enclosure opens.

[Selection-editing workflows](../../../web-prototype-v2/qa/selection-editing-workflows.mjs)
verify row/batch permissions, locks, undo and right-click targeting through a
real obstructed reflector in the EASE fixture, including commands on the retained
selection and ordinary selection of an unrelated object.
