# Human acceptance — step by step

Date: 2026-12-03 (Europe/Madrid).

- Use the supplied acceptance copy, never your only project file.
- A pass means you performed the action and observed the expected result. A planned control, retained XML, or unavailable calculation is not a pass.
- Record the first unexpected result, the step number, actual result and a screenshot. Mark it Failed; use Blocked when a required file, device, host or calculation prerequisite is unavailable.
- Browser design acceptance, legacy feature parity, scientific validation and installed desktop acceptance are separate decisions. No feature removal is approved by accepting the browser layout.
- Do not accept a room parameter just because a number appears. Check units, source/receiver scope, frequency, captured inputs and quality status.

Record each required case as **Pass**, **Fail** or **Blocked**. Human acceptance is pending until you perform the tests. The browser recorder is in **Help → Human acceptance**. It pins observations to the served frontend hash and exports your actual observations; it never marks a case passed automatically.

## H01 — Open a protected test copy

**Where:** File → Open project…

**Why it is here:** File owns the project and its saved history; Model, Calculate and Results are workspaces within that project.

1. Open Acceptance study.isimpa from the supplied review folder.
2. Confirm the project title, Baseline scenario and existing captured runs.
3. Save as Human acceptance.isimpa. Reopen that copy and verify that the original file was not replaced.

**Expected:**

- The project, geometry, material assignments, sources, receivers and captured results are present.
- The saved copy opens without starting a calculation. No original file is overwritten.

**Coverage:** P02, P35

## H02 — Find and select objects

**Where:** Model → Project structure

**Why it is here:** Project structure is the hierarchical object list. Properties edits the current selection; Edit selection is a separate worksheet for bulk edits.

1. Expand Surfaces, Sources and Receivers. Select a face, then a different face.
2. Use Command/Ctrl to toggle another object, and Shift to remove it.
3. Use the arrow keys to navigate visible objects. Expand and collapse groups with Right/Left.
4. Open and close Edit selection, then switch between a group and a face.
5. Store a selection from Tools → Store selection set; select something else and restore it.

**Expected:**

- A plain click replaces the previous selection. Modified selection works consistently in the list and 3D view.
- The worksheet stays open or closed independently of the selected object. Restoring a set selects the original identities.

**Coverage:** P03, P07

## H03 — Inspect the model without changing it

**Where:** Model → viewport controls / View

**Why it is here:** Viewport controls change your view. They are separate from physical geometry editing and acoustic activation.

1. Pan with two fingers, pinch to zoom and right-drag to orbit. Release a stationary right click to open the context menu.
2. Use cube faces, edges and corners. Switch between perspective and orthographic.
3. Choose a surface behind another using Choose behind. Confirm its properties and open its context menu.
4. Use a section, including an inclined plane, and flip its retained side.
5. Toggle lines, face sides, grid planes, normal arrows, source aiming and split views.
6. Save and restore a named view, then export an image with explicit dimensions.

**Expected:**

- Orbit feels centred on the model. Pinch does not pan. Right-drag never opens a context menu.
- Cube labels stay printed on the faces. Section controls do not cover the model. Choose-behind feedback is visible only in that mode.
- None of these operations changes acoustic inputs or historical results.

**Coverage:** P08, P09, P10

## H04 — Edit and interpolate acoustic inputs

**Where:** Model → Materials / Project data → Library management

**Why it is here:** Application references are immutable; user definitions belong to the study. Assignment and replacing every use are different operations.

1. Copy a reference material, rename it and change absorption at 125 Hz and 4 kHz.
2. Clear some intermediate and upper band cells, select them, then interpolate. Check that empty upper bands hold the nearest known value.
3. Assign the material to one face and then a group. Undo and redo.
4. Edit scattering, reflection law, transmission/loss, reference text and display colour.
5. Create or import a reusable spectrum. Assign it to a source and receiver noise, then edit the shared definition.

**Expected:**

- All native bands are available. Interpolation only fills selected blanks. Invalid coefficients are rejected atomically.
- References stay unchanged. Assigned user spectra retain object power/attenuation according to the chosen assignment rule.
- Undo restores the whole operation, and existing runs retain their captured materials.

**Coverage:** P03, P11, P12, P13

## H05 — Create and reposition sources

**Where:** Model → Create → Source / Source line / Import sources

**Why it is here:** Sources are emitters. Move, rotate and copy apply to actors; protected room faces require a separate explicit edit decision.

1. Create a source manually; place another in 3D.
2. Generate a source line and import the supplied source-layout.csv.
3. Set a group, sound power, attenuation, delay, spectrum and directivity. Import a native balloon from your existing library if available.
4. Numerically rotate a source about an arbitrary axis, then undo. Copy and deactivate one source.

**Expected:**

- Aiming rotates with the source. Imported coordinates and units are respected.
- Generation is one undoable operation. Model activation and calculation-only source scope remain separate.

**Coverage:** P14, P15

## H06 — Create receivers and mapping surfaces

**Where:** Model → Create → Point receiver / Point receiver array / Mapping surface

**Why it is here:** Point receivers capture responses and echograms; mapping surfaces sample a spatial region. They are not room boundaries.

1. Create a point receiver and a rectangular receiver array.
2. Link one receiver's orientation to a source, move the source, then detach the link.
3. Create a triangle and an irregular planar quadrilateral. Enter the final coordinate last and inspect planarity completion.
4. Change mapping spacing and an exclusion hole. Create a scene-bound receiver and rebind it to another reviewed surface.

**Expected:**

- Point positions and aiming persist. Deleted or missing orientation targets are explicit.
- A free coordinate only autocompletes when the other coordinates determine a unique plane. Degenerate constraints allow manual completion.
- Mapping holes do not remove room walls. Scene and plane receiver semantics remain distinct.

**Coverage:** P16, P17, P18

## H07 — Review boundaries, regions and room estimates

**Where:** Model → Properties / Project data → Room Properties

**Why it is here:** A fitting region models distributed obstacles inside air. A closed air space comes from enclosure geometry; a region marker does not close an opening.

1. Inspect a fitting zone's bounds, absorption, mean free path and activation.
2. Inspect named enclosed spaces, their individual volumes and whole-project total.
3. Change a material; verify that statistical estimates become stale and recalculate explicitly.
4. Disable a thin internal panel. Then try disabling a room wall without acknowledging the open volume.
5. Acknowledge the wall opening, verify calculation blocking, and undo it.

**Expected:**

- Thin panels deactivate without an enclosure warning. Opening a room boundary needs acknowledgement.
- An open active enclosure cannot be calculated. Undo restores the prior state.
- Statistical Sabine/Eyring values remain distinct from particle-response RT fits.

**Coverage:** P19, P20, P21

## H08 — Review geometry import and update

**Where:** File → Import geometry / Update geometry

**Why it is here:** Geometry update reconciles external CAD changes with existing study identities; it must not silently restart material assignment or rewrite historical runs.

1. In separate test projects, preview the supplied geometry formats and ZIP/NODE bundle.
2. Check dimensions, units, up axis, origin and winding before applying.
3. On a study copy, update with unchanged geometry and verify materials, sources and receivers.
4. Review a split, merge or ambiguous parent explicitly. Try applying a stale preview and cancel another preview.
5. Export selected and full geometry in the supported formats.

**Expected:**

- Transforms are visible in preview and match the applied model. Invalid/unsupported input reports a concrete reason.
- Ambiguous lineage and conflicting materials require a decision. A failed or cancelled revision changes nothing.
- One Undo restores the prior geometry and references. Historical results keep their captured geometry.

**Coverage:** P01, P04, P05, P06

## H09 — Choose the calculation and its inputs

**Where:** Calculate → Outputs → Sources and receivers → Method → Bands

**Why it is here:** Outputs express what is wanted; compatible outputs can share one run. Method settings tune how the selected engine calculates them.

1. Choose point energy responses and surface sound level. Clear the actor scopes, then select exactly Review source and Hall source, both point receivers, and the stalls, balcony and hall mappings.
2. Exclude one source only for this calculation. Select two sources and verify the combined-run explanation.
3. Select octave centres, then a small continuous set of third-octave bands.
4. Inspect Random/Energetic mode, duration, time step, extinction threshold, receiver radius, atmospheric loss, transmission and fitting settings.
5. Inspect mesh constraints and the captured mesh information.
6. Use Tools → Meshing → Generate mesh only; inspect the actual tetrahedral cells and mesher log without creating an acoustic job.

**Expected:**

- Only selected Model-active actors reach the requested calculation. Two selected sources create one combined incoherent energy result.
- Band availability comes from the actual method. Unsupported methods or prerequisites are explained, not assigned dummy output.
- Settings reach the captured inputs and remain available after reopening.

**Coverage:** P22, P23, P24

## H10 — Run, cancel and inspect failures

**Where:** Calculate → Run / Calculations

**Why it is here:** The activity panel owns long-running jobs and logs, while each run captures its inputs independently of later edits.

1. Run a small real calculation and watch preparation, progress and completion.
2. Start a longer run and cancel it. Inspect the retained state and logs.
3. Try an invalid input or open enclosure; verify the actionable error.
4. Retry using captured inputs, and separately retry from current inputs where offered.
5. Open Run actions and export the logs. Archive a completed run, enable Show archived / removed runs, and restore it. Remove a disposable run from the list; verify that its original evidence survives save/reopen and Undo.

**Expected:**

- Progress never implies success before output validation. Failed, cancelled and interrupted runs remain distinguishable.
- Retries state which input snapshot they use. Logs remain accessible and no unrelated run is deleted.
- Captured retry has a new run identity and the parent input hash. Run current setup uses the active scenario and Calculate selections. Removing a run referenced by a saved comparison/report is rejected.
- A newly created run, and a run completing after a save, mark the study modified until the new evidence is saved.

**Coverage:** P25, P26

## H11 — Inspect actual results and derivations

**Where:** Results → Captured run → Output / Scope / Frequency

**Why it is here:** Results uses frozen run data. Scalar levels, time responses, statistical tables and derived parameters have different units and prerequisites.

1. Inspect the point echogram and Schroeder decay; choose EDT, T20/T30, C50/C80 and a custom window.
2. Inspect available lateral/strength parameters and read unavailable reasons.
3. Inspect a 2D and 3D map. Click a patch and verify its receiver, group, coordinates, spectrum and source positions.
4. Set a manual legend range, change frequency and surface, and confirm the range stays manual.
5. Select several mapping groups, then inspect stalls separately from the balcony.
6. Derive a single-band C50 or T20 surface map. Inspect unavailable cells and units.
7. In the separate Legacy comparison room.proj fixture, run classical theory and inspect its separate map, point and room quantities. A diffuse-field calculation across independently enclosed spaces must be rejected, not assigned one RT.
8. Open historical tables and native recorded motion in Result catalog.
9. Toggle Cell contours. In recorded motion or 3D surface playback, record a displayed view and inspect the exported video and provenance sidecar.

**Expected:**

- Only captured/derived outputs appear. Switching output reloads its values. Time bins are not presented as individual reflections.
- Broadband sums energy before deriving values. Continuous ranges reject missing interior bands.
- Seconds and percentages are not converted to dB. Unreliable parameters remain unavailable with reasons. Raw files stay unchanged.

**Coverage:** P27, P28, P29, P30

## H12 — Compare, report and preserve the study

**Where:** File → Scenarios / Results → Compare / Report

**Why it is here:** Scenarios isolate input alternatives; comparisons must establish compatible quantities and observation support before showing B−A.

1. Duplicate Baseline, change one material and one source setting, then run it.
2. Inspect changed inputs; compare maps with shared groups, frequency and colour scale.
3. Compare receiver responses and valid acoustic metrics. Try different receiver locations and incompatible quantities.
4. Export a report and CSV values. Open the report offline and inspect its captured input identifiers and units.
5. Save the complete .isimpa study. Reopen it and restore scenarios, runs, comparison setup and saved plots.

**Expected:**

- B−A appears only where measurement support, units, calibration and bands permit it. Contextual comparisons do not pretend to be same-seat differences.
- The report and reopened study reproduce the selected captured data. No original project or historical capture has been overwritten.

**Coverage:** P31, P35

## H13 — Review tools, language and panel behaviour

**Where:** Tools / View / Help

**Why it is here:** Reusable application tools belong in Tools; View controls presentation; Help includes learning and acceptance, not acoustic model inputs.

1. Run a read-only Python utility, then a validated undoable model edit. Inspect a deliberate script error.
2. Review each installed plugin's dependencies before claiming it works in the new host.
3. Change language and return to English. Verify that object names, scientific IDs and stored numeric values do not change.
4. Dock Properties left and right, float it, resize it and open it in a separate window. Close the window and reset the layout.
5. Repeat with an unapplied draft. Verify that closing cannot silently discard it.
6. Export this acceptance record, including failures and blocked cases.
7. Register a read-only before/after hook, explicitly trust it for this session, and inspect its output. Reopen in a fresh service: the imported code must not become automatically trusted.
8. Open Help → Offline reference manual and Help → About I-Simpa; verify that the build hashes match your acceptance export.

**Expected:**

- Script errors are explicit, invalid edits do not partly apply, and libsimpa imports use the actual native module.
- Panel moves preserve selection, drafts and camera state. Monitor-loss and OS integration require a separate installed-host session.
- Language changes are presentation-only. Missing translations fall back to English.

**Coverage:** P32, P33, P34

## Complete preservation appendix

These 246 cases remain required. An outstanding implementation or desktop dependency is a blocked case, not an accepted removal.

### P01 — New project and simple room

Route: File → New / Create → Rectangular room; blank import now uses the same reviewed intake

Outstanding boundary: Human/stock GUI confirmation and optional further authoring tools remain unqualified.

- [ ] P01.01 — Blank and dimensioned rooms
- [ ] P01.02 — preserve units
- [ ] P01.03 — create actors
- [ ] P01.04 — run/save/reopen
- [ ] P01.05 — no mandatory objective wizard.

### P02 — Project lifecycle

Route: Native .proj/.isimpa Open, separate saves, Recent and Recovery

Outstanding boundary: Browser downloads do not qualify desktop Save-to-existing-file, Save Copy, file associations or OS paths.

- [ ] P02.01 — Open old files
- [ ] P02.02 — separate copy
- [ ] P02.03 — Save as
- [ ] P02.04 — recent missing target
- [ ] P02.05 — cancel dirty/unapplied edits
- [ ] P02.06 — recovery
- [ ] P02.07 — exact identity after reopen.

### P03 — Undo and redo

Route: Authoritative native edit history, including scenario ownership

Outstanding boundary: Undo coverage for unbound edits and desktop focus still need qualification. Text-field undo must stay local.

- [ ] P03.01 — Atomic valid edits
- [ ] P03.02 — invalid batches
- [ ] P03.03 — redo
- [ ] P03.04 — saved/dirty agreement
- [ ] P03.05 — undo across scenarios
- [ ] P03.06 — protect unapplied drafts
- [ ] P03.07 — typing undo.

### P04 — Geometry import formats and options

Route: Geometry tools → static 3DS appearance, ASCII/binary PLY with native layers, STL, POLY/NODE bundles, units/axes/origin/winding

Outstanding boundary: External exporter and texture-variant corpus qualification remains required; unsupported content is explicit.

- [ ] P04.01 — Separate fixtures for 3DS, PLY ASCII, PLY binary, POLY, STL ASCII/binary
- [ ] P04.02 — units, axes, origin, normals, texture/groups, unsupported content, cancel and failed import.

### P05 — Geometry export formats

Route: Geometry tools → PLY/MAT.PLY, STL, POLY, MESH, NFF, BIN/CBIN, ASC and JSON exports

Outstanding boundary: Cross-application fixture qualification and documented per-format limits remain required.

- [ ] P05.01 — Each old output format
- [ ] P05.02 — coordinates, units, groups/material tags
- [ ] P05.03 — selected/all geometry
- [ ] P05.04 — supported roundtrip and explicit format limits.

### P06 — Safe scene replacement and CAD revisions

Route: Reviewed geometry replacement, partial planar bindings and explicit receiver/region rebind

Outstanding boundary: Deformed/non-coplanar partial correspondence needs an explicit binding decision; no geometric guess is made.

- [ ] P06.01 — Unchanged/changed/new/removed/split/merged/ambiguous surfaces
- [ ] P06.02 — explicit conflict decisions
- [ ] P06.03 — keep materials/actors/settings/assets
- [ ] P06.04 — stale/cancel rollback
- [ ] P06.05 — one Undo
- [ ] P06.06 — old run geometry intact.

### P07 — Selection and hierarchy

Route: Project structure, empty typed groups, Choose behind, selection sets and Select Similar

Outstanding boundary: Full selection corpus and stock-UI usability observations remain unqualified.

- [ ] P07.01 — Plain replaces
- [ ] P07.02 — Command/Ctrl toggles
- [ ] P07.03 — Shift removes
- [ ] P07.04 — Choose behind
- [ ] P07.05 — group/face scope
- [ ] P07.06 — create/rename/ungroup/reparent
- [ ] P07.07 — empty groups
- [ ] P07.08 — stored selections
- [ ] P07.09 — keyboard tree traversal.

### P08 — Viewport modes and navigation

Route: Printed cube, projection/section, split/named/interior views, face/line/grid modes and original 3DS appearance

Outstanding boundary: Physical input/device/window and broad source-appearance qualification remain pending.

- [ ] P08.01 — Perspective and orthographic
- [ ] P08.02 — printed cube faces/edges/corners
- [ ] P08.03 — pan/orbit/zoom
- [ ] P08.04 — fixed-eye interior
- [ ] P08.05 — face outside/inside/none
- [ ] P08.06 — original/material/group color
- [ ] P08.07 — all/contour/no lines
- [ ] P08.08 — XY/XZ/YZ grids
- [ ] P08.09 — mesh visibility.

### P09 — View image export

Route: Named views → explicit width/height; PNG/JPEG/BMP image export

Outstanding boundary: Browser/physical display and bitmap-format corpus qualification remains open.

- [ ] P09.01 — PNG/JPEG/BMP
- [ ] P09.02 — requested dimensions
- [ ] P09.03 — complete intended view/section/legend
- [ ] P09.04 — restore camera and renderer after export
- [ ] P09.05 — clipboard.

### P10 — Surface membership and normals

Route: Geometry tools → normals/reversal; Properties → surface protection and acoustic activation

Outstanding boundary: Full automatic repair and nonmanifold external-exporter qualification remain open.

- [ ] P10.01 — Inspect orientation
- [ ] P10.02 — normal arrow visibility
- [ ] P10.03 — selected-face/group reversal
- [ ] P10.04 — move faces to groups
- [ ] P10.05 — duplicate/degenerate diagnostics
- [ ] P10.06 — undo
- [ ] P10.07 — no silent topology repair.

### P11 — Material assignment

Route: Face/group assignments and native material sidedness, replacement, drafts and geometry-transfer review

Outstanding boundary: Independent rear material recipes need an explicit engine capability; native 1.4 sidedness is per material plus face winding.

- [ ] P11.01 — Face/group and mixed assignments
- [ ] P11.02 — front/rear semantics
- [ ] P11.03 — assign versus replace all uses
- [ ] P11.04 — pending edits
- [ ] P11.05 — engine input reaches intended material
- [ ] P11.06 — save/reopen/update preserves it.

### P12 — Materials and library operations

Route: Native reference/user libraries, create/copy/rename/import/export/remove; material spectra, transmission, metadata and density/resistivity

Outstanding boundary: Installed library locations and broad external format qualification remain pending. SPPS does not substitute physical metadata for spectral boundary coefficients.

- [ ] P12.01 — Reference/user library separation
- [ ] P12.02 — create/copy/rename/import/export/remove
- [ ] P12.03 — absorption/scattering/reflection law
- [ ] P12.04 — transmission/loss/side
- [ ] P12.05 — density/resistivity
- [ ] P12.06 — references
- [ ] P12.07 — usage
- [ ] P12.08 — missing-band interpolation
- [ ] P12.09 — preserve unsupported native fields.

### P13 — Power and noise spectrum libraries

Route: Project data → Library management → Spectra; copy/edit/import/export/assign and shared-reference update

Outstanding boundary: Broad spectrum-format/corpus and installed library-location qualification remains open.

- [ ] P13.01 — Create/copy/import/assign source and noise spectra
- [ ] P13.02 — per-band/global/weighted values
- [ ] P13.03 — attenuation versus emission power
- [ ] P13.04 — blank ends and interior interpolation
- [ ] P13.05 — owned copies and shared references.

### P14 — Sources and generation

Route: Manual/3D/line/import sources; numeric arbitrary-axis move/rotation/copy; independent activation/scope

Outstanding boundary: Direct-manipulation and device ergonomics require human acceptance.

- [ ] P14.01 — Create manually or in 3D
- [ ] P14.02 — line generation
- [ ] P14.03 — coordinate/layout import
- [ ] P14.04 — group creation
- [ ] P14.05 — translation/rotation/duplication
- [ ] P14.06 — activation
- [ ] P14.07 — atomic generation and undo.

### P15 — Source directivity and excitation

Route: Source directivity import; reusable user/application balloon copy/export/assignment

Outstanding boundary: Full excitation/signal processing and external directivity-format coverage remain open.

- [ ] P15.01 — Omni/unidirectional/plane/balloon
- [ ] P15.02 — imported directivity asset
- [ ] P15.03 — source aiming and delay
- [ ] P15.04 — spectrum/power
- [ ] P15.05 — preserve source reference and unavailable provider assets
- [ ] P15.06 — explicit unsupported model.

### P16 — Point receivers and arrays

Route: Point/line/grid creation; precise position, rotation/copy/group; consistent vector/target/source modes

Outstanding boundary: Full input and stock-UI corpus qualification remains required.

- [ ] P16.01 — Single/line/grid receiver creation
- [ ] P16.02 — translation/rotation/copy
- [ ] P16.03 — precise coordinates
- [ ] P16.04 — group membership
- [ ] P16.05 — coordinate conventions
- [ ] P16.06 — undo and save/reopen.

### P17 — Receiver orientation, directivity and noise

Route: Recorded GAP lateral/source channels, actual noise spectra and consistent orientation modes

Outstanding boundary: Current-standard STI and broader directional scientific validation are not inferred from historical files.

- [ ] P17.01 — Omni/directional receiver
- [ ] P17.02 — fixed vector/target/linked source
- [ ] P17.03 — moved or deleted target
- [ ] P17.04 — noise spectrum inheritance
- [ ] P17.05 — save/reopen without resetting retained fields.

### P18 — Mapping receiver types and bindings

Route: Authored polygon/holes, scene-bound receiver create/rebind, native clipped results

Outstanding boundary: Improved polygon-aware native estimator and full receiver binding corpus remain open.

- [ ] P18.01 — Legacy scene versus plane receivers
- [ ] P18.02 — three-point rectangle and authored triangle/quad/polygon
- [ ] P18.03 — planarity
- [ ] P18.04 — spacing
- [ ] P18.05 — disabled state
- [ ] P18.06 — scene-face binding/offset
- [ ] P18.07 — broken binding
- [ ] P18.08 — exclusions
- [ ] P18.09 — native estimator identified.

### P19 — Fitting zones

Route: Cuboid/scene fitting creation, spectra, interpolation, independent detachment/rotation, conversion and scene rebind

Outstanding boundary: Industrial/source-inside/outside and geometry-variant qualification remains required.

- [ ] P19.01 — Both zone types
- [ ] P19.02 — bounds/inside point
- [ ] P19.03 — alpha/lambda spectra and diffusion laws
- [ ] P19.04 — interpolation
- [ ] P19.05 — activation
- [ ] P19.06 — conversion/detach
- [ ] P19.07 — sources inside/outside
- [ ] P19.08 — no fake enclosure
- [ ] P19.09 — preserve/save/reopen.

### P20 — Acoustic volumes and detected Spaces

Route: Named closed components, total/per-space volumes, volume-from-faces, inside points and fitting conversion

Outstanding boundary: Complex connected-air/solid classification and industrial-volume qualification remain pending.

- [ ] P20.01 — Distinct enclosed Spaces
- [ ] P20.02 — legacy volume-from-faces
- [ ] P20.03 — auto-detection
- [ ] P20.04 — inside point
- [ ] P20.05 — properties
- [ ] P20.06 — name/geometry lineage
- [ ] P20.07 — conversion to fitting
- [ ] P20.08 — preserve multiple independent rooms and volume semantics.

### P21 — Environment and atmosphere

Route: Temperature/humidity/pressure, exported user atmospheric coefficient and coupled meteorology/ground presets

Outstanding boundary: Atmospheric room estimates honour the user energy-attenuation override. Outdoor refraction requires a compatible validated provider.

- [ ] P21.01 — Temperature/humidity/pressure
- [ ] P21.02 — atmospheric-absorption flag and explicit coefficient
- [ ] P21.03 — gradient/profile and ground values
- [ ] P21.04 — applicability per method
- [ ] P21.05 — preserve exact imported values.

### P22 — Calculation methods and advanced options

Route: Native SPPS/classical settings and explicit selected/duplicated configurations

Outstanding boundary: External calculation providers and method-specific scientific qualification remain separate gates.

- [ ] P22.01 — Every TCR/SPPS parameter and default
- [ ] P22.02 — direct versus total
- [ ] P22.03 — transmission/atmosphere/fitting flags
- [ ] P22.04 — Random/Energetic
- [ ] P22.05 — extinction
- [ ] P22.06 — radius
- [ ] P22.07 — duration/time step
- [ ] P22.08 — per-source/per-band output and displayed particles
- [ ] P22.09 — external modules.

### P23 — Frequency selection

Route: Actual supported bands, octave-centre shortcut, continuous custom result ranges and energy aggregation guards

Outstanding boundary: Engine-specific coverage/standard convention qualification remains pending.

- [ ] P23.01 — All/none
- [ ] P23.02 — octave and third-octave sets
- [ ] P23.03 — actual supported bounds
- [ ] P23.04 — sparse imported coverage
- [ ] P23.05 — continuous custom result ranges
- [ ] P23.06 — aggregate energy before deriving values
- [ ] P23.07 — missing coverage stays missing.

### P24 — Meshing configuration and inspection

Route: Mesh settings/constraints; standalone TetGen generation; actual tetrahedral cells and explicit mesher logs

Outstanding boundary: Full legacy preprocessing/debug implementation and method-specific geometry corpus qualification remain pending; no silent topology repair is claimed.

- [ ] P24.01 — Max volume
- [ ] P24.02 — quality/radius-edge
- [ ] P24.03 — surface constraints
- [ ] P24.04 — receiver constraints
- [ ] P24.05 — correction/topology toggles
- [ ] P24.06 — additional TetGen parameters
- [ ] P24.07 — inspect/debug actual mesh
- [ ] P24.08 — failed topology locate and retry.

### P25 — Jobs and execution lifecycle

Route: Frozen runs, queue/progress/logs, explicit captured versus current retry, reversible archive/remove, dependency checks and log download

Outstanding boundary: Preparation topology diagnostics and real process-interruption/OS qualification still require representative acceptance; no successful exit is inferred from recovered files.

- [ ] P25.01 — Run/cancel/queue
- [ ] P25.02 — preparation/native/read stages
- [ ] P25.03 — failed/missing output
- [ ] P25.04 — interruption/restart
- [ ] P25.05 — current-input versus captured retry
- [ ] P25.06 — log export
- [ ] P25.07 — archive/remove without deleting unrelated evidence.

### P26 — Result catalog and files

Route: Results → Tools → Result catalog; raw originals, refresh, aliases, archive/restore and exports

Outstanding boundary: Installed external-folder/file lifecycle and full file corpus remain unqualified.

- [ ] P26.01 — Discover historical folders
- [ ] P26.02 — refresh
- [ ] P26.03 — rename/alias
- [ ] P26.04 — open/download original files
- [ ] P26.05 — view archived config/geometry
- [ ] P26.06 — archive/remove with dependency review
- [ ] P26.07 — missing report references.

### P27 — Native result formats

Route: Result catalog → actual GABE/RECP/RECPS/GAP/CSBIN/RPI/PBIN adapters

Outstanding boundary: Classical point/global tables remain catalog-based; full formats/versions and large playback qualification remain open.

- [ ] P27.01 — RECP
- [ ] P27.02 — RECPS per-source
- [ ] P27.03 — GAP advanced levels
- [ ] P27.04 — GABE generic/classical/statistics/energy/intensity
- [ ] P27.05 — CSBIN maps/time records
- [ ] P27.06 — RPI vectors
- [ ] P27.07 — PBIN particles
- [ ] P27.08 — supported versions, units, missing/nonfinite data
- [ ] P27.09 — explicit unsupported reader.

### P28 — Tables, curves and exports

Route: Raw tables, rows/axes/fonts/per-series labels and colours, reference overlays, precision exports, saved views and independently editable derived copies

Outstanding boundary: OS clipboard/bitmap and broad file/large-table qualification remain pending. Original engine artifacts are immutable.

- [ ] P28.01 — Select table cells
- [ ] P28.02 — axes/data orientation
- [ ] P28.03 — selected curves/show/hide
- [ ] P28.04 — reset/zoom
- [ ] P28.05 — names/colors/styles
- [ ] P28.06 — copy/export original precision
- [ ] P28.07 — derived copies separate from immutable raw data.

### P29 — Acoustic parameter derivation

Route: Guarded point/scene EDT/RT/C/D/Ts/ST, native lateral/strength channels and explicit prerequisites

Outstanding boundary: Validated current EN STI and full scientific/measurement qualification remain pending. Missing prerequisites are not filled with dummy values.

- [ ] P29.01 — Statistical room estimates versus particle-response metrics
- [ ] P29.02 — SPL/dBA
- [ ] P29.03 — Schroeder
- [ ] P29.04 — configurable RT fit
- [ ] P29.05 — EDT
- [ ] P29.06 — clarity/definition windows
- [ ] P29.07 — Ts
- [ ] P29.08 — ST
- [ ] P29.09 — LF/LFC/LG
- [ ] P29.10 — G
- [ ] P29.11 — STI
- [ ] P29.12 — prerequisites/units/quality and no invented unsupported metric.

### P30 — Maps, contours and animations

Route: Integrated/derived maps, 2D/3D inspection, cell-boundary contours, instantaneous/cumulative native playback, RPI/PBIN playback and displayed-view recording

Outstanding boundary: Physical-device/video-codec and large-study qualification remain pending. Recordings represent displayed frames with provenance, not new acoustic samples.

- [ ] P30.01 — Instantaneous and cumulative surface playback
- [ ] P30.02 — integrated maps
- [ ] P30.03 — RT/EDT/C/D/Ts/ST/STI maps where supported
- [ ] P30.04 — particle/ray/intensity animation
- [ ] P30.05 — play/pause/stop
- [ ] P30.06 — units/legend/time
- [ ] P30.07 — no fake vector magnitude.

### P31 — Comparisons and scenarios

Route: Scenario comparisons, scalar room/point values, maps/responses, units, shared selection/scale and reports

Outstanding boundary: Cross-project correspondence, provider conversions and full scientific qualification remain restricted until established.

- [ ] P31.01 — Changed materials/source count/geometry
- [ ] P31.02 — same or explicit distinct seats
- [ ] P31.03 — shared groups/frequency/scale
- [ ] P31.04 — B−A
- [ ] P31.05 — unequal windows/bins
- [ ] P31.06 — missing samples
- [ ] P31.07 — calibration/support restrictions
- [ ] P31.08 — captured inputs
- [ ] P31.09 — reproducible save/reopen.

### P32 — Python, tools and extensions

Route: Versioned native Python utilities, manual menu tools, explicit session-trusted read-only before/after hooks, actual libsimpa and stdout/error traces

Outstanding boundary: Legacy GUI-toolkit extensions/custom elements and external provider migration still need an installed compatible host. Imported code is not trusted automatically.

- [ ] P32.01 — Inventory dynamic tools and native modules
- [ ] P32.02 — standalone versus model/API versus toolkit dependencies
- [ ] P32.03 — versioned command access
- [ ] P32.04 — script stdout/errors
- [ ] P32.05 — hooks/menus/custom elements
- [ ] P32.06 — no unsupported code execution claim.

### P33 — Panels and multiple windows

Route: Dock/float/window/resize/reset, left/right placement, independent worksheet, draft ownership

Outstanding boundary: Physical monitor loss/recovery, installed focus and multi-screen lifecycle need native-host human tests.

- [ ] P33.01 — Dock/float/window/resize/reset
- [ ] P33.02 — independent worksheet visibility
- [ ] P33.03 — camera/selection synchronization
- [ ] P33.04 — unapplied-draft ownership
- [ ] P33.05 — focus
- [ ] P33.06 — monitor loss/recovery
- [ ] P33.07 — close/reopen without losing editors.

### P34 — Preferences, localization, help and console

Route: Original locale catalogs/fallbacks, view and label/chart-font preferences, console, offline menu manual, website and build/about information

Outstanding boundary: OS data folders, installed update/backup policy and physical clipboard/device behaviour remain native-host qualification work.

- [ ] P34.01 — 3D/font/animation/display preferences
- [ ] P34.02 — backup/update/version policy
- [ ] P34.03 — language selection
- [ ] P34.04 — application data path
- [ ] P34.05 — website/manual/offline manual/about
- [ ] P34.06 — console clear/export
- [ ] P34.07 — persisted scope.

### P35 — Archives and assets

Route: Native .isimpa retains scenarios/captures/assets/unknown data and exact reports; checked legacy export

Outstanding boundary: Whole legacy/extension corpus, relocation/missing assets, installed interrupted writes and future versions remain unqualified.

- [ ] P35.01 — Old/new formats
- [ ] P35.02 — unknown XML/assets
- [ ] P35.03 — external directivity/spectrum references
- [ ] P35.04 — relocation/missing assets
- [ ] P35.05 — Unicode/space/case paths
- [ ] P35.06 — active/failed/cancelled captures
- [ ] P35.07 — atomic interrupted saves
- [ ] P35.08 — exact historical evidence.
