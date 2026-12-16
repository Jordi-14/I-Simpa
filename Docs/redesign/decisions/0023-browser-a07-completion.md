# Decision 0023 — Complete the browser-doable A07 design pass

Date: 2026-12-01 (Europe/Madrid). Candidate: WB-A07-C2.
Status: browser design implementation/review; A07 remains pending.

The user requested all A07 work practical in the browser. Continue the single
Model | Calculate | Results interface and Decision 0022 command placement.
Production authority remains React/Three.js → Python → existing C++ engines.
No native application build, second frontend, workflow preset or quality profile
is introduced by this work.

The browser implements editable definitions, references, validation, file I/O and
synthetic result interactions. Native-only operations have reachable capability
and failure states. An unavailable decoder/solver never generates a substitute
native file, successful mesh, numerical metric, calibrated pressure or room audio.
The distinction is part of the design, not an assertion of completed native parity.

## Model and references

- Groups support empty definitions, membership changes, hierarchy renaming,
  ungrouping and same-family tree drag/drop. Locked members block reorganization.
- Point receivers support description, direction vector, target point, linked
  orientation and a directivity request. Omni is the stock native receiver type;
  cardioid/figure-eight processing is explicitly a future design request.
- Linked orientations resolve current target positions. Missing/degenerate targets
  stay unresolved and block affected active calculations.
- Mappings can be created from physical faces with signed normal offsets. Bound
  domains follow geometry, while missing identities retain the last domain for
  rebind/detach review. Independent planar domains support real exclusion loops:
  area, triangulation, sampling and result-cell clipping honor the holes.
- Fitting zones support cuboids and actual scene-bound regions, an inside point,
  activation and 27-band alpha/lambda/reflection laws. Retained region meshes do
  not add room walls or air Spaces. Explicit conversion to cuboid bounds is named.
- Air Spaces remain automatically detected enclosures, following the user's
  earlier decision. Legacy volume associations use actual detected Spaces;
  fitting definitions cannot be silently associated with air volumes.
- CAD split/merge parent lineage is explicit. Front/rear finish conflicts require
  choices; conflicting properties are not averaged. Bound receiver errors remain
  visible. Unique Space lineage transfers names/noise; uncertain changes preserve
  prior values and require explicit review.
- Legacy placeholders retain original XML/archive bytes. Recreated replacements
  require type/property review and retain an association audit record.

## Geometry and data management

Geometry tools provide open-edge/coincident-face inspection, reviewed duplicate
removal, the existing reviewed DXF route, local ASCII/binary PLY/STL and static 3DS
mesh decoding, unit/up-axis/offset/material/role review and original-byte retention.
External 3DS textures are not fetched. Unprojected source metadata stays in the
original. Current browser budgets are explicit; this is not every exporter variant.
PLY/STL/geometry JSON export actual world geometry. Other native formats and
automatic welding/hole repair/remeshing expose their unavailable adapter state.

Library management adds JSON import/export, reviewed replacement/removal of in-use
materials, project exclusions for removed shared entries and optional browser
library removal. Other scenarios/captures retain embedded definitions. Spectrum
entries support import/export, sparse selected interpolation, duplicate/edit/remove
without silently changing copied source power values.

New queued/captured inputs retain the used material definitions separately from
the live catalog. Catalog updates cannot retroactively change their coefficients.
Legacy captures without this snapshot are identified rather than falsely claiming
that their original default-library version was embedded.

## Calculation and analysis

Selected-method native controls retain SPPS time step, receiver radius, extinction,
Random/Energetic mode, seed, display count, transmission/atmosphere/fitting flags,
per-band/per-source output and intensity/SPL soundmap intent. Classical theory
has its own atmosphere/per-band options. Mesh request fields follow the checked
native UI. These stored requests do not cause the demo executor to run native code.
Signal buses and ordered additional DSP retain source references and imported
processing. Broken memberships have explicit repair actions. Wind/gradient/ground
requests are separated from the supported statistical room estimates.

Parameter studies create independent source trim/delay scenarios in one undoable
input operation and queue captured demo variants. They do not rank a fictitious
optimum or evaluate the parameter changes acoustically in the fixed fixtures.

Result catalog aliases/archives do not rewrite raw captures. Removal preserves
missing report references, and a completed job with a removed capture cannot
pretend its dataset is still available. Native file families are retained with
explicit unavailable readers and original downloads.

Reference CSV requires exactly time/value columns, explicit quantity, receiver,
position, band, units/calibration notes and original provenance. Comparisons guard
project/receiver/position/band context and normalize shape independently; level
traces cannot masquerade as pressure/energy impulse responses.

Chart tools expose captured values, frequency ranges, SVG/CSV/copy, time cursors,
editable user-derived copies and stored metric requests. User edits never replace
raw solver values. Invalid decay fits and unavailable STI/directional/strength
estimators produce no numerical result. Source-audio audition is separate from
unavailable calibrated room convolution/HRTF processing. Optional spatial playback
examples are visibly labelled bounds-only design fixtures, including exported
frames; they are not decoded native trajectories or physical intensity vectors.

## Shared behavior and review boundary

Named camera views include projection/up/eye mode. Interior look uses a fixed eye;
Home/Fit recover orbit navigation. View-side filters preserve front/rear materials.
Custom PNG/JPEG export restores the renderer and stamps active sections.

Editors protect unapplied data, distinguish explicit Cancel, reject stale input
application and keep source/capture provenance. Core small-text colors and focus
outlines are strengthened. Keyboard/menu, compact and 125% zoom-equivalent layout
checks are supporting evidence; they do not establish full WCAG/physical-device
qualification. Headless frame timings are recorded without passing a performance
threshold or substituting for hardware/user sessions.

Preferences offer real layout reset, portable backups and version-checked inactive
project catalog cleanup. The current project cannot be removed there. Shared
chunks stay protected. Missing translations fall back explicitly to English.
The inspection console does not evaluate arbitrary Python; imported extensions
are retained without executing or enabling hooks.

See the [35-family browser register](../reviews/2026-12-01-a07-browser-register.md)
and [walkthrough](../browser-a07-walkthrough.md). Exact current checks, build hashes
and carried evidence are in the prototype `qa/verification.json`.

Formal A07 remains open for representative-user baseline/comparison, complete
candidate acceptance, minimum platform/host/scope review and any resulting design
findings. Native parsers, writers, engines, numerical validity and installed
platform evidence retain their A05/A06/scientific task gates.

## Demo clarification — local equipment region

The industrial example now uses an independent 8 × 4 × 3 m fitting cuboid at
X=8–16, Y=2–6, Z=0–3 m. The whole-hall bound region confused statistical obstacles
with room enclosure. Working-position receivers and the two source markers are
outside the local region. Six wireframe symbols illustrate distributed equipment;
they are renderer-only, not extra acoustic faces, sources, solids or air Spaces.
The hall remains one 2,304 m³ Space. Scene-bound fitting remains available as an
advanced editor operation and is exercised with a separate test fixture.
Existing saved projects remain unchanged; open a fresh industrial example to see
this correction. The walkthrough explains that sound can travel through a fitting
region and sources/receivers may be inside or outside it.

## Fitting spectra and response discovery

Fitting absorption and mean-free-path editors expose explicit selected-band
interpolation, clear and range selection. Only missing selected numeric values
are filled in log frequency, holding endpoint anchors; known values and reflection
law categories remain unchanged. Blanks are editor drafts and must be resolved
before storing the required complete native spectra.

A captured energy echogram is exposed beside scalar quantities even when mapping
surfaces are selected. Its action switches to point receivers and a valid captured
point. This prevents a calculated output being hidden behind a receiver-domain
selector. It never invents response data for scalar-only runs or mapping cells.

## Broader result discovery review

The echogram correction exposed an inconsistent secondary inspector: Charts &
time inspection offered fixed scalar quantities and preferred Total SPL even
when absent from the capture. It now uses the same captured-metric availability
as the main Results toolbar. A previous unsupported quantity falls back to an
available captured quantity; time-only captures explicitly report no scalar
outputs. Copy/export actions require actual available rows. The time inspector
uses captured receiver bands rather than assuming 1 kHz.

The review covers all 31 nonempty combinations of the five browser-supported
outputs over point/mapping/mixed receiver domains, five unsupported output
capability states and six dedicated advanced fixture views. Invalid request
combinations are included defensively in rendered contracts, not endorsed as
runnable requests. Future output types must provide an explicit result destination
or unavailable state. This is agent contract/source review, not full native
calculation or pointer acceptance of every combination.
