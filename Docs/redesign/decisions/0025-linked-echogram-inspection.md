# Decision 0025 — Linked echogram and reflection-path inspection

Date: 2026-12-01 (Europe/Madrid). Status: browser implementation; native path
adapters/scientific/platform qualification remain separate.

## User reference and interaction

Follow the user's Laboratori `Reflection viewer.html` (Echo/fifth_attempt) and
`theatre design.pdf`, pages 3–4. The user requested an optional Haas diagram and
one **Hide echoes coming from** control selecting individual faces or full groups.
There are no separate opening/audience/D-only workflow filters.

Results → Echogram links individual saved arrival peaks to a Three.js path view,
route face buttons, arrival/order/level readouts and the captured source/receiver
pair. Chart selection highlights its route and faces; selecting a route selects
its peak. Room-face inspection uses a read-only display clone, without changing
captured geometry or material assignments. The model cube and existing trackpad
pan/pinch/right-drag controls remain available. The split is resizable, and the
path pane uses the existing floating/window system and stays live across Model
and Results while that imported capture remains selected.

The chart supports an early 100 ms window, full duration, explicit time bounds,
drag pan, pinch zoom, hover values, keyboard peak selection and up to three aligned
captured-band plots. An off-screen selected reflection is brought into view.

## Filter semantics

A reflection is hidden if **any** of its bounce faces is selected, or belongs to
any selected group. Face/group overlap forms a union. Group membership controls
its inherited face exclusions. Direct sound remains as a reference. Filtered-out
selection is cleared; an empty filtered view retains context and can be restored.
Filtering never edits the saved events, sums path energy, removes a physical wall
or simulates audience scattering. Group labels come from the captured context.
The supplied viewer lacks CAD layer names: its example explicitly uses groups
derived from front-material names, labelled `Material · …`.

## Reference, Haas and representation

When a direct arrival exists, path delay and level are relative to that arrival
and its saved level at the selected band. Without it, display absolute arrival
time and saved path levels; disable Haas and do not invent a direct reference.
The supplied approximate Haas curve is optional and starts off. Its 0–100 ms
extent, 50 ms division and A/B/C/D zones come from the study reference. Candidate
colouring is an interpretation under this criterion, not a universal echo verdict
or an EN compliance test. Outside the recorded curve, no classification is made.

Energy-only synthetic captures receive a clearer line plot, early/full response,
time bounds, hover, pan and pinch. They retain peak-relative energy semantics;
there are no invented individual paths, direct reference, Haas assessment,
calibrated pressure or room audio. Saved individual paths are not silently treated
as a summed impulse/energy response or eligible for energy-response comparison.

Preserve frequency representation per Decision 0024. The HTML export stores band
labels 500/1000/2000 Hz without authoritative bandwidth metadata. Although the PDF
requests octave bands, this import records bandwidth as unspecified rather than
silently claiming octave or third-octave integration/EN conformity.

## Import, provenance and persistence

File → Examples & lifecycle demo → Open Laboratori reflection example opens a
separate study directly in Results. The reference contains 411 saved paths,
7 pairs and 580 native-context faces. Per-path coordinates, face sequence and saved
levels are projected exactly. The embedded fixture omits absolute workstation
paths but retains original MPC/viewer hashes and geometry/material caveats.

The same page stages reflection JSON or supported viewer HTML for review before
opening a separate study. Only embedded JSON is parsed; viewer scripts are never
executed. Original selected bytes are retained as an asset. Bounds, identities,
finite data and context consistency are validated before adoption. Native MPC
binary decoding is not implemented by this reader.

Optional `Run.reflections` is immutable captured data. Scalar placeholders are
never exposed as calculated values; scalar selectors/exports are unavailable.
New imported path runs leave `timeData` false so older readers do not fabricate a
synthetic energy decay from placeholder arrays. Portable studies retain the full
path dataset and provenance; older studies without it remain accepted. Live
surface assignments remain unassigned because source material labels do not
establish the coefficients used for the saved calculation.

## Export and reports

CSV exports individual visible paths with pair, band, direct-reference and
exclusion provenance. SVG/PNG exports name visible bands, Haas state and filters.
3D PNG includes pair, selected path and filtering context. Existing toolbar export
actions route to this captured-path view, not synthetic response generation.

Saved-path report figures explicitly include **all paths; no exclusions; Haas off**.
Use chart exports to communicate the current filtered view. Report headers and
provenance distinguish imported saved data from synthetic fixtures; missing data
is never replaced by fabricated calculations. This is not a calibrated native
result, source-model or material-correspondence qualification.

## Continuous workflow review follow-up

The agent reviewed preparation → captured demo outputs → scenario treatment →
reviewed CAD update → Undo/Redo → comparison/report → portable reopen, and inspected
the saved EASE reference separately. The original captured inputs, scenarios,
assets and saved report definition survived. Imported paths were not represented
as newly calculated treatment results.

The review corrected result-source badges through one shared browser classifier,
and made the specialist inspection command follow the active dataset: saved-path
captures return to the linked echogram without resetting the pair; scalar/energy
captures keep the chart/time inspector. The generic report quantity is Echogram;
its figure and provenance define the actual representation. Production data-kind
classification remains S01-owned rather than inferred from these prototype flags.

A positional responsive CSS rule also hid Tools in Results and View in Model.
It was removed, with pointer checks at 756 CSS px. This is menu accessibility
evidence, not a complete mobile/platform qualification. The workspace review
folder contains 13 actual screenshots, portable demo studies, exported HTML report,
findings and a static gallery. A07/native/scientific task states are unchanged.
