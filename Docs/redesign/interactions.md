# A02 — Four-workspace interaction specification

Status: specification complete; implementation and human validation remain open.
Source base: `929a5c8`, preview `v1.4.0_snapshot_14_01_2026`.
Specification authority: supplied `original_plan.md`; the separate linked Library file was not supplied.

## Existing evidence

The current desktop application uses wxWidgets. `src/isimpa/main/i_simpa_main.cpp:319–510` creates Messages/Python and Scene/Calculation/Results notebooks, OpenGlViewer, toolbars and MainPropGrid, then connects them through ProjectManager. Dock arrangements are saved with wxAuiManager. This is an integration route, not evidence that redesigned interactions already exist.

`src/isimpa/IHM/MainPropGrid.cpp:128–150` forwards changed cells to individual data items; `MainPropGrid::LoadElement` opens one element. Multi-entity property aggregation needs an explicit command path instead of showing one arbitrary selected object's value.

`Docs/images/Screenshots/I_Simpa_GUI.JPG` was visually inspected. It documents the existing toolbar/tree/viewport/properties/console hierarchy; it is a historical screenshot, not a measured live baseline on this machine.

`Docs/tutorial_teaching_room.rst` documents a 6 × 10 × 3 m room, coplanar face selection, group materials, a source, point and surface receivers, TCR/SPPS calculation, tables and maps. `Docs/tutorial_industrial_hall.rst` adds source groups, scene/rectangular fitting zones and treatment comparison. `Docs/manipulate_sources_receivers.rst` defines current grid, translation and rotation semantics. These are comparison cases for both prototype candidates.

## Concrete visual reference

[`references/four-workspaces.svg`](references/four-workspaces.svg) specifies a desktop window with native menus, persistent workspace/context strip, resizable outliner, central working area, inspector, activity drawer and status bar. The result colors and curves are illustrative layout content, not calculated fixture evidence.

The reference uses logical pixels, system fonts, neutral panels, dark text and a restrained blue accent. Selection uses outline and fill. Failures use an icon, title and explanatory text; color alone conveys no state. Labels are translatable. Use platform widget sizing and focus treatment rather than hard-coding the SVG's coordinates into production.

## Persistent shell and context

Top-level destinations are **Model**, **Simulate**, **Results**, **Compare**, always in that order. Switching workspace changes tools/layout without changing selected project, scenario, run or entities. There is one application selection service and one result-query controller; views subscribe to them.

The context strip separately identifies editable project/scenario, unsaved status, selected historical run and active job. For example, `Editing: Teaching room / Treatment • Unsaved` and `Viewing: Baseline / Run 04` can appear together. A busy badge identifies the active job even while viewing an older run. Choosing a run never silently switches the editable scenario.

Panels are dockable/resizable. View menu offers panel toggles, **Reset workspace layout**, density and text scaling. Validate restored layouts against available monitors. Store window/view preferences outside scientific state. On narrow windows use labelled secondary drawers while retaining workspace/context controls. Closed panels are recoverable by keyboard.

Every workspace has an actionable empty state. Unsupported actions have an accessible reason. Expert actions remain discoverable through menus and a searchable Actions dialog, sharing the same enabled state and commands as visible controls.

## Model

Left outliner: Geometry/groups, Materials, Sources, Point receivers, Surface receivers, Fitting zones and Volumes. Point and surface receivers remain distinct. **Visible** and **Included in calculation** are independent properties; hiding cannot disable acoustically.

Viewport and object table refer to the same identities. Selection mode is explicit: **Face**, **Coplanar**, **Connected region**, **Group**, **Acoustic object**. Click replaces; Shift adds; platform Ctrl/Cmd toggles; Escape clears after cancelling any active gesture/editor. Double-click frames. Existing modifier/double-click shortcuts may remain documented accelerators, but essential region selection must be discoverable without them.

Viewport controls: Frame selection/all, Perspective/Orthographic, named axial views, orientation control, clipping/section planes and saved cameras. Proposed navigation: secondary-button orbit, middle-button pan and wheel/pinch zoom, with a configurable trackpad alternative. Navigation never edits the model. Show scale/unit cue, local axes and active clipping plane; **Reset view** recovers a lost camera.

Inspector title gives type/count. Equal values show their value; differing values explicitly show **Mixed**. Missing/unavailable are separate states. Leaving a Mixed field untouched changes nothing. Each field gives unit and constraints. Enter commits, Escape reverts local input, and validation retains useful focus. Coupled property edits preview all changed values.

Material assignment validates all targets, applies once and creates one undo record: `Assign material to N surfaces`. Invalid targets prevent the entire command and link to affected objects. Tree/table/viewport/inspector update from committed state and preserve selection.

Material browser combines frequency table/curve, reference, provenance and usage. Distinct commands: **Assign to selection**, **Replace all project uses**, **Edit project material**, **Duplicate and edit**, **Edit library entry**. Titles state scope/target count. Imported/derived values retain provenance; missing bands remain missing. Library editing is visibly separate from a project copy.

Source/receiver editors include position, orientation/aim, supported spectrum/directivity, grouping and numerical batch tables. Array creation previews origin, row/column vectors, dimensions and exact receiver count before one atomic command. Fitting-zone inspector exposes scene-surface membership or opposite cuboid corners, acoustic coefficients and method applicability. Unsupported settings are explained and retained.

Import is a staged preview of units, transformed dimensions, axes/origin, groups and diagnostics. Apply commits one command; Cancel leaves authoritative state unchanged. An issue names problem, relevant method, affected objects and **Locate**. A repair previews geometry/acoustic consequences before an undoable command.

Reimport previews matched/new/removed/split/merged/ambiguous surfaces, correspondence confidence and retained assignments. Automatic retention requires reliable identity or documented correspondence. Ambiguity requires explicit resolution and never silently inherits materials. Cancel remains available before model mutation.

## Simulate

Left: editable scenario list and separate immutable run history. Main form: Method, Sources/receivers, Bands, Environment, Mesh/sampling, Outputs. Basic/Advanced edit the same typed property IDs. Presets preview before/after values then apply one command. Outputs expose prerequisites and known storage estimates.

**Validate study** lists errors/warnings linked to objects/settings and Locate actions. **Run** validates, captures frozen inputs and queues; subsequent project edits cannot affect those inputs. Run details include captured model/settings/assets and actual engine/script/runtime identities. Unknown historical provenance reads **Unknown**.

Observed job states: queued → validating → preparing → meshing → running → postprocessing → succeeded, with cancelling/cancelled/failed/interrupted alternatives. Show real progress when available; otherwise use indeterminate progress and phase text. Meshing completion does not imply run completion. Success requires observed successful exit and valid expected outputs.

Failure gives phase, useful process message/exit information, logs/partial output and relevant actions: **Show details**, **Locate setting**, **Retry captured inputs**, **Run current project**. Meshing failure prevents engine launch. Cancel enters Cancelling, waits for termination, then reports Cancelled. The window stays responsive.

Rerun distinguishes captured inputs from current project and discloses changed engine/script identity. Queue is initially serial; concurrency controls remain unavailable until verified isolation. Run removal/archive previews storage/shared dependencies and cannot invalidate another run.

## Results

Left run catalog includes method, scenario, timestamp, observed status and integrity. Query bar: quantity, band/bandwidth, weighting, source basis, receiver domain, time. All update one controller. Map/plot/table/export consume the same typed dataset and generation token.

Default arrangement links spatial context, response plot and numerical receiver table. Selecting any receiver selects its persistent context-qualified identity everywhere and highlights/frames it without changing dataset. Preserve selection through a band switch where valid, otherwise explain why it cannot apply.

Each quantity states physical meaning, units/reference, band definition, weighting, source basis, receiver domain, temporal axes and derivation. Missing/unavailable/invalid fits differ from zero; plots visibly gap missing data. Legends show explicit limits/scale and saturation. Label display interpolation separately from calculated samples.

Display changes never start an unannounced calculation. A computational derivation has an explicit action and provenance. Loading indicates query context; stale responses cannot replace newer selection. Externally changed/missing files update integrity and invalidate affected caches. Historical outputs retain original geometry/context and never silently remap onto current model.

**Export numerical data** previews query and exports underlying samples with round-trip-safe precision, semantics and validity/missing states. Figure export includes units, legend, query and run context. A screenshot of a table is not numerical export.

## Compare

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

Execute the identical A05 loop in current wx shell and Qt 6 candidate: open the real teaching-room project; select surfaces; assign material; undo/redo; run an existing method; inspect real point-receiver output; save upgraded copy; reopen and compare identity/effective engine inputs. Repeat relevant checks with industrial fitting zones. Record pass/fail/not-run and evidence separately per frontend.

Assess renderer hosting/context lifecycle; event-loop responsiveness; mouse/key/focus routing; accessibility; native dialogs, DPI/monitor changes, translations; model/command reuse; standalone/model/toolkit extension compatibility; packaging/cold launch. Static visuals cannot establish a passing prototype. Qt needs demonstrated gains and a concrete renderer/extension migration plan. Current wxAui/OpenGlViewer integration makes a wx shell the lower-cost initial hypothesis. Final selection belongs to A06 after A05 evidence.

## Usability protocol

Use identical corpus/task wording for baseline and redesign: correct import units; bulk-assign materials; create receiver array; configure/start study; find receiver result; compare treatments. Measure completion, critical errors, assistance, active task time and navigation actions. Keep human results separate from automated checks.

Set explicit improvement targets after baseline measurement; do not invent them. Scientific meaning, data loss and false-success reporting permit zero regressions. Representative-user reviews at Beta 2/4 retain participant/task context and observations. Until performed, usability improvement, screen-reader operation, trackpad behavior and multi-monitor/high-DPI behavior are **not run**.

## Ownership and next action

A02 owns this specification/SVG only. Integration owns contracts, identities, selection/query and build/bootstrap. Workspace modules consume those services without local substitutes. Next: connect to A04, execute A05, then record A06 with observed evidence and temporary adapters.
