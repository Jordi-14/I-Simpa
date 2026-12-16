# A02 — Three-workspace interaction specification

Status: web-workbench design in progress; project-lifecycle design follows. A07 design readiness and human validation remain pending (2026-11-28 reconciliation).
Source base: `929a5c8`, preview `v1.4.0_snapshot_14_01_2026`.
Specification authority: repository-local `plan.md`, Decision 0001 and the A07 design-readiness checklist. The original supplied text remains historical context.

## Existing evidence

The current desktop application uses wxWidgets. `src/isimpa/main/i_simpa_main.cpp:319–510` creates Messages/Python and Scene/Calculation/Results notebooks, OpenGlViewer, toolbars and MainPropGrid, then connects them through ProjectManager. Dock arrangements are saved with wxAuiManager. This is an integration route, not evidence that redesigned interactions already exist.

`src/isimpa/IHM/MainPropGrid.cpp:128–150` forwards changed cells to individual data items; `MainPropGrid::LoadElement` opens one element. Multi-entity property aggregation needs an explicit command path instead of showing one arbitrary selected object's value.

`Docs/images/Screenshots/I_Simpa_GUI.JPG` was visually inspected. It documents the existing toolbar/tree/viewport/properties/console hierarchy; it is a historical screenshot, not a measured live baseline on this machine.

`Docs/tutorial_teaching_room.rst` documents a 6 × 10 × 3 m room, coplanar face selection, group materials, a source, point and surface receivers, TCR/SPPS calculation, tables and maps. `Docs/tutorial_industrial_hall.rst` adds source groups, scene/rectangular fitting zones and treatment comparison. `Docs/manipulate_sources_receivers.rst` defines current grid, translation and rotation semantics. These are comparison cases for both prototype candidates.

## Concrete visual reference

[`references/three-workspaces.svg`](references/three-workspaces.svg) specifies a desktop window with native menus, persistent workspace/context strip, resizable outliner, central working area, inspector, activity drawer and status bar. The result colors and curves are illustrative layout content, not calculated fixture evidence.

The reference uses logical pixels, system fonts, neutral panels, dark text and a restrained blue accent. Selection uses outline and fill. Failures use an icon, title and explanatory text; color alone conveys no state. Labels are translatable. Use platform widget sizing and focus treatment rather than hard-coding the SVG's coordinates into production.

## Persistent shell and context

Top-level destinations are **Model**, **Calculate**, **Results**, always in that order. Compare is a mode within Results. Switching workspace changes tools/layout without changing selected project, scenario, run or entities. There is one application selection service and one result-query controller; views subscribe to them.

The context strip separately identifies editable project/scenario, unsaved status, selected historical run and active job. For example, `Editing: Teaching room / Treatment • Unsaved` and `Viewing: Baseline / Run 04` can appear together. A busy badge identifies the active job even while viewing an older run. Choosing a run never silently switches the editable scenario.

Panels are dockable/resizable. View menu offers panel toggles, **Reset workspace layout**, density and text scaling. Validate restored layouts against available monitors. Store window/view preferences outside scientific state. On narrow windows use labelled secondary drawers while retaining workspace/context controls. Closed panels are recoverable by keyboard.

Every workspace has an actionable empty state. Unsupported actions have an accessible reason. Expert actions remain discoverable through menus and a searchable Actions dialog, sharing the same enabled state and commands as visible controls.

## Model

Left outliner: **Surfaces**, **Sources**, **Receivers → Point receivers / Mapping surfaces**, with groups underneath. Show detected **Spaces** separately only for multiple enclosed air regions; acoustic zones appear when relevant. Materials has its own Library/In use/Custom browser. Mapping surfaces are sampling domains, never enclosing walls or material-bearing faces. Visibility is independent of activation. Physical faces use Disable surface with reviewed enclosure impact; two-sided freestanding panels deactivate directly. An acknowledged open model remains editable, with method-specific calculation prerequisites.

Viewport and selection worksheet refer to the same identities. Selection scope must distinguish faces, coplanar/connected regions, groups and acoustic objects. Plain viewport and Project structure clicks replace selection. Command/Ctrl-click toggles an individual object; Command/Ctrl-click extends a partly selected group or removes a fully selected group. Shift removes. Window/crossing selection is directional; Command/Ctrl adds a framed selection, while plain framing replaces it. Choose behind carries the original click modifiers into its picker. This user clarification supersedes the older CAD-style cumulative-click policy. Escape cancels the active editor/gesture before clearing selection. Worksheet cell focus preserves its batch, and open/closed state remains user-controlled. Essential region selection is discoverable through controls.

Viewport controls: frame selection/all, perspective/orthographic, axial views, clipping/sections and saved cameras. Use one navigation scheme: right-drag orbits, stationary right-click opens context on release, and an established drag suppresses the menu even after returning to its start. Option/Alt-left drag also orbits. Under Decision 0020, production trackpads pan freely with two fingers and pinch to zoom; mouse/Magic Mouse wheel/surface input zooms, with Shift-scroll, middle drag or Space-drag pan fallbacks. The current browser demo uses unmodified scrolling for pan in every direction and pinch/Ctrl/Command-wheel for zoom, without a device chooser. Keep existing toolbar/mouse controls. The interactive cube supports faces/edges/corners, adjacent views, roll and Home; its lettering remains projected onto each face. Navigation never edits geometry. Scale, units and active clipping remain visible; frame/Home recover a lost view.

Inspector title gives type/count. Equal values show their value; differing values explicitly show **Mixed**. Missing/unavailable are separate states. Leaving a Mixed field untouched changes nothing. Each field gives unit and constraints. Enter commits, Escape reverts local input, and validation retains useful focus. Coupled property edits preview all changed values.

Material assignment validates all targets, applies once and creates one undo record: `Assign material to N surfaces`. Invalid targets prevent the entire command and link to affected objects. Tree/table/viewport/inspector update from committed state and preserve selection.

Material browser combines frequency table/curve, reference, provenance and usage. Distinct commands: **Assign to selection**, **Replace all project uses**, **Edit project material**, **Duplicate and edit**, **Edit library entry**. Titles state scope/target count. Imported/derived values retain provenance; missing bands remain missing. Library editing is visibly separate from a project copy.

Source/receiver editors include position, orientation/aim, supported spectrum/directivity, grouping and numerical batch tables. Array creation previews origin, row/column vectors, dimensions and exact receiver count before one atomic command. Fitting-zone inspector exposes scene-surface membership or opposite cuboid corners, acoustic coefficients and method applicability. Unsupported settings are explained and retained.

**Import geometry…** accepts DXF directly in a new or existing project; **Update geometry…** accepts revised DXF. The preview identifies file/version, supported and unsupported entity counts, layers/groups, units (requiring a choice when absent), transformed dimensions, blocks and coordinate/orientation changes. Unsupported or 2D-only content cannot silently become a valid room. Partial import requires explicit review. Cancel or parse failure preserves the current project.

Import is a staged preview of units, transformed dimensions, axes/origin, groups and diagnostics. Apply commits one command; Cancel leaves authoritative state unchanged. An issue names problem, relevant method, affected objects and **Locate**. A repair previews geometry/acoustic consequences before an undoable command.

Reimport previews matched/new/removed/split/merged/ambiguous surfaces, correspondence confidence and retained assignments. Automatic retention requires reliable identity or documented correspondence. Ambiguity requires explicit resolution and never silently inherits materials. Cancel remains available before model mutation.

## Calculate

Default: a central output-led calculation sheet and one **Calculation details**
panel. Each selected output reveals a compatible Calculation approach with a default
and Settings link. Source/receiver scope and applicable bands remain shared.
Method settings configures each active calculation once with its Used by outputs;
adding outputs preserves existing choices. Planned paths stay selected and block
execution rather than changing physical models. See [Decision 0009](decisions/0009-output-approaches-and-shared-settings.md). Sticky section links provide
direct access without a mandatory sequence. Environment/material/noise inputs
are inherited from Model. Details explains the inspected quantity or section and
summarizes the actual request; it does not repeat generic Project Properties.
The separate read-only **Project reference** outline opens on demand. Locate
returns deliberately to Model. Selecting outputs never changes panel visibility.
Calculate's layout is independent of Model; explicitly floated/detached panels
retain their role and remain live across workspaces. Narrow windows use explicit
panel drawers. See [Decision 0006](decisions/0006-workspace-panel-roles.md).
Method-specific defaults disclose their actual values; there are no alternative
interface/control presets or mandatory study-objective forms. Outputs expose
prerequisites and known storage estimates.

**Validate study** lists errors/warnings linked to objects/settings and Locate actions. **Run** validates, captures frozen inputs and queues; subsequent project edits cannot affect those inputs. Run details include captured model/settings/assets and actual engine/script/runtime identities. Unknown historical provenance reads **Unknown**.

Observed job states: queued → validating → preparing → meshing → running → postprocessing → succeeded, with cancelling/cancelled/failed/interrupted alternatives. Show real progress when available; otherwise use indeterminate progress and phase text. Meshing completion does not imply run completion. Success requires observed successful exit and valid expected outputs.

Failure gives phase, useful process message/exit information, logs/partial output and relevant actions: **Show details**, **Locate setting**, **Retry captured inputs**, **Run current project**. Meshing failure prevents engine launch. Cancel enters Cancelling, waits for termination, then reports Cancelled. The window stays responsive.

Rerun distinguishes captured inputs from current project and discloses changed engine/script identity. Queue is initially serial; concurrency controls remain unavailable until verified isolation. Run removal/archive previews storage/shared dependencies and cannot invalidate another run.

## Results

Run history is available on demand, with a compact captured-run selector always
in the main controls. Results owns its panel layout independently of Model.
Mapping studies open with a dominant map, overview details and explicit
Spectrum & values inspection; selecting samples does not force panels open.
Completed-job activity stays available globally without automatically occupying
the Results canvas. See [Decision 0007](decisions/0007-run-aware-results.md).
Run catalogs include method, scenario, timestamp, observed status and integrity.
Query bar: quantity, band/bandwidth, weighting, source basis, receiver domain, time. All update one controller. Map/plot/table/export consume the same typed dataset and generation token.

Default arrangement links spatial context, response plot and numerical receiver table. Selecting any receiver selects its persistent context-qualified identity everywhere and highlights/frames it without changing dataset. Preserve selection through a band switch where valid, otherwise explain why it cannot apply.

Each quantity states physical meaning, units/reference, band definition, weighting, source basis, receiver domain, temporal axes and derivation. Missing/unavailable/invalid fits differ from zero; plots visibly gap missing data. Legends show explicit limits/scale and saturation. Label display interpolation separately from calculated samples.

Display changes never start an unannounced calculation. A computational derivation has an explicit action and provenance. Loading indicates query context; stale responses cannot replace newer selection. Externally changed/missing files update integrity and invalidate affected caches. Historical outputs retain original geometry/context and never silently remap onto current model.

**Export numerical data** previews query and exports underlying samples with round-trip-safe precision, semantics and validity/missing states. Figure export includes units, legend, query and run context. A screenshot of a table is not numerical export.

## Comparison within Results

Baseline/candidate selectors choose captured runs and display scenario names. Main area gives changed-input summary, compatibility and linked views. Scenario differences and run differences are distinct. Run comparison remains meaningful after editing the originating scenario.

Differences require compatible quantity/units/reference, weighting, bands, source basis, receiver domain/positions, time conventions and derivation. Display specific incompatibilities and needed explicit correspondence/normalization. Row numbers and display names never prove correspondence. Incompatible datasets may appear separately with clear labels but produce no numeric difference.

Compatible views support synchronized cameras, shared map legends, baseline/candidate/Δ maps, curve overlays and receiver tables. Label sign as `Candidate − Baseline`. Independent scales are an explicit persistent option. Missing/invalid inputs propagate to unavailable differences.

Parameter-study preview lists varied typed properties/units, values/combinations, job count and outputs. Each job receives frozen inputs. Reference imports preview units, bands, normalization and correspondence; unknown metadata remains unknown.

Report preview identifies runs, derivations, figures, changed inputs, settings and provenance. Saved report binds to captured run/query identities and remains reproducible after edits. Portable-study preview lists required inputs/outputs/assets and integrity. Relinking a current asset cannot rewrite historical evidence.

## Keyboard, focus and accessibility

Use native primary modifier (Ctrl on Windows/Linux, Command on macOS), standard Open/Save/Save As/Undo/Redo shortcuts and workspace menu actions. Proposed primary-modifier 1–4 bindings require platform conflict checks. Tab/Shift+Tab follow reading order; F6 cycles regions. Actions dialog exposes essential commands by name; menus display bindings.

Viewport actions have menu/toolbar alternatives. Outliner arrows navigate; Enter focuses inspector; context-menu key exposes object actions. Do not capture text shortcuts during field editing. Escape cancels innermost editor/dialog/gesture before clearing selection. Destructive actions cannot consume stale viewport key events.

Restore focus to dialog invoker; focus first invalid field/issue summary after validation. Background status announces without stealing focus. Focus is visibly outlined. Accessible names include label, value/unit, Mixed/unavailable state and validation reason. Text scaling, system/high-contrast themes and density must not clip essential controls. Tooltips supplement persistent command labels.

## Prototype comparison and acceptance

Execute the A05 loop through TypeScript/React presentation, Python services
and the existing C++ engines under [Decision 0002](decisions/0002-production-language-and-application-boundaries.md).
Use the old wx application as the behavioral baseline: open the teaching-room
project, select surfaces, assign material, undo/redo, run, inspect a real receiver
result, save an upgraded copy and reopen with identity/effective inputs intact.
Repeat relevant checks with industrial fitting zones. Existing Qt-widget code
supplies technical evidence; it is not a second production frontend.

A06 qualifies the desktop host and transport, Three.js picking/rendering on the
baseline corpus, responsiveness, focus/accessibility, DPI/monitor changes,
translations, extension migration and offline packaging. Qt WebEngine is a
hosting candidate only. Record pass/fail/not-run evidence. Static visuals do not
establish production readiness or justify changing the accepted stack.

## Usability protocol

Use identical corpus/task wording for baseline and redesign: correct import units; bulk-assign materials; create receiver array; configure/start study; find receiver result; compare treatments. Measure completion, critical errors, assistance, active task time and navigation actions. Keep human results separate from automated checks.

Set explicit improvement targets after baseline measurement; do not invent them. Scientific meaning, data loss and false-success reporting permit zero regressions. Representative-user reviews at Beta 2/4 retain participant/task context and observations. Until performed, usability improvement, screen-reader operation, trackpad behavior and multi-monitor/high-DPI behavior are **not run**.

## Ownership and next action

A02 owns this specification/SVG only. Integration owns contracts, identities, selection/query and build/bootstrap. Workspace modules consume those services without local substitutes. Next: connect to A04, execute A05, then record A06 with observed evidence and temporary adapters.

## Required design baseline

Complete the [A07 checklist](gates/design-readiness.md) before beta implementation. The current SVG and web candidates are exploratory references; record a single reviewed revision with all workspace flows, visual tokens, component states, usability evidence and unresolved limitations. Later Beta 2/4 reviews supplement this early gate.

## Confirmed Model details and working order — 2026-11-28

Use the linked [Model/Room Properties review](model-room-data.md) and
[receiver hierarchy](receiver-hierarchy.md) for the current interactions:
geometry-only protection leaves materials/names/grouping editable; opt-in
transform/corner edits are checked and undoable; absorptive enclosing walls may
be disabled after acknowledging an opening, with no forced finish replacement.
Color by Material/Group changes display only. Room Properties exposes qualified
volume/Space names, absorption, statistical RT, stored noise and environment.
The current fixture has 66 EASE mapping patches and seven named point listeners;
counts and synthetic plots are fixture evidence, not product limits or engine
qualification. Real independent desktop panels remain a production requirement.

Finish the existing-study web workbench and its failure/unavailable/recovery
states first. Then prioritize web New/Open/import/update/migration/save flows
before full A07 review. Maintain legacy compatibility fixtures/contracts early.
Detailed controls for unqualified later engines can remain conceptual while
essential signal/coherence, energy/pressure and unavailable-data meanings are
reviewed. Bounded backend proofs can resolve genuine design risks without
turning routine frontend iteration into repeated application builds.

## Model feedback refinement — 2026-11-28

Follow [the picking/input/band review](model-picking-input-and-bands.md) for
obstructed-object choice, dynamic through-geometry previews, persistent wide
red opening diagnostics and the nonmodal review panel. Use one scroll-to-zoom
scheme with explicit Shift-scroll/Space-drag pan. Material tables expose 27
third-octave bands; selected blank coefficients interpolate between known
anchors and hold the nearest value outside that range, preserving entered and
unselected values. Project material and group colors
have separate visible editors. These remain frontend evidence, not production
geometry/algorithm, physical-device or platform qualification.

Noise has the same explicit selected-band Interpolate workflow, with inheritance
and per-Space overrides. Absorption/RT require Calculate and then Recalculate
after relevant edits; retained estimates show Changes have happened. Geometry
checks and volume stay live, and open geometry immediately invalidates old
estimates. Edit selection exposes row/batch Editable geometry checkboxes. A
right-click on an already selected ray candidate retains that selection even
behind another face; the menu also offers its geometry permission toggle.

The [source review](source-workflows.md) adds one dockable Source editor for
creation, placement/aiming, 27-band power, trim/attenuation, delay, directivity
and import review. Import paths distinguish layouts, absolute power spectra and
speaker files. XLD relative gain cannot silently become Lw; native GLL/SPK
evaluation remains explicit pending work. Source lines are independent points.

Plan receiver creation follows the actual closed boundary: three/four authored
corners, including concave quads, with preview and clipped sampling. A rectangle
tool is an explicit shortcut. With eleven known coordinates, calculate the
unique missing twelfth in any vertex/axis and mark it Auto; all fields remain
editable. With no unique constraint, keep manual completion quiet. Completed
polygons still pass ordinary planarity/simple-boundary validation.

ViewCube refinement: explicit Perspective / Orthographic selection only, following
user instruction. Do not implement hybrid perspective-with-orthographic-faces.
Retain projection through face/edge/corner snaps and orbit. Preserve framing at
the target plane when switching. Saved Home is a browser-local per-project-name
view preference; restoration keeps the selected projection. Cube targets highlight
on hover and printed lettering retains its face transform. Native camera/layout
persistence qualification remains separate.

## Method-specific preflight and new scope

Decision 0010 extends approach validation: an open enclosure blocks the selected
closed-room groups, while coordinate/surface direct-field previews can remain
available. Keep room-volume/RT estimates unavailable on an open scene and explain
which groups need repair. A mixed request cannot inherit a direct-only waiver.
EP coverage, provider availability and finite-path diagnostics extend the same
three workspaces. Research diagrams/footprints never stand in for computed SPL.

## Agent review corrections: point responses and scales

Decision 0011 makes Echogram an explicit primary point-response result, with a
receiver selector, captured window and optional compact receiver table. A
response-only request exposes no unrequested scalar field/legend. CSV/figure
consume the same selected synthetic series. Scalar and difference colour scales
are independent presentation state; returning to Single restores absolute units
and limits. Selecting a receiver reveals its linked row within an open table
without reopening panels. Prototype input persistence and session-only runs are
explicit until the project-lifecycle work implements whole-study persistence.

## Full UI review and scoped comparison/recovery rules

Decision 0012 retains the three workspaces and maps the complete plan to
concrete remaining editors, scientific input/analysis states, jobs, scenarios,
reports and project-lifecycle work. The full review/readiness matrix is in
`reviews/2026-11-29-full-ui-review.md` and `reviews/full-ui-readiness.json`.

Prototype Open replaces complete study state; restore does not depend on a demo
name. Unreadable local bytes remain protected/exportable while new edits stay
session-only. Object locks apply atomically to activation and shared corners.
Changed-input summaries include definitions/settings, not only assignments.
Comparison and CSV share conservative approach/position/footprint eligibility;
show reasons for unavailable differences. Spectrum overlays identify the run.
Menu Escape preserves selection; focused controls and hidden viewports do not
consume navigation keys. Floating bounds reflow when the window shrinks.

These browser corrections do not close project compatibility, typed scientific
contracts, full recovery, human usability or native/platform qualification.

## Project lifecycle (Decision 0013)

File/project-title actions open local projects, scenarios, portable files and
recovery within the same shell. New projects have honest empty Model/Results
states. Scenarios isolate editable data; runs retain their actual captured
project/scenario identities. Save includes the complete study and protected
originals; local recovery and portable export have distinct status wording.
Source/material drafts are applied/discarded/revisited before project transitions.
File reads and final adoption reject stale generations/revisions. Storage conflicts
and failures keep working copies; recovery adopts an earlier state as a separate
project. CAD preview reuses the renderer/cube, explains correspondence, keeps new
faces unassigned, reviews unsupported content and retained changes, respects locks
and records parent/dependency evidence. Apply is atomic/undoable. See
project-lifecycle.md and project-lifecycle-demo.md for the concrete flow and limits.

## Compact information (Decision 0014)

Every panel uses one contextual title, short control labels and compact groups.
Keep units, values and actionable status visible. Move secondary explanation into
Help or named disclosures; avoid overline/title/subtitle/intro stacks and repeated
prototype caveats. Help supports keyboard activation, Escape/focus return and
outside dismissal in the owning window. Details explicitly opens the calculation
explanation panel; merely changing selection respects a closed panel. Section
navigation accounts for wrapped sticky links. Native import/omission, storage and
enclosure review consequences stay visible. See the decision and reference review
for the applied browser scope; this does not promote qualification states.

## Movable walkthrough (Decision 0015)

The guide title handle supports primary-pointer dragging, arrow-key movement,
Shift for larger moves and Home to reset position. It stays in place across steps
and minimize/expand and is constrained after viewport/content size changes. Close,
minimize and action buttons remain independent from dragging. Relevant steps show
the actual File menu path; direct action buttons call the same existing commands.
Beta/production should offer an optional Help/Examples walkthrough with a smaller
self-contained room, using ordinary project and native calculation services.

## Model section views (Decision 0016)

Section controls expose one world-axis plane, a position in metres, Flip side and
an optional plane helper. Blue intersection lines identify the display cut; the
model has no new cap or changed acoustic boundary. Picking, Choose behind,
highlights and selection-box bounds respect the retained fragments; clipped
source/receiver centres are hidden without changing their definitions. Closing
controls retains a visible section badge and Show whole model action. Split and
detached Model views share section settings while each controls panel opens
independently. New Study/coordinate extents reset clipping disabled. Results and
CAD preview stay independent. Model PNG export uses the live primary renderer and
labels an active section. Normals, repairs and fitting zones remain separate work.

## Section toolbar (Decision 0017)

Section controls occupy an inline row above the inner 3D canvas, wrapping into
two short rows on narrow viewports. The outer viewport wrapper reserves that
space; the renderer host, cube and picking overlays use the remaining inner
viewport rectangle. The toolbar travels with split/detached viewports. Off shows
the complete model and keeps the controls/position available; On resumes the same
section. Close hides controls while retaining an active section and its recovery
badge. Help remains on demand. Clipping mathematics and project/calculation data
are unchanged; no qualification state is promoted.

## Diagonal section planes (Decision 0018)

The Plane selector adds X = Y, X = Z and Y = Z. Their Offset is signed
perpendicular world metres using unit normals; zero means the literal equality.
Initialize at zero only when it cuts the model bounding-box interior, otherwise
at the projected range midpoint. Rendering, picking, helper/contour drawing and
section labels use the same plane. Flip, On/Off, Close and split/detached sharing
retain their existing behavior; no acoustic geometry or file schema changes.

## Opposite diagonal sections (Decision 0019)

The same Plane selector also offers X = −Y, X = −Z and Y = −Z. Their normalized
sum coordinates retain perpendicular world-metre offsets, exact equalities at
zero and the existing Flip semantics. Zero initializes only when it crosses the
bounding-box interior; otherwise the midpoint gives a useful first cut. This
also covers positive-coordinate rooms where equality only touches a corner or
edge. Shared rendering/picking/helper/export behavior and all project-data and
qualification boundaries remain in force.

## Navigation by device and browser review (Decision 0020)

Production navigation uses the documented device-appropriate contract and verified
host information, with an override if identification is ambiguous. Physical-device
and native transport qualification remain pending. For the current review, the
browser demo has one trackpad mapping: all unmodified scrolling pans in both axes;
pinch and Ctrl/Command-wheel zoom. Diagonal movement does not cross a pan/zoom
angle boundary. Right-drag/secondary-click behavior and explicit navigation tools
remain unchanged. No browser Auto detection or Mouse/Trackpad preference is added.


## Calculation records, advanced examples and reports (WB-A07-C1)

See [Decision 0021](decisions/0021-broader-calculation-workflow.md) and the
[step-by-step review guide](calculation-workflow-demo.md). Calculations is a global
activity panel; Calculate continues to own editable requests and Results captured
outputs. Each queued record freezes inputs. Restart captured inputs and Run current
inputs make distinct validated records with retry lineage. Failure, cancellation,
interruption and missing outputs retain logs without accepting a result. Reload
recovers unfinished records as interrupted; there is no implied solver resume.

Responses compares the same captured point identity/position, compatible method
and common band, displaying each energy trace relative to its own peak on the full
shared time axis. Report selects frozen runs and stores a reusable definition;
HTML/print includes captured context, figures and explicit unavailable sections.
Advanced examples save separate design-fixture captures. They do not masquerade
as native pressure/SPL/STI/diffraction/binaural/wave results. Report inputs retain
the exact advanced definition. Portable files retain all these records.

Choose Behind visibility refinement (2026-11-30): the overlap-count “under cursor · Choose” indicator is visible only while Choose behind / selection cycling is enabled. Ordinary hovering shows no overlap badge. Picking, shortcuts and navigation are unchanged. The latest standalone hash is in the prototype verification manifest; this presentation refinement does not close A07.

[Decision 0022](decisions/0022-command-placement-and-context.md) defines current placement: Model Create for all object creation, Project data for project-wide data, viewport Display for visibility helpers, and selected Properties for contextual edits. Point receiver array is creation rather than a generic transform. Compare values and Compare responses now have stable meanings.
