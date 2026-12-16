# Sources: creation, acoustic data and imports

Updated 2026-11-28. Browser-prototype behavior; native integration and numerical
qualification remain pending. This extends the accepted Model layout.

The user tested the source creator and accepted its current experience on
2026-11-28. Retain that creator as the working design baseline while reviewing
other Model creation flows. The reviewed standalone revision was
`a194a28d81844690af59c3f038283fd288e99d0903ce7720736fca671723d837`.
This records the creator review; the integration/qualification work below
retains its own evidence requirements.

## References and the chosen interaction

Stock I-Simpa exposes New source and line generation from the source tree, with
groups, position, direction vector, activation, delay, a power-spectrum database
and separate directivity definitions. Its spectrum editor links band levels to
the energy sum over all 27 bands. Local evidence:
[scene](../tab_scene.rst), [spectra](../using_spectrum.rst),
[source properties](../../src/isimpa/data_manager/tree_scene/e_scene_sources_source_properties.h),
[band weighting](../../src/isimpa/data_manager/appconfig.cpp), and
[XHN parser](../../src/lib_interface/input_output/directivity/directivityParser.cpp).

[EASE 4.4](https://www.afmg.eu/sites/default/files/2021-09/Ease44Help_0.pdf),
sections Insert Loudspeaker and Loudspeaker Properties, puts insertion, model,
position, aiming, level and delay together. The
[EASE 5 guide](https://www.afmg.eu/sites/default/files/2024-10/EASE_5-SE_UsersGuide.pdf),
sections Loudspeakers and Inserting/Aiming, offers graphical placement and a
property editor. The redesign uses those familiar entry points while keeping
I-Simpa sound power distinct from speaker sensitivity and electrical drive.

Sources **+**, the Source ribbon action and Tools open one **Source editor**.
It docks, floats and opens in an independent browser window using the shared
panel system. Placement, Sound power, Directivity and Import are tabs in that
editor. Properties retains quick total-power/position/angle/activation edits.
Edit selection adds trim and delay to its source rows.

New source and Duplicate create staged drafts. Enter XYZ or use Place in 3D on
the horizontal plane at the entered world Z. Picking is cancellable and keeps
right-drag navigation. Aim at a point, pick an aiming point or use an existing
receiver's position; this sets angles once, without a hidden dynamic link.
Source rotation uses yaw, elevation and axial roll consistently in the renderer
and numeric fields. The existing +Y aiming zero is retained. Imported EASE
angles convert its −Y zero; world positions are not mirrored.

Create line produces equally spaced individual point sources, in one group and
one undoable command. It is not a coherent or manufacturer line-array model.
Geometry, materials and room volumes are unaffected by source creation/import.

## Spectrum and data meaning

- Store nominal band **Lw, dB re 1 pW**, 27 bands from 50 Hz to 20 kHz.
  Legacy scalar power becomes an equal-energy spectrum with the same total;
  this is labelled as a prototype migration assumption, not measured data.
- Setting total Lw shifts all bands uniformly and preserves shape. The total
  is an energy sum. Missing bands make totals unavailable and prevent implicit
  normalization. Edit selection shows Missing rather than a fake zero total;
  incomplete committed source data omits the legacy scalar cache. Flat spectrum
  is an explicit replacement action.
- Effective band Lw = nominal Lw + signed level trim − positive attenuation.
  Zero attenuation is zero in every band; do not reproduce the old global
  attenuation redistribution pitfall documented in using_spectrum.rst.
- Effective LwA uses the native A-correction table. All displayed global values
  cover all 27 bands, independently of the selected calculation-band subset.
- Band selection, Shift-range, Clear selected and Interpolate follow Materials:
  logarithmic-frequency interior interpolation and nearest-value end holding.
  Known/unselected values are retained. Save a shape to Project Custom without
  changing other sources or captured runs.
- Delay is edited in milliseconds. Native export must convert to I-Simpa's
  seconds explicitly. Theoretical directivity categories match the native list;
  the 3D cone/arrow is an aiming aid, never a claimed coverage prediction.

## Import paths

Imports show their contents and diagnostics before adding sources, applying a
spectrum to a draft or retaining/assigning a model file. Existing objects are not
overwritten. Duplicate source labels are visibly renamed. Source batches undo
as one addition. Source JSON exports include acoustic definitions and referenced
model files; project JSON retains libraries, import fields and model bytes.

| Path | Implemented browser behavior |
| --- | --- |
| Source CSV/TSV | Named XYZ sources, group, horizontal/vertical/roll, total Lw, delay, trim and theoretical directivity. Explicit m/cm/mm/ft and workbench/EASE aiming choice; downloadable template. |
| Source JSON | Copy sources and referenced model definitions from the documented prototype export or its project JSON. New object identities, preserved acoustic data. |
| AFMG XLD 4.1 | Read named positions, EASE aiming, model references, delay/alignment and its 21 relative filter bands. Original source-block fields remain captured. |
| Power CSV/TSV | Explicit frequency/Lw/optional attenuation columns. Missing frequencies remain missing. SPL-at-1-m data is rejected as an Lw import. |
| Native XHN | Read frequency blocks with complete 5° angular grids; reject missing/duplicate directions and invalid values. Retain the original file bytes and SHA-256. |
| EASE GLL/SPK | Retain the exact original file and SHA-256 in the study. Expose a pending native-reader state; do not invent sensitivity, power limits, directivity or decoded manufacturer parameters. |

The [AFMG XLD specification](https://www.afmg.eu/sites/default/files/2024-03/Loudspeaker%20Data%20Format%20XLD_0.pdf)
defines meters, vertical/horizontal/roll angles, millisecond delay plus
microsecond alignment, and 21 model-relative gains covering 100 Hz–10 kHz.
Those gains are not absolute sound power. Import them as band losses while
leaving Lw and unspecified end bands unresolved. Keep the speaker reference
instead of silently substituting an omnidirectional model. Preserve phase and
other source-block fields for later adapters. A native speaker evaluator must
establish calibration before a manufacturer system can produce qualified inputs.

Missing required source bands, unassigned models, unsupported native-reader
states and missing directivity frequencies prevent new demo calculations from
claiming a complete setup. Drafts may be saved while incomplete. Parsed XHN
coverage is explicit; it is not extrapolated to other frequencies.

## Verification and remaining production work

The reproducible [source contracts](../../../web-prototype-v2/qa/source-contracts.mjs)
cover energy addition, normalization, native A corrections, coordinate/angle
conventions, delay units, XLD relative levels, sparse spectra, complete XHN grids,
opaque-file byte/hash preservation and model preflight. [Browser workflows](../../../web-prototype-v2/qa/source-workflows.mjs) check
creation, placement, aiming, imports/review, undo, line generation, conflicts,
draft retention across windows and JSON persistence.

The TypeScript store is a prototype adapter. Python remains authoritative in
production. Real GLL/SPK evaluation, sensitivity/max-output/phase/filter semantics,
native `.proj`/EASE-project opening, full user-database import, native source/engine
export and direction/calibration equivalence retain their own gates. Sources
do not yet change the synthetic receiver results. Source-library management,
per-band mute/complex filters, native editable A-weighted spectra, empty-group
hierarchy operations and later coherent-array concepts need their recorded
parity/technical reviews; the browser work does not declare P13–P15 complete.

The source revision passes 201 targeted checks: 31 source contracts, 38 source
workflows, 36 retained Model workflows, 24 receiver checks, 16 shared-window
checks, 16 right-drag checks and 40 standalone/offline checks. The current
[verification record](../../../web-prototype-v2/qa/verification.json) distinguishes
these from carried earlier checks and from pending scientific/platform proof.
