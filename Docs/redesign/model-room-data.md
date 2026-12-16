# Model workspace: room data and panel feedback

Recorded 2026-11-27 from review of the Laboratori EASE-model prototype.
These are accepted design requirements. Their web-prototype implementation and
verification scope are recorded below; production scientific, desktop-host and
CAD-revision qualification remain separate work.

Updated after the user's follow-up: keep Move/Copy/Rotate in their current
toolbar positions; require real detachable desktop panels; derive named Spaces
only from multiple detected enclosed air regions; retain the Room Properties
proposal. The protection, color, surface-disable and Custom-material interactions
below are authorized for implementation. The user clarified that any enclosure
face, including an absorptive wall, may be disabled after acknowledging the
opening so a replacement room/enclosure can be built behind it. Calculations
remain unavailable while the enclosure is open.

## Requirements from the review

- Extend the Properties panel's docking and layout behavior to other useful
  panels: project structure, materials, selection worksheet, room data, results
  tables/plots and calculation logs. Preserve one coherent interface and user
  panel state. True multi-monitor use needs independently hosted windows;
  the web prototype currently floats Properties within the browser viewport.
  Keep workspace navigation coherent while working panels, including the 3D
  view, can undock, move between monitors and dock again. Recover windows when
  a monitor disappears, and provide a discoverable layout reset.
- Project Properties must show total enclosed volume and individual named,
  renamable spaces. List each space's volume and allow selecting its boundaries.
  With one detected enclosed air region, show its room volume without a redundant
  multi-space list. With two or more, create **Space 1**, **Space 2**, etc. and
  allow renaming them Theatre, Hall, Corridor, etc. A Space is a distinct enclosed
  air region; groups, floor levels, balconies and fitting zones cannot create
  extra Spaces within one connected air region. Open connections mean a single
  connected region unless the geometry provides an actual closure. Do not infer
  Spaces merely from connected mesh components: internal panels, solids and
  cavities need correct physical classification. Total volume sums the disjoint
  qualified air regions. Preserve names/identities through verified geometry
  updates; detection order must not reset names. Review splits and merges.
  Unqualified/open geometry shows an explicit unavailable state, not a
  bounding-box volume or invented number.

## Resolve the confusing interactions

- Keep Move, Copy and Rotate in the existing toolbar. Sources and point receivers
  are transformable by default. Use **Protect geometry** for imported surfaces,
  on by default. This protection covers geometry-changing commands, including
  transformations, corner edits, deletion and the creation of geometry copies;
  it does not block selection, acoustic-material assignment, naming, grouping or
  view visibility. Do not reuse the prototype's general lock, which also blocks
  picking and material edits. Enforce protection in the authoritative command
  layer, consistently across handles, Properties, worksheet and API commands.
- Turning Protect geometry off enables supported face/assembly transformations
  and a **Corners** table with world X/Y/Z coordinates. Work with logical CAD
  surfaces rather than display triangles. Show the editable state clearly.
  Reflector/panel assemblies should transform together rather than requiring
  separate operations on each side of an object. Newly authored freestanding
  acoustic panels may start editable; imported surfaces remain protected.
- Make this permission directly discoverable in **Edit selection → Editable
  geometry**, with per-surface checkboxes and one atomic header toggle for all
  selected physical surfaces. It controls the same state as Protect geometry,
  with the checkbox checked when edits are allowed. Mixed-state batches remain
  explicit and object locks prevent partial application. Also expose the
  permission in a selected surface's context menu. Right-clicking an already
  selected surface behind another face must retain that selection and target
  its commands, rather than selecting the front face again.
- Shared boundary corners should remain joined where the supported edit can
  maintain valid adjacent faces. Preview all affected geometry; never silently
  detach adjoining walls or weld unrelated coincident panel vertices. Unsupported
  edits must disclose the resulting gaps/nonplanarity rather than invent a
  repair. Validate the committed candidate, highlight new defects and make the
  whole edit one undoable command. Expensive topology checks belong at candidate
  validation/commit rather than every pointer movement. Mixed protected/editable
  selections must not be partially transformed without a clear selection action.
- Record local geometry overrides for the next CAD update. Incoming CAD changes
  to a locally edited surface require explicit reconciliation under Decision
  0001. Complex architectural authoring retains the external CAD workflow.
- Separate grouping from acoustic assignment. A CAD layer supplies organization;
  a material supplies acoustic properties. Initial mapping by layer is a
  convenience, not a permanent dependency. Changing group membership must not
  silently change a face's material.
- Use one labelled, two-way **Color by: Material | Group** control in the viewport.
  Material is the default, using natural finish colors; Group uses distinct
  categorical colors, starting with imported CAD layer colors where available
  and a stable fallback palette otherwise. Changing color mode changes no
  acoustic assignment or physical state. Keep selection/hover and disabled-state
  indicators understandable in either mode. The hierarchy and legend identify
  each color; nested groups have explicit color inheritance/overrides.
  The current prototype has neither this control nor original DXF color metadata.
- Do not show **In calculation** for faces. Use **Disable surface** as a separate
  acoustic-geometry operation from the eye's **Hide** action. Disabled geometry
  remains in the project and can be re-enabled, inspected and undone. Keep
  sources, receivers and fitting zones' inclusion language object-specific.
- Before disabling surfaces, evaluate the candidate acoustic domain. A standalone
  reflector may deactivate without a prompt if the enclosure remains valid.
  Newly open boundaries, deleted air regions or merged/split Spaces need an
  impact preview: affected Spaces and new openings highlighted, explicit Cancel
  and confirmation, followed by one undoable change. Returning the object to its
  original state must restore its qualified associations where possible.
  Confirming an open model does not qualify it for a method requiring enclosure;
  enforce actual method prerequisites at calculation time. Unknown closure status
  cannot be represented as a passed check. Do not add confirmations to every
  ordinary panel toggle.
- The user's clarified rule takes precedence over the earlier backing-material
  proposal: a **freestanding two-dimensional, two-sided panel** disables directly;
  an **enclosing face** may also be disabled, regardless of its material, after
  reviewing and confirming the resulting opening. Keep that acknowledged open
  state editable so replacement geometry can close a space behind the old wall.
  Do not force a material substitution or forbid the operation. A wall assigned
  absorber coefficients remains an enclosing face; a material name, color or
  double-sided display setting must not reclassify it as a standalone panel.
  Changing only a wall's finish remains an ordinary material-assignment operation.
  Re-enabling the wall or completing the replacement enclosure rechecks closure
  and restores closed-room calculation availability once the model is valid.

## Room Properties entry point

Provide a persistent Room Properties action in Model, available with or without
object selection and hostable in the shared docking system. Select Whole project
or a named space. Organize the panel around:

1. Geometry: qualified volume, boundary surface area, floor area with a clear
   definition, closure status and boundary selection.
2. Materials/absorption: areas per assignment, band absorption totals/averages,
   missing assignments and data references.
3. Reverberation: Sabine and Eyring tables/curves by band, chosen assumptions,
   atmosphere and geometry/material revision. These are statistical estimates,
   distinct from a simulation-derived receiver decay result. Calculate per
   qualified Space; do not average separate Spaces' RTs into a purported project
   RT. The Whole project scope may show totals and a per-Space comparison.
4. Background noise: editable band spectrum per space/project default, with
   explicit receiver overrides, units, weighting and source/reference. This is
   an input, separate from predicted noise from modeled sources. Changes must
   reach applicable intelligibility/post-processing calculations.
5. Environment: temperature, humidity, pressure and applicable air-absorption
   assumptions, shared with simulation setup rather than duplicated state.

Use existing scientific code and preserve its parameter meaning. Support quick
room review without forcing a particle-tracing run; do not label synthetic demo
curves as Sabine/Eyring estimates. Check volume/geometry prerequisites explicitly.

The accepted refresh behavior is manual for derived absorption and RT estimates:
**Calculate** initially, then **Changes have happened · Recalculate** after
relevant input edits. Clearly label any retained previous numbers. Cache per
Space and ignore changes that the calculation does not use. Geometry closure,
volumes and input fields stay live; an open enclosure immediately invalidates
old estimates and blocks new closed-room calculations. Noise includes selected
band interpolation with project inheritance/Space overrides. The precise web
behavior and its verification are recorded in
[the band and refresh review](model-picking-input-and-bands.md).

## Material editor parity

Use **Library | In use | Custom** tabs within the existing Materials browser.
Library exposes reference datasets. In use is the assigned-material view across
both origins; it is not a second copy of each definition. Custom contains editable
user-created/imported materials, with **New material** and **Duplicate to Custom**
actions and an empty state that leads directly to creation. Use the same details,
band table and curve presentation, adding editing controls for custom definitions.
Creating a material must not silently assign it to the current selection.
Used definitions and revisions must be retained with the project/frozen runs so
editing a user-library record cannot silently rewrite past studies.

Stock I-Simpa has Reference and editable User databases, new/copy material and
CATT/Odeon imports, band absorption/scattering, reflection law, transmission loss,
side behavior, display color and descriptive/reference fields. Preserve these
operations in Materials, including editable band tables and curves, duplicate,
data provenance and validation. The checked-out appconst.xml has 12 reference
entries, primarily default/ideal absorption examples; it is not a comprehensive
manufacturer catalog. The web prototype's six materials are illustrative.

## Traceability

Relevant parity groups: P03, P07–P08, P11–P13, P15–P23, P28–P29 and P33 in
[legacy-parity.md](legacy-parity.md). Evidence: stock
[project database](../project_database.rst), [scene properties](../tab_scene.rst),
[TCR configuration](../code_configuration_TCR.rst),
[CTR implementation](../../src/ctr/TC_CalculationCore.cpp) and
[reference database](../../src/isimpa/resources/appconst.xml).

## Acceptance cases to add to the design walkthrough

These cases remain subject to the design and production qualification gates.
Web-interaction and geometry-test evidence is recorded separately below; no
prototype check qualifies native engine export, CAD revision or desktop release.

| ID | Check |
| --- | --- |
| ROOM-01 | A protected imported wall remains pickable and accepts material/group/name edits; Move/Copy/Rotate, corner edits and deletion respect geometry protection through every editing route. |
| ROOM-02 | Unlock a reflector assembly, transform it, edit supported logical corners and undo atomically; protected objects in mixed selections never move silently. |
| ROOM-03 | A boundary-corner edit previews affected adjoining faces; valid joins remain intact, new gaps/nonplanarity are identified, and no unrelated coincident panel is welded. |
| ROOM-04 | Disable a standalone panel without unnecessary confirmation; Hide remains display-only; re-enable and undo restore the object. |
| ROOM-05 | Disable an enclosure face or partition: preview new holes or merged/split Spaces; Cancel preserves the project; confirmed open geometry cannot pass a closed-room method's prerequisites. |
| ROOM-06 | Disable an enclosing absorptive wall, acknowledge the opening and retain an editable open state. Do not force a backing-material change. Closed-room calculations stay unavailable until re-enabling the face or closing replacement geometry; compatible direct/free-field previews use their own prerequisites. |
| ROOM-07 | Detect one vs multiple actual enclosed air regions; only the latter creates Space 1, Space 2, etc.; renamed spaces survive verified save/reopen and CAD revisions, with explicit split/merge review. |
| ROOM-08 | Toggle Material/Group colors, including CAD colors and fallback colors, without changing assignments, selection, geometry, visibility or inclusion. |
| ROOM-09 | Create/duplicate/edit a custom material in the three-tab browser, assign it and find it In use; library edits preserve project and historic run definitions. |
| ROOM-10 | Undock panels into actual desktop windows, move across monitors, re-dock and recover a missing monitor without losing selection/query or essential controls. |
| ROOM-11 | Find per-Space Sabine/Eyring, geometry and noise inputs in Room Properties; distinguish an input noise spectrum, a statistical estimate and a simulated result; invalid geometry never yields invented metrics. |
| ROOM-12 | Reimport CAD after a local surface edit and explicitly reconcile the local override, preserving unrelated acoustic assignments, names and historic evidence. |

## Implemented prototype and its qualification boundary

The sibling `web-prototype-v2` implements geometry-only protection, editable
world corners, Material/Group display colors, a Library/In use/Custom material
browser, Room Properties, renamable detected Spaces, geometry-impact review,
and shared dockable panels. Browser popout windows share the same React/store
state and retain their DOM containers; docking does not create another project.
Drafts and selection remain shared. Browser popup permissions and physical
multi-monitor/platform behavior require user testing; this is not A06 desktop
host qualification.

The EASE fixture has 565 enclosure faces and seven separate two-sided panels.
The planar boundary check finds one enclosed air region of approximately
**3,672.008 m³**. It splits edge T-junctions and joins half-face wedges to find
bounded air cells, including adjacent spaces sharing a partition. Open and
nonplanar/ambiguous boundary states make volume/RT unavailable and block every
demo-run entry point. New openings are shown in red before confirmation. Hide
does not affect enclosure or inclusion. An inactive face stays available to
re-enable. Protection is checked in editing commands, independently of material
and visibility editing. Local geometry edits are marked, but production CAD
reconciliation remains pending.

This check uses a 0.01 mm coincidence tolerance. It is not a full solid/mesh
validator: general intersections, nested air/solid interpretation, arbitrary CAD
repair, portals and production method qualification are not established. Nested
enclosures are flagged for classification rather than counted as extra air.
The production geometry service must qualify these cases through the existing
contracts, importer/mesher and real-engine gates.

Room Properties shows geometry, exposed material areas, Sabine/Eyring preview
estimates, stored background-noise inputs and shared environment inputs. Preview
RT uses the existing CTR form `0.163 V/A`: Sabine uses `ΣSα`, Eyring uses
`−S ln(1−mean α)`. Exposed panel area counts the applicable sides. These third-octave
diffuse-field estimates exclude atmospheric absorption and are separate from
synthetic receiver results and native TCR/SPPS runs. They do not qualify engine
equivalence. Background noise is an editable input; no STI/noise-prediction
calculation has been introduced. Custom material definitions/revisions are
stored in project JSON and captured run snapshots; a browser-local catalog
supplies new projects without overwriting existing project definitions.

Prototype evidence and reproducible commands live in
[web prototype README](../../../web-prototype-v2/README.md) and
[user test guide](../../../web-prototype-v2/TESTING.md). Geometry fixtures cover
analytic volume, multiple rooms, a shared partition/merge, open boundaries,
two-sided panels and the real EASE fixture. Browser checks cover editing,
deactivation, custom materials, room inputs, shared windows and persistence.

### Recorded verification, 2026-11-27

TypeScript and the self-contained production build pass. The preceding Model revision
[verification record](../../../web-prototype-v2/qa/verification.json) records
**123 automated checks**: 12 geometry contracts, 36 Model workflows, 17 shared
window workflows, 16 retained right-drag controls, 11 cube-lettering checks,
14 EASE-source/triangulation checks and 17 offline checks. Source and standalone
bundle hashes were verified. Browser checks used isolated Chrome, including
separate windows and file-origin/offline use.

These checks provide web-prototype evidence for ROOM-01/02/04/05/06/08/09/11 and
parts of ROOM-03/07/10. They do not complete the production acceptance cases:
general CAD/B-rep corner operations, real reimport/Space lineage (ROOM-12),
full intersections/solid classification, native engine equivalence, all legacy
bands/imports, physical trackpad and multi-monitor behavior, accessibility and
packaged desktop/platform qualification remain pending. Existing calculations
and historic results retain their captured inputs when the editable model is
opened or revised. The earlier browser revision blocked all new calculations
on open geometry. Decision 0010 narrows current preflight to the selected method;
closed-room calculations remain blocked while direct/free-field previews can
use coordinate/surface geometry. Earlier recorded checks are historical evidence.

The subsequent [receiver hierarchy review](receiver-hierarchy.md) restores 66
EASE audience-area receivers, separates receiver domains and corrects unchanged
seed listener positions to the original EASE frame. The current verification
record supersedes the earlier 123-check count for that expanded revision.

The [picking/input/band review](model-picking-input-and-bands.md) supersedes
the six-band prototype limit and centered review dialog: 27 third-octave bands,
explicit selected-band interpolation, persistent wide opening diagnostics,
nonmodal review, scroll-to-zoom and direct project display-color editing.
Old six-band custom values migrate sparsely; missing data stays explicit.

### Material reference refresh, 2026-11-28

The browser library now includes all 11 supplied Laboratori EASE absorption
curves from the project's Material provenance.json, checked against Material
curves.csv. The original 21 coefficients (100 Hz–10 kHz) are retained exactly;
the six outer third-octave bands repeat the nearest endpoint. Scattering 0.10
is a labelled assumption. Default concrete/gypsum/audience/rockwool/timber IDs
now refer to those named datasets, and new baseline reflectors use Reflector.
Shoebox floors use the timber reference. This improves example coefficients;
it does not establish full original EASE face/material assignment equivalence
or independent laboratory validation. An unused legacy glazing example remains
explicitly illustrative for older prototype studies. Numerical data checks and
the build pass; browser workflow evidence is carried from previous revisions.
