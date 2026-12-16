# Browser A07 walkthrough — WB-A07-C2

Date: 2026-12-01 (Europe/Madrid). Open the latest I-Simpa Workbench 02.html.
File → Examples & lifecycle demo → Open industrial example opens a separate
24 × 16 × 6 m hall. Current work stays in Recent projects. Browser gestures remain
two-finger pan, pinch zoom and right-drag orbit.

## How to read the interface

The three workspaces follow the work you are doing. **Model** describes the room
and its acoustic objects. **Calculate** describes what you want to obtain and how
to obtain it. **Results** reads a particular captured run. Returning to Model and
changing a material must never silently change a result you already calculated.

Placement follows scope. **File** manages complete projects, scenarios and CAD
revisions. **Create** adds objects. The **tree** finds and selects existing objects;
**Properties** edits the selection. **Project data** manages definitions shared by
many objects, such as materials. **View/Display** changes how you inspect the scene.
**Tools** contains specialist operations for the current workspace. This explains
the intended organization; finding an operation only through Tools may still be a
discoverability issue worth reporting.

You do not need to use every tool in every project. The following sections explain
when each becomes useful, then offer a small experiment.

## 1. Understand what the model contains

The industrial example is a 24 × 16 × 6 m hall: one enclosed **Space**, with a
volume of 2,304 m³. A Space represents actual enclosed air. A **group** organizes
objects, much like a CAD layer; it does not create another air volume. A **fitting
zone** describes a region containing distributed equipment or obstacles for a
suitable propagation model. In this example it occupies only an 8 × 4 × 3 m
equipment area (X=8–16, Y=2–6, Z=0–3 m), not the entire hall. Small wireframe
blocks illustrate the distributed equipment; they are not extra acoustic faces.
The working-position receivers are outside this area. Sound may enter, travel
through and leave it; sources and receivers may also be inside a fitting zone. It does not add enclosing walls. A **mapping surface**
is a virtual sampling area, not a physical floor or absorber.

Try selecting each in the tree. Notice which properties change and which objects
contribute to the enclosure. This distinction prevents a common mistake: treating
a calculation region as a piece of room geometry.

## 2. Organize objects with groups

Use **Tools → Groups** for membership and hierarchy changes. Groups belong in
Model because they organize editable objects. The tree is the quick selection
route; the group editor handles less frequent operations such as renaming a whole
hierarchy or removing an empty group.

For example, group machines by production line so that you can select or hide them
together. Create an empty source group, move a machine into it, rename it and try
Undo. Ungrouping removes membership; it should not delete the machine.

## 3. Understand point receiver direction

A point receiver answers “what happens at this position?” Its orientation answers
“which way does it face?” Orientation matters for directional reception; an
omnidirectional receiver has no preferred listening direction.

**Tools → Receiver properties** supplies the specialist direction editor. A vector
specifies a direction, a target point specifies where to look, and a linked object
keeps the receiver aimed at an object as that object moves. Select a receiver,
link it to a machine and move the machine. Remove the target to see the repair
state. A missing target must not silently become an arbitrary direction.

The browser stores directional intent. Qualified directional processing remains
native implementation work.

## 4. Understand fitting zones

Select the equipment region and choose **Edit fitting zone**. Its properties belong
with the selected object because different regions can describe different equipment
densities. The inside point identifies a location within the intended region;
a scene binding associates a region with existing boundary faces when appropriate.
This example uses an independent cuboid, so it does not follow the hall walls.

The frequency-dependent coefficients describe the fitting model's absorption,
interaction/mean-free-path and reflection behavior. They are specialist physical
inputs, not decorative density controls; native evaluation and coefficient
conventions still need qualification.

Expand **Acoustic parameters · 27 bands** to edit the spectra. Choose Absorption
or Mean free path, select bands (Shift-click extends the range), clear values you
want to replace, and press **Interpolate**. Only selected blanks are filled;
known values remain unchanged and end bands use the nearest known value.
Reflection laws are categorical and cannot be numerically interpolated. All
required numeric bands must be filled before Apply.

For a scene-bound region, try moving the inside point outside: Apply should fail. Detaching a
binding keeps the current region geometry but stops following its original faces.
Use explicit conversion to cuboid only when bounding-box geometry is intended.

## 5. Choose where to calculate maps

A point receiver gives one location's response. A mapping surface samples many
locations to show spatial variation, such as sound level across an audience area.
**Create → Mappings from surfaces** creates these virtual domains using existing
faces as a geometric starting point. The offset places sampling above or below
the face; spacing controls sample density, rather than acoustic material quality.

A bound mapping follows its face. An independent mapping can have **Properties →
Exclusion loops**: holes where you do not want samples, such as an equipment
footprint. These exclusions change the sampling domain and area, not merely its
appearance. Try an exclusion entirely inside a plane, then one touching its edge.
The latter must be rejected. Detach a bound mapping before editing independent
exclusions so there is no conflict over which geometry controls it.

## 6. Inspect without editing the room

**View → Named views & interior inspection** saves camera positions so you can
return to a useful inspection angle or repeat a report image. Interior look keeps
the eye in place while turning the view. Projection, section cuts and Display
options help expose obstructed objects; they do not remove acoustic surfaces.

Normals show which side is the front of a face. Showing arrows is a display action;
reversing a face is a protected geometry action because front/rear assignments can
matter. Save an interior view, orbit elsewhere, restore it and export an image.

## 7. Distinguish adding geometry from updating CAD

**Tools → Geometry tools** inspects geometry problems and imports additional mesh
geometry. Units and axis choices matter: a millimetre file interpreted as metres
would produce a very different room. Review the placement, material and physical
role before applying an import.

**File → Update geometry** replaces an existing CAD revision through correspondence
review. It belongs with project lifecycle because the purpose is to preserve work
across revisions: assignments, sources and receivers should survive where their
identities remain meaningful. It is not the same operation as adding another mesh.
Use the Laboratori lifecycle demo for this exercise. Review changed/new faces,
apply, then Undo. Ambiguous correspondence requires your choice, not a guess.

## 8. Separate library definitions from assignments

**Project data → Library management** manages reusable materials and spectra.
A material defines acoustic properties; assigning it connects that definition to
a face. This is why editing a shared definition is separate from changing one
selected wall's assignment. A spectrum describes values across frequency bands.

Import or duplicate a material, assign it, then review replacing its uses before
removal. Try sparse spectrum interpolation: selected empty bands are filled from
known anchors, with the nearest value held beyond the last anchor. Unsupported
native library files can be retained as originals; retention does not mean their
coefficients have been read.

## 9. Request a calculation

In **Calculate**, start with outputs: the quantities you want to inspect. Choose
receivers/sources, frequency bands and an applicable method. There is one shared
band selector: a band is available when at least one selected method supports it.
Expand Coverage by method to inspect each effective subset. The connected demo
methods currently use 50 Hz–20 kHz; unavailable backends do not advertise a guessed
frequency range. Method settings then
tune that calculation. They belong here because they describe a run rather than
an individual wall. A mesh is a computational subdivision required by some methods;
it is not another architectural model.

Review native options under the chosen method and **Tools → Meshing**. Store or
discard edits before leaving. The browser can test requests, validation and failure
states; it cannot prepare a real native mesh or run the scientific engines.

## 10. Try alternatives without losing the baseline

**Tools → Parameter studies** creates systematic trim/delay variants. This is useful
when comparing several explicit input changes, rather than manually overwriting
one setup repeatedly. It does not introduce an optimization objective or rank a
best answer for you. Queue variants and inspect their captured inputs and logs.
The browser's solver values are synthetic: use this to assess the workflow.

## 11. Read results in their original context

A captured run retains the inputs that produced it. **Compare values** compares
scalar outputs, while **Compare responses** overlays time-dependent energy data.
Those are different questions, so they have distinct actions within Results.
If Energy echogram was requested for point receivers, **Echogram** appears beside
the SPL quantities even while a mapping is selected. Clicking it switches to a
captured point receiver and its response. You can also choose **Receivers → Point
receivers → Echogram**. A run without captured echogram data cannot display one;
request Energy echogram and point receivers in Calculate and create a new run.

**Tools → Result catalog** manages names, archives and retained files. Renaming a
run changes its display label, not its raw data. Archiving reduces clutter without
recalculating. Try both, then return to the captured input details.

## 12. Bring in a reference carefully

**Tools → Reference data** belongs in Results because imported traces are evidence
for interpretation/comparison, rather than room geometry. A trace needs its
receiver position, band, units and calibration meaning: two similar-looking curves
are not necessarily comparable. Import a time,value CSV and check those fields.
A moved receiver should prevent an apparently equivalent overlay. A level trace
must not be treated as a pressure impulse response or used to invent room audio.

## 13. Explore and edit analysis separately

**Tools → Charts & time inspection** groups deeper inspection of captured data:
frequency ranges, time cursors, exports and editable derived tables. A derived copy
lets you annotate or manipulate values while preserving the original run.

Create a derived table and change a value; the raw capture should stay unchanged.
Inspect unavailable metrics and their missing prerequisites. Optional spatial
playback demonstrates particle/intensity controls using a labelled design fixture;
it is not a ray-traced path or calibrated physical vector field.

## 14. Save the study and communicate findings

A **report** selects captured data and figures for communication. A **project file**
preserves the editable study, scenarios, captures and original assets so work can
continue. An image or report therefore cannot replace saving the project.

Store a report definition, export it, then save and reopen the complete project.
Check that bindings, exclusions, material snapshots, references and derived tables
return. Earlier runs should retain their original definitions after later edits.

## 15. Know which tools are optional

**Tools → Console & extensions** is for specialist inspection and future extension
integration. Normal room work does not require scripting. The browser refuses
native Python execution rather than pretending a script ran.

**Preferences** manages your working environment: layout recovery, language
fallback and local project backups/cleanup. These choices concern the interface
and local storage, which is why they are separate from room Properties. Export a
backup before experimenting with removal of an inactive local project.

## What to tell us after trying this

Describe what you expected to find, where you looked, and what the control actually
did. Confusion about placement or meaning is useful design feedback, even if the
button technically works. You do not need to complete every specialist exercise.

This guide explains the browser design candidate. Native numerical execution,
complete parser/writeback support, physical-device behavior and representative-user
acceptance remain separate work; formal A07 remains pending.

## Linked reflection example

Open File → Examples & lifecycle demo → **Open Laboratori reflection example**.
This reads saved EASE paths; it does not run a new simulation. Choose a source /
receiver pair and band. Click a peak to highlight its route and reflecting faces;
click a route face button to inspect that surface. Use the divider or float/open
the Reflection paths pane in another window for simultaneous inspection.

**Haas diagram** is optional. Its approximate study boundary helps investigate
late reflections; it is not a universal audible-echo or EN pass/fail test. Without
a saved direct arrival the chart uses absolute axes and Haas is unavailable.
**Hide echoes coming from** excludes whole paths hitting selected faces or groups.
It is a viewing filter, not an acoustic edit. The example's material-based groups
are explicitly labelled because the export contains no CAD layer names.

Try First 100 ms, Full response, drag/pinch navigation and Stack bands. CSV and
chart PNG/SVG retain the active exclusions. Reports currently show all saved paths
with no exclusions and Haas off, explicitly labelled. Data and interpretation
explains the saved-band metadata and source/material caveats. Use the adjacent
import review for another supported reflection JSON or viewer HTML file.
