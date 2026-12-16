# Fitting-zone browser workflow — 2026-11-30

A07 legacy review follow-up; supporting design work, gate remains pending.

Model → Create → Fitting zone creates a cuboid. Enter its centre and positive XYZ sizes,
name/description and activation. Acoustic parameters exposes 27 third-octave bands:
absorption alpha [0,1], mean free path lambda >=0.01 m, and Uniform/Lambert
reflection. Use first row for all bands explicitly copies those three parameters.
Creation and Apply are single undoable commands. Existing Model move/rotate/copy,
visibility, activation and selection apply. Select one zone → Properties → Edit
fitting zone reopens its full definition. Locked objects cannot be applied.

Position denotes the centre, matching the browser's box renderer. Legacy cuboids
use origin/destination coordinates; native mapping must explicitly convert them.
Zones describe distributed obstacles and do not add boundary faces or Spaces.
Absorption is not a wall material assignment or a room-volume subtraction.

Reference: src/isimpa/data_manager/tree_scene/
e_scene_encombrements_encombrement_cuboide.h and _proprietes.h,
e_scene_encombrements_encombrement_model.h, plus
src/isimpa/data_manager/generic_element/e_gammeabsorption.cpp.
The native defaults (alpha 0, lambda 1 m, Uniform) initialize new browser zones.
An older loaded browser zone without resolved acoustic values explicitly labels
these as new starting values, not recovered native coefficients.

Portable studies preserve this optional definition and validate all bands.
Captured calculation inputs retain the zone; changing its coefficients is reported
as an acoustic-input change. Browser solver values remain synthetic and do not
simulate fitting-zone transport.

Remaining A07 work: scene-surface-bound zones with an inside point, reference
repair after CAD changes, industrial end-to-end user review and full bulk spectral
editing. Native serialization/engine binding and numerical/installed qualification
remain later integration. Cuboid creation does not close DES-02 or A07-F01.

Review: create a zone, adjust its centre/size, edit coefficients and copy row one,
Apply, Undo/Redo, disable/show/hide, then save/reopen a project. Check that the room
volume and surfaces stay unchanged. Compare against the stock UI on an industrial
fixture before accepting parity.
