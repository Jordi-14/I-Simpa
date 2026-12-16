# I-Simpa fork redesign plan

**Execution milestone — 16 December 2026:** the bounded direct + first-order
specular workflow is implemented under [Decision 0059](decisions/0059-first-order-reflection-workflow.md)
and the [frozen acceptance profile](acceptance/first-order-reflections-v1.md).
Its [scoped evidence](gates/first-order-reflections-20261216.json) covers physical
patches, complex pressure components, captured reflection inspection,
comparisons, persistence and the separate Laboratori treatment demonstration.
This is the initial conventional S08 slice. Higher orders, the finite-boundary
S20–S23 engine, hybrid S10, wider platform qualification and task closures retain
their existing requirements.

Updated 2026-12-03 (Europe/Madrid). This execution plan contains **70 planned work
packages: 41 application tasks, 24 scientific tasks (S00–S23), and five upstream
contribution tasks (U00–U04)**. All 61 previously planned task IDs are retained;
nine new packages, S15–S23, add explicit EASE calculation coverage, authorized
Soundvision exchange, and the frequency-dependent 3D finite-boundary path engine.
It retains the design-readiness gate, architecture alpha, six cumulative betas,
and release readiness.

**Project direction:** develop an open-source modernization in a traceable
I-Simpa fork, reuse suitable open-source components, and make a genuine attempt
to contribute the major redesign upstream. An independently hosted application
can remain an I-Simpa fork. A new repository, abandonment of upstream history,
or a rewrite of working numerical engines is not the default next step.

**Planning status:** EASE acoustic-calculation coverage and the new 3D path
engine are explicit planned scope alongside the existing acoustic expansion
and upstream contribution. Backend choices remain conditional on qualification;
this document does not claim implementation, scientific validation, a reviewed
design, a signed contributor agreement, or maintainer acceptance. Reconcile
actual execution states with the checkout before marking tasks complete.

**Approved additions — 2026-12-02:** [`.isimpa` as the default project format](decisions/0036-isimpa-project-format.md) and [polygon-aware SPPS receiver sampling](decisions/0037-spps-polygon-aware-receiver-sampling.md). These are allocated to existing packages. The bounded native `.isimpa` implementation is now recorded in [Decision 0038](decisions/0038-native-project-authoring.md); polygon-aware SPPS sampling and full format/platform qualification remain pending. Package count, task states and release dependencies remain unchanged.

Task dependencies and execution states belong in [tasks.yaml](tasks.yaml);
evidence and limitations belong in [status.md](status.md). The earlier
2026-11-28 reconciliation described 61 packages; preserve its recorded states
and evidence. The 2026-11-29 scope is integrated with the repository ledger,
status, decisions and planning validator under
[Decision 0010](decisions/0010-expanded-scope-staging-and-geometry.md). S15–S23
are pending; existing task states and evidence are preserved in the
[reconciliation record](reconciliation-2026-11-29.md). See the prior
[reconciliation record](reconciliation-2026-11-28.md). The originally linked
external Library brief was not supplied and is not a hidden source of requirements.

[Decision 0011](decisions/0011-agent-workbench-review-and-response-views.md)
records the requested agent workbench review, corrected point-response
presentation, independent comparison scales and explicit prototype-input
persistence scope.

[Decision 0012](decisions/0012-full-ui-review-and-readiness.md) and the
[full UI review](reviews/2026-11-29-full-ui-review.md) map the expanded scope to
the existing three workspaces. The shell is retained; project lifecycle,
legacy-editor, typed-result, scientific-input, job/error and report/study design
gaps remain explicit before A07. The agent review is supporting design evidence.

Sections 1–13 define application delivery; Section 14 defines finished-product
capabilities and scientific qualification; Section 15 defines reuse, fork
maintenance, and the upstream contribution route. **Section 16 defines EASE
4.4/5 acoustic-calculation coverage and exchange scope; Section 17 specifies the
new frequency-dependent 3D path engine.** These requirements are included here;
no absent external report is needed to discover their intended behavior.

**2026-11-29 change boundary:** expand S01/S04 contracts, S02's independent
corpus, and the affected design examples; retain S08 as the conventional
specular baseline. S20–S23 implement and qualify finite surfaces, missed-centre
contributions, physical edges and apertures as a separate extension. New Q5,
QP and QS milestones identify that extension, EASE calculation coverage and
authorized manufacturer exchange independently. None silently becomes a
prerequisite for the original native-workflow betas.

**Current direction: validate a strong design before implementing betas in the
fork.** The sibling web prototypes explore interaction and visual design with
illustrative data. Existing native work is preserved as technical evidence.
The production language direction is accepted below; desktop hosting,
scientific parity and beta readiness remain unqualified. New beta feature implementation waits for A07 and A06; bounded
technical experiments may resolve design feasibility without completing beta tasks.

**Working order accepted 2026-11-28:** finish everything practical in the browser
workbench first, then prioritize project opening/import/update and recovery flows,
also prototyped on the web where useful. Ordinary frontend review must not require
a desktop rebuild. Native integration and packaged qualification follow the
reviewed design. Legacy-project fixtures, compatibility contracts and read-only
checks start early; compatibility is not deferred with the opening screens.
[Decision 0003](decisions/0003-web-first-design-and-legacy-compatibility.md)
defines this order without changing the production stack or release platforms.

[Decision 0013](decisions/0013-browser-project-lifecycle.md) implements the browser
project-lifecycle design: New/Open/Recent, complete portable studies, scenario
isolation, protected imports, reviewed CAD updates and recovery. The
[lifecycle specification](project-lifecycle.md) and [guided demo](project-lifecycle-demo.md)
record scope and evidence. This does not close native compatibility or A07/A05/A06.

# 1. The mandate for Codex

[Decision 0020](decisions/0020-device-navigation-and-trackpad-demo.md) records
application navigation by input device: free two-finger pan and pinch zoom for
trackpads, wheel/surface zoom for mice and Magic Mouse, with existing orbit/pan
fallbacks. Production host identification/overrides remain planned. The browser
demo deliberately uses only the trackpad scroll mapping for the user's current
frontend review; no Auto detector or input-profile setting is added there.

[Decision 0019](decisions/0019-opposite-diagonal-section-planes.md) adds the
requested X = −Y, X = −Z and Y = −Z orientations to the same selector. Their
normalized sum coordinates use the existing perpendicular-metre offset, Flip,
rendering/inspection and data-preservation rules; qualification states remain
unchanged.

[Decision 0018](decisions/0018-diagonal-section-planes.md) adds X = Y, X = Z and
Y = Z to the same section toolbar, with signed perpendicular offsets in metres
and consistent rendering/selection. These remain viewport controls; project,
calculation and qualification boundaries are retained.

[Decision 0017](decisions/0017-section-toolbar.md) refines section control placement:
a compact toolbar reserves space above each 3D canvas, wraps on narrow views and
travels with split/detached viewports. It replaces the obstructing overlay while
retaining the section's geometry, selection and qualification boundaries.

[Decision 0016](decisions/0016-model-section-views.md) implements the next bounded
Model design task: view-only section planes with consistent picking/highlights,
shared split/detached Model state and labelled cutaway export. It does not change
acoustic geometry or close the remaining normals, repair or fitting-zone work.

[Decision 0014](decisions/0014-compact-workbench-information.md) sets the compact
information hierarchy: one contextual title, controls and units first,
supplemental help on demand, and visible errors/consequences. It retains the
three-workspace shell and all qualification boundaries.

[Decision 0010](decisions/0010-expanded-scope-staging-and-geometry.md) records the accepted 70-package reconciliation, staged coverage, FP-01 gate and method-specific geometry policy.

[Decision 0009](decisions/0009-output-approaches-and-shared-settings.md) defines per-output approach selectors, shared Method settings, versioned requests and captured calculation provenance.

[Decision 0008](decisions/0008-clipped-mapping-cells-and-3d.md) defines complete boundary-cell sampling, captured clipped footprints and linked Plan/3D mapping views.

[Decision 0007](decisions/0007-run-aware-results.md) defines run-aware Results layout, query normalization and map-first inspection for mapping studies.

[Decision 0006](decisions/0006-workspace-panel-roles.md) defines workspace-specific panel roles, independent Calculate docking and on-demand project reference.

[Decision 0005](decisions/0005-output-led-calculate.md) defines the output-led Calculate browser design and its remaining integration work.

[Decision 0004](decisions/0004-three-workspace-navigation.md) supersedes the original four-workspace layout: Model | Calculate | Results, with comparison inside Results and global calculation activity. All planned calculation and reporting capabilities remain in scope.

Implement a complete redesign of I-Simpa’s user experience around three workspaces:

| Workspace | Purpose |
|---|---|
| **Model** | Prepare geometry, materials, sources, receivers, fitting zones, and other acoustic objects. |
| **Calculate** | Configure methods and outputs, validate inputs, manage calculations, and recover from failures. |
| **Results** | Explore captured runs, compare scenarios through linked maps/plots/tables, and export/report. |


**Everything needed to deliver that experience is modifiable within Decision 0002:** UI components, renderer integration, project model, commands, persistence, import/export, job execution, result processing and extension integration. Changes to the accepted language boundaries require an explicit decision revision.

Preserve scientific behavior and existing project meaning. Any change to numerical methods or parameter semantics needs a specific justification and separate validation.

**Reuse and contribution requirements:** audit existing I-Simpa components
before replacing them, evaluate suitable external open-source implementations
before writing new numerical or geometry algorithms, and record why a custom
implementation is necessary when no candidate meets the requirements. Prefer
small, versioned adapters and shared services to copying whole applications.
Preserve upstream history and attribution, keep reusable fixes separable, and
prepare the complete redesign for review as one coherent contribution or a
coordinated PR series. Maintainer acceptance is an external outcome; it does
not block continued development or an independently released open-source fork.
Section 15 defines the contribution evidence and the eventual submission step.

**Fork requirement accepted 2026-11-27:** external CAD remains the normal route
for complex room construction and revisions. The fork must preserve acoustic
work through a reviewable **Update geometry…** workflow. Reliable source
identities take priority, geometric matching supplies fallback evidence, and
uncertain correspondence requires review. A complete CAD modeler is not required.
See [Decision 0001: CAD round trips and geometry updates](decisions/0001-cad-roundtrip-and-geometry-updates.md)
for the preservation policy and acceptance checks. This is an implementation
requirement, not a feature already delivered by the prototypes.

**Legacy coverage and usability gate:** every supported old-UI workflow needs
a reachable equivalent preserving scientific meaning and project data. The
[legacy capability inventory](legacy-parity.md) records current web coverage,
gaps and qualification steps. Expand it during A01–A03/A07 and maintain it
through R01. Visual approval alone does not establish functional parity.

The [Model and Room Properties review](model-room-data.md) adds named-space and
total volumes, a persistent room-data entry point, custom-material editor parity,
geometry protection with opt-in surface/corner editing, Material/Group coloring,
reviewed surface deactivation, clear object-specific calculation inclusion and
real detachable desktop panels. Named Spaces arise only from multiple detected
enclosed air regions. ROOM-01 through ROOM-12 capture the follow-up review cases.
The web-prototype implementation and its evidence are recorded in that review;
production backend, CAD, scientific and desktop-host qualification remain pending.

The [receiver hierarchy review](receiver-hierarchy.md) organizes Model as
Surfaces, Sources and Receivers, with Point receivers and Mapping surfaces.
The prototype restores the EASE audience-area geometry and keeps the seven
listeners for individual inspection. Sampling domains remain distinct from
physical surfaces and from the metric selected in Results.

Keep that hierarchy throughout the scientific expansion. A Mapping surface
owns an editable sampling domain and a versioned sampling definition. A method
can derive pressure sample positions or a native receiver discretization from
it, with distinct result semantics. Generated map samples do not flood the
Point receivers list. Choosing SPL, STI, phase, or another supported metric
changes the Results query, not the modeled surface. The seven listeners belong
to the prototype fixture; they are not a product receiver-count limit.

Codex should first complete the design-readiness process below. After that gate and desktop hosting/integration qualification, execute beta tasks through working increments: choose the next unblocked task, implement, verify and integrate it. Routine implementation choices should be resolved from the specification and repository evidence.

The brief identifies the source examined for the plan and requires Codex to inspect its actual checkout before making changes. The public 1.4 preview and application build provide the initial reference point. [GitHub](https://github.com/Universite-Gustave-Eiffel/I-Simpa/releases/tag/v1.4.0_snapshot_14_01_2026)

## Accepted production stack and ownership

The user accepted [Decision 0002](decisions/0002-production-language-and-application-boundaries.md):

| Layer | Technology and rule |
|---|---|
| Interface | **TypeScript + React** for all three workspaces. |
| 3D viewport | **TypeScript + Three.js**, with large-model rendering and picking qualification. |
| Application services | **Python**, owning the authoritative project, commands/undo, validation, saving/recovery, import coordination, frozen runs, jobs and result semantics. |
| Acoustic engines | Preserve the existing **C++ SPPS and CTR/TCR engines** and their scientific meaning. |
| Extensions | **Python**, through a versioned application API and the same commands as the UI. |
| Desktop hosting | Local desktop packaging; qualify the host during A05/A06. **Qt WebEngine is a candidate**, not a selected dependency. |

React displays state and requests commands over a typed, versioned local API.
It must not own a second editable project, serializer, selection authority or
result-query authority. Python validates and commits edits, then publishes state
revisions/events. Presentation-only camera/layout state and uncommitted drafts
may live in React. Qualify efficient bulk transfer for geometry and results.
DXF parsing runs behind the application-service boundary using a qualified
library; no parser is selected by this language decision.

Core study workflows must operate locally and offline, including DXF import and
calculation. Package frontend assets, the Python runtime and native engines on
each supported platform. A06 qualifies desktop hosting, transport, lifecycle,
performance, accessibility, extension migration and packaging. It does not
reopen the accepted stack without a documented blocker and explicit decision
revision. Design-first A07 and real-workflow A05 remain prerequisites.

## Required desktop platforms

The redesign must preserve I-Simpa's desktop functionality on **Windows,
macOS Intel, macOS Apple Silicon and Linux**. These are release requirements,
not optional ports. macOS Intel (x86_64) and Apple Silicon (arm64) require separate
qualification; Apple Silicon must have a native arm64 execution path for the
application runtime, native dependencies and engines. Intel emulation alone is
not sufficient. Separate macOS packages or a qualified universal package are
acceptable.

A07 records minimum OS versions, Windows/Linux architecture targets and the
supported Linux distributions/package formats. Unresolved version details do
not remove any of the four required platform lanes. A06 must reject a desktop
host or dependency strategy that cannot support them. Begin build/install and
core-workflow checks in the foundation and repeat relevant checks at each beta;
B6/R02 require the full [platform qualification matrix](gates/platform-qualification.md).

Each lane must support local/offline open, edit/undo, direct DXF import/update,
calculation/cancellation, results/export and safe save/reopen/recovery, with
legacy workflow parity. Package compatible Python, engines, meshing/import
libraries and web-rendering dependencies. Test native dialogs, shortcuts,
filesystem behavior, rendering and install/launch. A build on one platform does
not qualify another. Required missing checks remain not run and prevent a
cross-platform release-readiness claim.

# 2. Release order and implementation order are different

This is the most important organizational decision.

**Beta releases are cumulative checkpoints. Development follows dependencies.**

Every B1–B6 task additionally requires A07 and A06. The phase tables below
show feature-specific dependencies; the reconciled `tasks.yaml` includes
those two global prerequisites explicitly. Early-work permissions below cover bounded feasibility
experiments only until both gates pass.

For example, result readers can be improved while the application shell is being built. The job supervisor can be developed before the material editor is complete. Neither needs to wait for the beta in which its functionality becomes fully visible.

| Phase | Checkpoint | User-visible promise |
|---|---|---|
| **Design** | A07 — Design readiness | Reviewed interactions, visual system, realistic prototype flows and usability evidence before beta implementation. |
| **0** | Internal foundation alpha | A real project completes the accepted architecture’s open/edit/run/read/save loop. |
| **1** | Beta 1 — Safe workstation | Coherent navigation, shared selection, dependable editing, safe saves, and basic calculation/result access. |
| **2** | Beta 2 — Model preparation | Precise geometry interaction, materials, acoustic objects, focused modeling, and safe reimport. |
| **3** | Beta 3 — Trustworthy simulations | Clear setup, immutable inputs, responsive execution, honest failures, cancellation, and reruns. |
| **4** | Beta 4 — Integrated analysis | Linked maps, plots, tables, supported metrics, and exact numerical export. |
| **5** | Beta 5 — Design decisions | Scenarios, comparisons, parameter studies, reference data, reports, and expert workflows. |
| **6** | Beta 6 — Daily-use qualification | Performance, accessibility, compatibility, guidance, extensions, and supported-platform packaging are qualified. |
| **7** | Release candidate | Stabilized candidate, complete evidence, migration notes, and publication-ready deliverables. |

Every beta must support an ordinary study from opening a project through calculation, result inspection, and safe saving.

Performance, accessibility, and compatibility work begin with the foundation. Beta 6 completes their qualification.

## Three product deliveries and an upstream workstream

| Delivery | Scope | Completion boundary |
|---|---|---|
| **I — Modern I-Simpa** | New application, complete legacy workflow parity, safe CAD updates, native engines, maps/metrics, migration, and offline desktop packages. | A01–R03 and the applicable Q0/native evidence. This is a substantial upstream redesign on its own. |
| **II — Electroacoustic analysis** | Coherent SPL/phase, comb filtering, source/DSP models, sub arrays, delay studies, qualified early reflections, intelligibility, and qualified line arrays. | Q1–Q3, with S09 allowed earlier when ready. Every shipped feature has its own evidence and limits. |
| **III — Advanced room acoustics and EASE calculation coverage** | Validated coherent/energy combinations, EASE-class calculation/analysis families, the frequency-dependent finite-surface/edge engine, and low-frequency wave studies including modes and standing waves. | S10, Q4, Q5 and QP are independently scoped milestones; QF/S14 is required for the full expanded physical-capability claim. |
| **Upstream contribution** | Preserve contribution readiness, prepare reviewable changes, and attempt the major-redesign PR or series. | U00–U04. Preparation, submission, and acceptance are separate recorded states. |

These are scope groupings, not a mandatory serial schedule: hybrid feasibility
and wave research can run in bounded parallel lanes. Delivery I and its major
upstream submission need not wait for all of II or III. Conversely, the six
application betas do not establish that the complete acoustic expansion works.
The release manifest names the included Q milestones and unavailable features.
No maintainer response or acceptance is a dependency of a local product gate.
QS/S19 qualifies authorized Soundvision exchange separately. File/database
access does not silently block analytic/open-source studies or establish
physical capability parity. QP is acoustic-calculation coverage, not a promise
of byte-identical proprietary algorithms or every EASE file/database format.

# 3. Phase 0: establish the foundation and qualify the architecture

### Tasks

| ID | Task | Dependencies | Owner |
|---|---|---|---|
| **A01** | Audit repository, build, architecture, capabilities, and integration risks | None | Integration |
| **A02** | Specify interactions and concrete visual references for the three workspaces | None | UX |
| **A03** | Establish project, result, extension, numerical, performance, and usability baselines | None | Fixtures/QA |
| **A04** | Define shared application contracts and module ownership | A01, A02, A03, S01 | Integration |
| **A07** | Validate design readiness and record the reviewed design baseline | A02, A03 | UX/Integration |
| **A05** | Implement a complete functioning integration prototype | A04, A07 | Integration |
| **A06** | Qualify and record desktop hosting and stack integration | A05 | Integration |

**A01, A02, and A03 should run in parallel.**

A01 must establish what exists and how it behaves. A02 defines the intended experience. A03 establishes the evidence needed to avoid losing functionality or changing scientific meaning.

A01 and S00 also create a component-extraction and reuse inventory: native
executables, libsimpa, meshing/preprocessing, project/result I/O, metric
postprocessors, and GUI-coupled orchestration. Record callable interfaces,
actual build/install targets, data/working-directory assumptions, licenses,
platform evidence, and regression fixtures. Reuse a proven component through
a narrow interface before considering replacement. Section 15.2 specifies the
starting inventory.

A03 establishes the native/reference baseline; S02 later extends it with
independent acoustic fixtures. A03 must not depend on S02. S01 supplies the
scientific contracts required to close A04 and does not depend on A04, so the
contract gate remains acyclic.

## Design readiness comes before beta implementation

A02 is reopened for the strengthened design requirement. Deliver a coherent
visual system and an interactive prototype covering all three workspaces,
including empty, loading, mixed, invalid, failure, recovery and unavailable states.
Use the existing web explorations to compare options and converge on one design;
the accepted TypeScript/React direction does not itself qualify desktop hosting.

Continue the existing-study Model/Calculate/Results experience on the web
before prioritizing project-lifecycle screens. Then complete the web New/Open,
import/update, migration and recovery walkthroughs before A07 closes. Browser
design evidence and real `.proj` compatibility evidence remain distinct. Keep
the legacy corpus and [compatibility cases](gates/legacy-compatibility.md) active
through A03/A04/S01 while the screen order follows Decision 0003.

[Decision 0015](decisions/0015-movable-and-discoverable-walkthrough.md) records the
user's lifecycle-demo review: movable guide, explicit File menu paths and direct
action buttons. Plan a similar optional walkthrough in beta and production with
a smaller, self-contained room, available through Help/Examples and using the
ordinary project/calculation services. This is onboarding work within the existing
design/implementation/packaging scope; the theatre browser fixture and native
qualification boundaries remain distinct.

A07 must satisfy [the design-readiness checklist](gates/design-readiness.md):
realistic engineering walkthroughs, direct DXF import and CAD revision review,
keyboard/focus and responsive layouts, representative-user observations,
measured baseline and agreed usability targets, and resolution of blocking
findings. Record the user's review of the concrete design revision. This
instruction authorizes preparing the design, not claiming that review occurred.

A05 starts after A07; already written native experiments remain provisional.
A06 then verifies that the accepted stack and selected host deliver the reviewed design using
real projects and calculations. Every beta task requires both A07 and A06, even
where its algorithm can be explored earlier against fixtures. A missing human
review or not-run required design check keeps A07 open. Other independent design
and feasibility work can continue.

Before A07 closes, define supported platform/version targets, DXF support scope,
release scope, effort ranges and major risks. The six betas are capability gates,
not dates or a delivery estimate. Design changes after A07 update the baseline
and affected checks before their implementation proceeds.

## The prototype must complete a real workflow

A05 must demonstrate:

1. Open an existing project.
2. Select surfaces.
3. Assign a material.
4. Undo and redo.
5. Run an existing calculation.
6. Inspect an actual receiver result.
7. Save an upgraded copy.
8. Reopen it without losing meaning or identity.

Use real project data and real outputs.

Demonstrate the native engine path from the new host without requiring the
legacy GUI to own the live project. Exercise real configuration, scene/mesh
preparation, expected output readers, and failed-output handling. A GUI-free
build option is useful evidence, but it does not by itself qualify a complete
installed application or the other platforms.

## Qualify one desktop host and integration path

Follow Decision 0002. A05 must exercise the accepted React/Python/C++ stack
using the real workflow, with the existing application as the behavior baseline.
The native Qt-widget experiment supplies service code and technical evidence;
it is not an alternative production frontend. Evaluate Qt WebEngine or another
suitable local host against the same requirements.

A06 records host and transport, renderer/event-loop lifecycle, input/focus routing,
accessibility, platform behavior, efficient geometry/result transfer, extension
migration and offline packaging. Qualify Three.js rendering/picking against the
baseline corpus. A blocker requires a documented architecture revision rather
than silently substituting languages or maintaining two production frontends.

After A06, keep one production frontend, retire superseded UI experiments from
the production path, and record temporary adapters and replacement tasks.

The old GUI may remain as a separately built development/reference tool for
regression and migration checks. It must not become a second authoritative
project implementation in the shipped workflow. This transition preserves
upstream reviewability without requiring two permanent production frontends.

## Contracts that must exist before broad parallel implementation

A04 must establish:

- Persistent, context-qualified entity identities.
- Typed properties and units.
- Atomic editing commands and undo.
- Shared selection.
- Geometry correspondence and split/merge lineage.
- Validation issues tied to actual objects.
- Engine capabilities.
- Immutable run inputs.
- Job states and events.
- Typed result datasets.
- One shared result-query controller.
- Export requests and extension actions.
- Versioned TypeScript/Python command, state-revision and event transport, with stale-request rejection and efficient bulk data transfer.

**Scientific contracts are part of A04:** close S01 alongside A04 before
broad production implementation. Distinguish complex transfer functions,
signed pressure responses, band-energy responses, legacy receiver estimators,
and derived metrics. Cover signal buses, coherence, DSP, calibrated source
assets, optional complex boundaries, method-specific geometry, receiver
sampling, and executable engine capability rules. Include physical-patch versus
mesh identities, supporting planes, real edge/aperture topology, contribution
ownership, directional response channels and the finite-path request/provenance
contract in Sections 16–17. Optional fields do not require every backend to
implement them. S01 extends the one project
model and result-query authority. Backend-internal objects and serializers
must remain behind adapters.

These contracts are what make parallel branches safe.

# 4. Phase 1: Beta 1 — a safe, coherent workstation

### Tasks

| ID | Task | Dependencies |
|---|---|---|
| **B1-01** | Authoritative model access, commands, identities, and selection | A06 |
| **B1-02** | Workspace shell, outliner, inspector hosts, docking, and project/run context | A06 |
| **B1-03** | Persistence, migration, asset resolution, safe saving, and recovery | B1-01 |
| **B1-04** | Shared controls, units, mixed values, validation, themes, density, and focus | A06 |
| **B1-05** | Beta 1 integration gate | B1-01 through B1-04 |

**Parallel work:** B1-01, B1-02, and B1-04 can proceed together when their files are separated. B1-03 follows the core identity and state implementation.

## Required behavior

Selection in the viewport, object list, table, and inspector must refer to the same entities. Editing the same property through different views must produce the same result.

Multi-selection must show shared values and an explicit **Mixed** state. Bulk operations must validate and apply atomically.

Undo should describe user intentions, such as “Assign material to 12 surfaces,” and reverse the whole operation.

The shell must distinguish:

- Editable project and scenario.
- Selected historical run.
- Unsaved changes.
- Active calculation state.

Saving must preserve original imported projects, produce an understandable migration report, and support recovery.

## Beta 1 gate

Demonstrate mixed edits across views, undo/redo, a calculation, numerical result inspection, save/reopen, and recovery from interruption.

Temporary calculation and result adapters may remain inside the new application. They already need minimum trustworthy behavior:

- The event loop remains responsive.
- Meshing failure stops the calculation path.
- Process completion is inspected.
- Expected outputs are validated.
- A failed run cannot appear successful.

A single active run is acceptable at this stage.

# 5. Phase 2: Beta 2 — precise model preparation

### Tasks

| ID | Task | Dependencies |
|---|---|---|
| **B2-01** | Viewport interaction and rendering behavior | A06, B1-01, B1-04 |
| **B2-02** | Import preview and actionable geometry diagnostics | B1-01, B1-03, B1-04, B2-01 |
| **B2-03** | Materials browser, editor, assignment, and provenance | B1-01, B1-04 |
| **B2-04** | Source, receiver, fitting-zone, and other acoustic-object editors | B1-01, B1-04, B2-01 |
| **B2-05** | Focused geometry editing and safe reimport | B2-01, B2-02, B2-03, B1-03 |
| **B2-06** | Beta 2 integration gate | B1-05 and B2-01 through B2-05 |

## Viewport

Implement predictable navigation, frame selection/all, orthographic views, an orientation control, saved cameras, clipping, and section views.

Selection must distinguish face elements, connected or coplanar regions, named groups, and acoustic objects.

Move and rotate handles must use the same commands as numerical coordinate entry. Visibility and acoustic inclusion must remain separate.

Toolkit-independent picking, traversal, and rendering experiments can start after A04. Production hosting and editing bindings wait for the relevant foundation tasks.

## Import and geometry

**Direct DXF import is required.** From a new or existing I-Simpa project,
**Import geometry…** must accept a `.dxf` file without a user-managed conversion
to another format. **Update geometry…** must accept revised DXF through the same
staged importer and correspondence workflow. A bundled parser/converter may be
an internal implementation detail; mandatory external conversion is insufficient.

A02/A07 define the supported DXF versions and entity matrix; B2-02 implements
it and B2-05 preserves acoustic work on revision. The minimum qualification path
must include 3D faces and polyface meshes plus transformed block instances and
layer-to-group mapping. Declare handling of units, missing units, coordinates,
normals, tessellation and unsupported entities. 2D drawings are not automatically
closed acoustic rooms; solid/curve conversion and optional extrusion require an
explicit supported operation. Unsupported content must be reported before Apply,
with counts and affected layers/entities; partial import requires explicit review.
See Decision 0001 checks DXF-01 through DXF-06.

The import preview must show units, transformed dimensions, axes, origin, groups, and detected issues. Cancelling it must leave the project unchanged.

Geometry problems must have a description, relevant method, affected objects, and a **Locate** action. Proposed repairs must be reviewable and undoable.

Focused modeling includes room primitives, planar surfaces, partitions, transformations, normal correction, treatment patches, and supported splitting/opening operations.

Geometry validation is method-specific. Include the user's vertex-on-edge
case: splitting the receiving edge at that location creates a shared vertex;
a rectangular boundary may contain an extra collinear vertex without changing
its area. Preserve that topology through triangulation without zero-area faces.
An unresolved T-junction, leak, protruding/intersecting face, or non-manifold
boundary is diagnosed for the affected solver instead of receiving one blanket
application-wide rule. Enclosed-room methods must not silently fill intentional
openings or merge disconnected air regions. Free-field studies need their own
valid geometry requirements. See Section 14.5 and AC-18.

## Materials

The material editor must combine frequency values, curves, references, provenance, and usage.

Keep these operations distinct:

- Assign to selected surfaces.
- Replace all project uses.
- Edit a shared project material.
- Duplicate and edit.
- Modify a reusable library entry.

Missing data must remain missing. Imported or derived values must retain their provenance. Coupled parameter changes must be visible together.

## Acoustic objects

Sources and receivers need direct placement, precise coordinates, transforms, aiming, supported directivity, spectra, grouping, arrays, and numerical batch tables.

Point-receiver arrays and surface receivers must retain their distinct semantics.

**Scientific integration requirement:** extend Mapping surfaces with explicit pressure sampling
and signal/DSP/source-asset relationships as defined in Sections 14.3–14.5.
A generic source array and a qualified commercial line-array model are separate
capabilities. Existing energy-source and material definitions retain their
original meaning. Add physical-patch/edge/aperture lineage and the source-provider
import/update review in Sections 16–17. CAD updates must preserve or explicitly
review the new objects, their sample identities, and their asset references.

Fitting zones and other acoustic volumes need an explicit editor destination. Include an industrial project containing a fitting zone in the acceptance corpus.

## Reimport

Implement **Update geometry…** on the existing project, following
[Decision 0001](decisions/0001-cad-roundtrip-and-geometry-updates.md).
Users must be able to revise complex geometry in external CAD without rebuilding
their material database, sources, receivers or calculation setup from scratch.
Focused local editing remains in scope; a full CAD editor is not a prerequisite.

Stage the import and preview coordinate changes and match evidence before
changing the project. Geometry replacement must show:

- Matched surfaces.
- Identifiable surfaces whose geometry has changed.
- New surfaces.
- Removed surfaces.
- Split or merged surfaces.
- Ambiguous matches.

Prefer persistent source-model/object/surface identities where the qualified
exporter preserves them, independently of exported triangle indices. Check ID
collisions and use documented geometry evidence as a fallback. Group names and
distance alone do not prove identity. Ambiguous matches must not silently inherit
materials; conflicting merges need an explicit decision and splits need lineage.

Preserve prior data for removed/unmatched items and review dependent surface
receivers, fitting zones, selections and extension references. Sources, point
receivers, settings, materials and assets must not be silently discarded or
repositioned. Historical runs and reports retain their original geometry context.

Apply an accepted update as one atomic, undoable transaction with a recoverable
previous revision and a persisted update report. Cancel, failure or stale preview
must not partially replace the project. Qualify one dependable CAD/exporter path
first; disclose limitations for formats lacking stable IDs.

## Beta 2 gate

Complete an import-to-model-preparation workflow, then revise and reimport the geometry.

Test unit equivalence, material assignment, receiver creation, fitting-zone editing,
treatment patches, ambiguity handling, and undo. Include Decision 0001 checks
**CAD-01 through CAD-14** and **DXF-01 through DXF-06**, with accurate pass/fail/not-run evidence.
Apply the decision's phased gate boundaries: Beta 2 verifies historical asset
preservation; later B3/B5 gates verify their production run/report bindings.

Also run an early usability benchmark. This is where awkward interaction should be corrected before the analysis experience is built on top of it.

# 6. Phase 3: Beta 3 — trustworthy simulations

### Tasks

| ID | Task | Dependencies |
|---|---|---|
| **B3-01** | Simulation setup, capabilities, presets, output requests, and preflight | B1-01, B1-04 |
| **B3-02** | Immutable run inputs and isolated execution context | B1-03 |
| **B3-03** | Asynchronous job supervisor and queue | A04, B3-02 |
| **B3-04** | Provenance, change tracking, rerun, and run-storage lifecycle | B1-01, B3-02 |
| **B3-05** | Beta 3 integration gate | B2-06 and B3-01 through B3-04 |

**B3-03 feasibility experiments can start after A04** using controlled fixture processes. Beta implementation waits for A07/A06, and completion requires B3-02’s real frozen inputs.

## Setup

Show the method, model/scenario, sources, receivers, bands, environmental conditions, mesh/sampling settings, requested outputs, and relevant assumptions.

Basic and advanced controls must edit the same properties.

Keep one interface without generic workflow or quality presets. Output choices
expose their prerequisites and selected physical approach under Decision 0009.
Manufacturer DSP presets remain source data and must be preserved; they are not
alternative interface presets.

Preflight issues must lead directly to the relevant object or setting.

**Scientific integration requirement:** method manifests drive valid source, material,
geometry, receiver, and output combinations. Preflight checks calibration,
signal relationships, unsupported physical phenomena, frequency/spatial/time
resolution, and resource estimates. Frozen runs additionally record the source
data hashes, DSP response, phase/time convention, receiver estimator, geometry
adapter, and metric derivation version. For the new path engine also capture
candidate/evaluator versions, search-frequency envelope, physical topology,
quadrature/convergence and pruning rules, path/edge-order limits and contribution
ownership. See Sections 14.3–14.7 and 17.9.

## Frozen runs

A run must capture:

- Geometry and acoustic properties.
- Source and receiver definitions.
- Calculation settings and output requests.
- Referenced assets.
- Actual engine or script identity.
- Relevant runtime identity.

Preparation, meshing, relative asset resolution, and execution must all use that run’s context.

**Separate output directories are insufficient if shared working-folder or live-mesh state still exists.** Keep one active job until a test proves that two different runs cannot contaminate one another.

## Execution states

Represent observed states: queued, validating, preparing, meshing, running, postprocessing, succeeded, cancelling, cancelled, failed, and interrupted.

Use genuine progress or an indeterminate indicator.

Success requires process completion and valid expected outputs. Preserve failure logs and useful partial output.

## Reruns and storage

A rerun must distinguish original inputs from the current project. It must also disclose if the original executable or script has changed.

Provide understandable storage inspection, archive, and deliberate cleanup behavior. Removing one run must not damage shared data needed by another.

## Beta 3 gate

Demonstrate:

- Queue a run, edit the project, and obtain results from the original inputs.
- Meshing failure.
- Engine failure.
- Missing expected output.
- Cancellation and restart.
- A changed engine or script during rerun.
- Concurrent-run isolation before enabling concurrency.

# 7. Phase 4: Beta 4 — integrated analysis

### Tasks

| ID | Task | Dependencies |
|---|---|---|
| **B4-01** | Result adapters, catalog, semantics, and shared result-query controller | A04 |
| **B4-02** | Plots, tables, supported metrics, and exact numerical export | B4-01, B1-02, B1-04, B3-02 |
| **B4-03** | Maps, legends, spatial context, and linked selection | B4-01, B2-01, B1-02, B1-01, B3-02 |
| **B4-04** | Beta 4 integration gate | B3-05 and B4-01 through B4-03 |

**B4-01 feasibility experiments can start early**, using historical output fixtures. Beta implementation waits for A07/A06.

**B4-02 and B4-03 can run in parallel.** Both consume the same result-query controller; neither creates a separate store for the selected run, band, source, or receiver.

## Required result semantics

Every supported quantity must identify its:

- Physical meaning, units, and reference.
- Frequency and bandwidth definition.
- Weighting and source basis.
- Receiver domain.
- Spatial and temporal axes.
- Validity and missing-data states.
- Derivation and aggregation rules.

Maps, plots, tables, and exports must agree because they use the same data representation.

**Scientific integration requirement:** retain real and imaginary transfer-function data
before deriving SPL and phase. Keep energy echograms and legacy surface
estimates in distinct result types. Identify the propagated components and
signal summation rule. Mask phase at invalid or near-null samples. A hybrid
energy estimate has no unique total phase. STI is a versioned derivation with
declared inputs and standard edition. Distinguish predicted path/pressure data
from synthesized auralization responses. Expose selected physical paths,
frequency-dependent footprint diagnostics and ownership without treating a
search footprint as an SPL map. See Sections 14.4, 14.8, 14.9 and 17.

Switching a display option must not launch an unannounced calculation.

## Linked exploration

Selecting a receiver connects its spatial position, table row, and response plot.

Legends must have explicit limits. Display interpolation must be distinguished from calculated samples. Exact exports must retain underlying data.

Invalid fits and unavailable metrics must not appear as zero.

Historical results must retain their original context. Unknown provenance remains unknown.

Asynchronous loading must carry context or generation tokens so an old query cannot overwrite a newer selection.

## Beta 4 gate

Read both archived and new outputs. Verify values across maps, plots, tables, and numerical exports.

Test band changes, receiver selection, query changes during loading, invalid metrics, and externally modified output files.

Repeat usability testing here: finding and interpreting a result is one of the principal reasons for the redesign.

# 8. Phase 5: Beta 5 — design decisions and deliverables

### Tasks

| ID | Task | Dependencies |
|---|---|---|
| **B5-01** | Scenarios and changed-input summaries | B1-03, B3-02, B3-04 |
| **B5-02** | Comparison workspace | B5-01, B4-02, B4-03 |
| **B5-03** | Reports, figures, saved views, and portable study packages | B4-02, B4-03, B3-04, B5-02 |
| **B5-04** | Parameter studies and supported reference-data workflows | B5-01, B3-02, B3-03, B4-01, B5-02 |
| **B5-05** | Expert actions and extension compatibility | B1-01, B3-02, B4-01, B2-04 |
| **B5-06** | Beta 5 integration gate | B4-04 and B5-01 through B5-05 |

## Scenarios and comparisons

An editable scenario represents an alternative. A run remains immutable evidence from one configuration.

**Approved comparison rules — 2026-12-03:**
[Decision 0041](decisions/0041-native-comparison-rules.md) governs the planned
native Scenarios → Compare → Reports phase. Inputs may change deliberately;
automatic differences require a common measurement basis. Eligibility is checked
per quantity, receiver/sample and frequency, with contextual inspection and
explicit unavailable states where a difference is unsupported. Changed geometry,
source count, engine/version or numerical settings are not blanket rejection
criteria. Require qualified correspondence/support, actual band coverage,
time/normalization and derivation semantics. Use B − A, shared A/B colour scales,
and a separate signed difference scale. Preserve matched subsets, reasons and
provenance in every consumer and report; never zero-fill missing data. These are
approved requirements, not implemented native comparison or qualification claims.

Provide changed-input summaries, shared-scale maps, synchronized cameras, curve overlays, receiver tables, and supported differences.

Before calculating differences, check quantity, units, weighting, bands, source basis, receiver positions, time conventions, and derivation definitions.

Receiver or surface correspondence must be explicit. Row numbers and display names are insufficient.

**Scientific integration requirement:** comparison compatibility also checks receiver
estimator, source calibration, signal coherence, phase/time reference, included
propagation components, source-data version, and metric edition. Preserve these
in subwoofer/delay studies, array studies, and treatment reports. A legacy
surface estimate and a point-sampled pressure map cannot be subtracted merely
because both use a dB legend.

## Parameter studies and references

Parameter sweeps must preview varied properties, combinations, job count, and outputs. Every job receives a frozen snapshot.

Supported measured/reference imports must preserve units, band definitions, correspondence, and normalization. The scope is importing and comparing suitable data; additional measurement algorithms require separate justification.

## Reports and portable studies

Reports must bind to selected runs and derivations. Include meaningful units, legends, source/receiver context, changed inputs, settings, and provenance.

A report must be reproducible after the editable project changes.

A portable package should contain required inputs and selected outputs, and continue working after relocation. Missing-asset relinking must not silently alter historical run evidence.

## Extensions

Audit standalone utilities, model/API integrations, and toolkit-dependent extensions separately.

Provide a versioned application API. Supported editing actions should use the same commands and validation as the UI.

## Beta 5 gate

Complete a baseline-versus-treatment study, explain its changed inputs, compare compatible results, demonstrate an incompatible comparison, run a parameter study, use a representative extension, and generate a reproducible report.

# 9. Phase 6 and release candidate

### Tasks

| ID | Task | Dependencies |
|---|---|---|
| **B6-01** | Performance and resource qualification | B5-06 |
| **B6-02** | Accessibility, guidance, and usability qualification | B5-06 |
| **B6-03** | Project, migration, result, and extension compatibility qualification | B5-06 |
| **B6-04** | Packaging and documentation | B5-06 |
| **B6-05** | Beta 6 integration gate | B6-01 through B6-04 |
| **R01** | Release stabilization and final parity audit | B6-05 |
| **R02** | Release-candidate packages and evidence | R01 |
| **R03** | Stable-readiness handoff | R02, U03 |

These qualification lanes can run concurrently. Fixes return to their module owners and merge serially.

## Qualification must include

- Small, ordinary, and demanding projects.
- Large geometry, receiver arrays, maps, and time series.
- Open/save latency, selection latency, viewport performance, memory, and cleanup.
- Keyboard-only essential workflows.
- Focus behavior, text scaling, density, themes, and locale handling.
- High-DPI and monitor changes.
- Cold installation and complete workflow qualification on Windows, macOS Intel, macOS Apple Silicon and Linux; see the platform qualification matrix.
- Old projects, unknown extension data, future unsupported schemas, missing assets, and interrupted saves.
- Relocation, relinking, archiving, and deliberate cleanup.

Each check is **pass, fail, or not run**, with evidence.

R03 includes the locally prepared major-redesign contribution package from
U03, ready for the user's submission decision. U04 records the eventual actual
upstream attempt. Neither posting a PR nor its acceptance is required to close
R02, deliver the independent application, or establish scientific qualification.

If a required graphical, platform, or human usability check cannot be performed, record that accurately and continue other unblocked work. Do not substitute an unverified claim.

# 10. Parallel branch strategy

Use one integration branch, for example:

`redesign/1.4`

Use task branches following:

`redesign/<task-id>-<short-slug>`

Examples:

- `redesign/B2-03-materials-workflows`
- `redesign/B3-03-job-supervisor`
- `redesign/B4-01-result-catalog`

Use separate worktrees for simultaneous work when supported.

Retain upstream Git ancestry and a documented upstream remote/base. Keep a
small, attributable patch series and reconcile upstream changes at integration
milestones. Reuse a fix already present upstream rather than duplicating it.
Avoid unrelated file moves or mass formatting in scientific and migration
patches. Do not discard history or automatically split repositories because
the new host runs independently; Section 15.1 gives the decision boundary.

## Recommended waves

| Wave | Parallel work |
|---|---|
| **Discovery** | Repository audit, interaction specification, baseline corpus |
| **Contracts available** | Integration prototype, job supervisor, historical result adapters, isolated viewport algorithms |
| **Architecture selected** | Core commands/selection, shell, common controls |
| **Foundation available** | Geometry interaction/import, materials, simulation setup, frozen inputs |
| **Data contracts operational** | Plot/table views, map views, scenario state, extension adapters |
| **Analysis available** | Comparison, base report/export work, parameter-study/reference adapters |
| **Feature complete** | Performance, accessibility/usability, compatibility, packaging qualification |

With four agent slots, normally use **one coordinator and up to three workers**. Ownership lanes are roles that can be reassigned; they do not require a separate agent for every feature.

## Shared files require one owner

The coordinator owns shared contracts, schema versions, global registration, build entry points, and coordinated changes to legacy integration files.

That includes likely collision points such as:

- Application CMake configuration.
- Main application frame/bootstrap.
- Project manager.
- Element/model integration.
- Shared command and selection definitions.
- Project/run/result schemas.

Feature workers submit small integration changes for those files. They implement most behavior in their assigned modules.

**Never solve a merge conflict by introducing a second project model, selection store, serializer, or result-query controller.**

# 11. Dependencies Codex must not bypass

The full dependency graph must be reconciled in [tasks.yaml](tasks.yaml),
including the S/U work packages and global production gates. These are the
essential rules:

1. **Stable identities and commands precede production bulk editing, topology changes, reimport, and scenario differences.**
2. **Geometry correspondence precedes automatic material retention after changing geometry.**
3. **Frozen inputs precede production queueing, edit-during-run behavior, and trustworthy reruns.**
4. **Typed result semantics precede production aggregation, metric switching, comparisons, and reporting.**
5. **Spatial correspondence precedes pointwise differences.**
6. **Observed process and output status precede a successful job state.**
7. **One shared selection/query state precedes linked views.**
8. **Tested save/migration behavior precedes writable conversion of existing projects.**

9. **S01 scientific contracts precede A04 closure; A03 remains independent of S02.**
10. **Reuse evaluation precedes a new custom numerical implementation; backend qualification precedes production claims.**
11. **A07/A06 precede production scientific integration; bounded references and feasibility experiments do not close beta tasks.**
12. **U03 precedes the R03 contribution handoff; U04 submission and maintainer acceptance do not block local development or release.**
13. **S15 fixes the EASE baseline and coverage ledger before a QP claim; matching a screenshot or one EASE result is not a scientific oracle.**
14. **S20 physical topology/candidate contracts precede S21/S22 production evaluation; S23 qualifies the combined field and exclusive ownership before Q5.**
15. **S19/QS is a separately qualified, authorized source-provider adapter; proprietary format access is neither assumed nor a universal prerequisite for room-engine work.**

The main convergence points look like this:

```mermaid
flowchart TD
    A["Audit, UX specification, fixtures"] --> B["Shared contracts"]
    B --> C["Prototype and hosting qualification"]
    B --> D["Job supervisor development"]
    B --> E["Result adapters"]
    B --> F["Viewport development"]
    C --> G["Commands, selection, shell, persistence"]
    G --> H["Model preparation"]
    F --> H
    G --> I["Frozen inputs and provenance"]
    I --> D
    E --> J["Linked analysis"]
    F --> J
    I --> J
    H --> K["Complete study workflow"]
    D --> K
    J --> L["Scenarios, comparison, reports"]
    K --> L
    L --> M["Qualification and release candidate"]
```

A later task can be prototyped against agreed fixtures before all its dependencies land. It becomes complete only when the real production bindings work.

# 12. Numerical, compatibility, and usability gates

## Preserve scientific meaning

For ordinary application changes, compare effective engine inputs: geometry, units, materials, sources, receivers, method options, and output requests.

Use archived results to check parsers, units, bands, weighting, axes, metrics, and exports.

**Scientific integration requirement:** historical compatibility and scientific
correctness are separate checks. Preserve access to existing results, but do
not reproduce a demonstrated numerical defect as a requirement for new
calculations. Corrected methods receive a documented justification, independent
validation, a new derivation/engine version, and explicit comparison with the
legacy method. Section 14.2 identifies upstream STI findings requiring this
distinction.

Do not require byte-identical stochastic reruns. SPPS’s published documentation specifically describes limitations to random initialization under multithreaded calculation. [i-simpa-wiki.readthedocs.io](https://i-simpa-wiki.readthedocs.io/fr/latest/code_configuration_SPPS.html)

## Separate compatibility promises

These need individual policies and tests:

- Opening an old project.
- Saving a migrated project.
- Reopening a new project.
- Preserving unknown extension data.
- Reading historical results.
- Refusing or safely opening an unsupported future schema.
- Optionally exporting a subset for an older release.

An unchanged file extension does not establish compatibility. The approved production
scheme is `.isimpa` for normal projects and `.proj` for protected legacy import
and compatibility-checked export. `.isimpa-study` is historical prototype data,
not a third production choice; only retained fixtures need one-time conversion.
The internal version/feature contract and all COMP cases still apply. See
[Decision 0036](decisions/0036-isimpa-project-format.md).

The reconciled [legacy compatibility gate](gates/legacy-compatibility.md)
defines COMP-01 through COMP-12 and their task/platform boundaries. User-facing
opening flows can follow web-workbench design; original-data preservation and
backward-compatibility contracts are required from the foundation.

Frozen assets and raw outputs need integrity records. If files change or disappear, the UI must identify the data as modified, unverifiable, or unavailable.

## Measure improvement in usability

The baseline and redesigned interface should perform the same engineering tasks:

- Correct import units.
- Assign materials in bulk.
- Create a receiver array.
- Configure and start a study.
- Find a receiver result.
- Compare treatments.

Measure completion, critical errors, assistance required, active task time, and navigation burden.

Set explicit improvement and no-regression targets after measuring the baseline. Review representative users’ results during Beta 2 and Beta 4, while design changes are still practical.

**Functional completeness alone does not demonstrate that the application became pleasant to use.**

# 13. Integration and resumption protocol

For every task, Codex should record:

- Task ID and state.
- Branch and base commit.
- Integrated prerequisite commits.
- Owned modules.
- Acceptance criteria.
- Exact validation commands and results.
- Remaining limitations.
- Next action.

Use repository-local records such as:

- `Docs/redesign/plan.md`
- `Docs/redesign/tasks.yaml`
- `Docs/redesign/decisions/`
- `Docs/redesign/status.md`
- `Docs/redesign/gates/`

Also maintain repository-local component/adoption records and an upstream
contribution record under `Docs/redesign/`. Keep exact baseline commits,
license/data provenance, chosen and rejected candidates with reasons, temporary
patches, API versions, and submission status. Create or update these records
from actual evidence during execution; their mention here is not evidence that
they already exist.

Before merging, update against the current integration head, resolve conflicts deliberately, and rerun the checks covering the affected behavior.

Merge serially. A branch passing tests against an old base is insufficient evidence for the new combined application.

On resumption, compare the execution record with the actual working tree and commits. Continue from the real state instead of restarting completed work or trusting stale pass flags.

## First execution session

Codex should begin by:

1. Reading repository instructions and preserving unrelated changes.
2. Establishing the actual base and integration branch.
3. Checking the prior 61-package ledger and current evidence, then reconciling the 70-package scope in this revision; add S15–S23 as pending, preserve completed work and do not infer progress from a package's presence in the plan.
4. Extending A01/A03 through S00/U00 discovery: native capabilities, reuse, numerical issues, upstream base and contribution requirements. Maintain compatibility fixtures/read-only checks now; use bounded native proofs when a concrete design constraint needs them.
5. Completing the existing-study web workbench under A02, while defining bounded S01/A04 contracts and independent S02 references. Ordinary frontend review does not require desktop compilation.
6. Following with web project-opening/import/update/save/recovery flows, then completing **A07 design readiness** and A04/S01 contracts. Preserve old-project semantics throughout; bounded feasibility work does not close production gates.
7. Starting **A05**, with independent workers on fixture-based supervisor, result-adapter, or viewport experiments; prepare U01 once a concrete real-workflow demonstration exists.
8. Qualifying **A06’s desktop host and integration** under Decision 0002, including a credible native packaging route on all four platforms.
9. Beginning dependency-ready beta and scientific production work only after A07 and A06 pass; maintain U02 as those changes land.
10. Repeating the relevant qualification for each delivered Q milestone, preparing U03 with the claimed release scope, and recording U04 only when the major contribution is actually submitted.

This plan and its linked repository specifications define that process. Missing evidence stays explicit; no absent external brief or prototype screenshot establishes acceptance.


# 14. Planned acoustic capabilities and scientific qualification

This workstream translates the agreed finished-software goals into inputs,
solver responsibilities, work packages, and acceptance evidence. It is planned
scope. It does not assert feature completion, backend selection, standards
compliance, or a delivery date. Existing open-source implementations are the
first candidates; new code primarily supplies integration, domain contracts,
user workflows, and any specifically justified missing algorithms.

## 14.1 Product goals and completion definitions

Coordinate these two technical tracks with the upstream workstream in Section 15:

1. **Application redesign:** the existing A01–R03 plan, including legacy parity,
   external CAD updates, the three workspaces, and all four desktop platform lanes.
2. **Scientific expansion:** S00–S23 below, including EASE coverage and the
   finite-surface/edge engine in Sections 16–17. New algorithms have independent
   validation and release scope. Define their shared contracts during A04 so
   that later engines do not require a second project architecture.

A release manifest identifies which scientific milestones it contains.
Completing the original six betas does not automatically complete the expanded
acoustic product. The full capability claim requires the corresponding
scientific gates and S14.

The full physical target includes every applicable row of the EASE acoustic
coverage register and the new finite-boundary engine; it does not imply access
to a proprietary loudspeaker evaluator. Scope claims name the exact EASE
baseline/profile, qualified source models, supported phenomena and platform lanes.

| Intended capability | Solver or service responsible | What counts as completion |
|---|---|---|
| Architectural acoustics | Existing TCR/CTR and SPPS adapters | Audited native calculations, materials, receivers, and supported metrics preserve their defined meaning. |
| Acoustic treatment design | Existing engines plus scenarios and comparison | Baseline/treatment studies preserve inputs, disclose changes, and compare compatible metrics. |
| Coupled volumes | Qualified native SPPS path | A theatre/foyer fixture verifies openings, separating partitions, transmission assumptions, and receiver domains. Disconnected regions are tested separately. |
| RT and clarity mapping | Qualified native outputs and shared metric service | Named estimators, valid decay fits, supported receiver types, and agreement between views and exports. |
| STI mapping | Audited and versioned metric service | Qualified time-resolved inputs, speech/noise definitions, declared standard edition, independent references, and point/map consistency. |
| Coherent SPL mapping | Qualified coherent backend plus shared signal/DSP service; later qualified early reflections | Complex summation at explicit samples, correct calibration and signal relationships, preserved raw data, and analytic agreement. |
| Comb filtering | Same complex-pressure calculation | Delay, amplitude, polarity, and filtering produce the expected notches and peaks at sufficient resolution. |
| Subwoofer arrays | Coherent engine and array/DSP model | Idealized arrays qualify first; predictions for specific cabinets require qualified source data and stated limits. |
| Line-array prediction | Qualified distributed or otherwise validated source model | A defined configuration, source dataset, near/far-field range, and measured or independent reference pass the array gate. |
| Delay alignment | Coherent transfer functions and channel DSP | Relative arrival time, phase, polarity, and frequency response are inspectable; proposed delay edits are reviewable, undoable, and reproduced in a frozen run. |
| Phase mapping | Complex transfer functions | Frequency, phase/time reference, wrapping convention, and invalid low-level samples are explicit. No fabricated phase from energy outputs. |
| EASE acoustic-calculation coverage | Shared calculation/analysis layers plus appropriate native/coherent backends | EP-01–EP-29 and EP-31 in Section 16 are individually qualified for the frozen baseline; file compatibility and non-acoustic features have separate status. |
| Frequency-dependent finite-surface reflections | S20/S21 candidate and complex-boundary evaluation | Retain contributions when a specular point misses a physical patch or lies in a hole; demonstrate complex-pressure convergence and edge continuity. |
| 3D physical-edge/aperture propagation | S20/S22/S23 and a qualified wave reference | Finite edges, real openings and supported mixed/higher-order interactions have explicit geometry, ownership, validity and reference evidence. |
| Response analysis and auralization | Shared pressure/energy, directional-analysis and rendering services | Probe/EARS-class workflows preserve predicted versus synthesized data, HRTF/channel conventions and gain provenance. |
| Authorized Soundvision exchange | S19 source-provider/import adapter | Preserve supported configuration, complex source response and calibration; pass authorized reference comparisons without silently dropping DSP or near-field structure. |
| Room modes | Qualified low-frequency wave solver | Mode frequencies and spatial patterns converge against analytic rooms within a declared frequency/domain range. |
| Standing waves | Same wave solver | Pressure fields and interference nodes converge under spatial/time refinement; source placement and boundary assumptions remain visible. |

Room modes and standing waves are two uses of the same wave capability, not two
engines. STI is a postprocessing capability with qualified inputs, not necessarily
another propagation engine.

## 14.2 Correct and audit the starting assumptions

S00 must inspect the actual fork commit, executable versions, runtime,
postprocessors, and data formats. Public documentation is supporting evidence,
not proof of the fork's present behavior.

Three findings from the upstream reference materially affect this plan:

- The exact 1.4 preview named in this plan includes the native STI port from
  PR #218. Its contribution identifies IEC 60268-16:2011 as its basis. Audit
  and qualify the existing code before planning a replacement. [REF-1, REF-2]
- The same preview includes a change to surface-receiver incidence handling
  in PR #373. Preserve estimator/version information and compare current
  behavior with archived outputs. Do not assume the older 1.3.4 documentation
  precisely describes the preview's surface estimator. [REF-1, REF-3]
- The preview's tagged calculation source contains an assignment in the
  condition “if(gen='F')” in the STI weighting selection. Static inspection
  indicates that this selects that branch regardless of the requested value.
  Confirm whether the fork already fixed it, reproduce the consequence in
  independent fixtures, and version any correction. This review has not run
  that calculation. The same source contains a TODO for speaker-spectrum
  compensation. [REF-4]

The public native capability table is a starting inventory. For example, it
lists TCR EDT support, so the earlier conversational table that implied no TCR
EDT must not be copied into the product specification. Also, the phrase
“complex directivity” in the native table does not establish phase-preserving
complex-pressure propagation. [REF-5]

For each feature record: source revision, callable entry point, inputs, physical
quantity, assumptions, output types, evidence, known defects, and status
(documented / observed / independently validated / unavailable).

### Native engines and the additional methods

| Method | Initial responsibility | Limit that the application must preserve |
|---|---|---|
| **TCR/CTR (`classicalTheory`)** | Native classical room estimates, including direct/diffuse level and supported statistical decay parameters. | Statistical/energy results do not supply the complex pressure needed for interference or phase maps. Audit the exact supported options and estimators. |
| **SPPS** | Native particle/energy transport, specular and diffuse propagation under its documented model, time-resolved receiver data, and supported room metrics/maps. | Energy transport does not recover coherent pressure phase, room modes, or wave diffraction. Native surface and point estimators need separate qualification. |
| **Coherent geometric backend** | Complex direct sound and qualified specular paths; source/DSP summation, comb filtering, phase, and alignment. | It predicts only the paths and boundary/source behavior included in its model. It does not become a full wave solver by retaining phase. |
| **Frequency-dependent 3D path extension** | Supporting-plane/beam discovery, finite-patch complex response, and separately qualified finite-edge/aperture and mixed paths. | Q5 covers validated configurations, not a universal low-frequency solution. Thick-ray hits and Fresnel-zone overlap alone do not determine pressure. |
| **Wave backend** | Resolved low-frequency pressure fields, modes, standing waves, and any separately validated diffraction cases. | Spatial/time discretization, boundary/source modeling, resources, and the demonstrated valid frequency range limit its claims. |

The native rows summarize the official comparison and modeling documentation;
S00 verifies their exact behavior in the fork. [REF-5] The additional rows define
planned responsibilities. Capability labels must be attached to the selected
method and result, not assumed for the whole application.

## 14.3 Extend the authoritative project model

### Source assets and calibration

Separate the **sound-producing object** from the **electrical/programme signal**
feeding it. A source asset records:

- Stable identity, content hash, author/source, redistribution conditions,
  import version, and original data.
- Input reference: sound power, pressure at a reference distance, voltage
  transfer, or explicitly normalized relative response.
- Units, RMS/peak convention, reference distance, acoustic origin, orientation
  axes, and the handling of propagation delay already present in measured data.
- Frequency and angular sampling, interpolation rules, and supported distance
  and frequency ranges.
- Magnitude-only versus complex directional data, missing data, calibration
  status, and measured/simulated/assumed provenance.
- Whether it represents a point approximation, a measured far-field radiator,
  a distributed aperture, or another qualified model.

Keep legacy sound-power spectra compatible. Do not silently reinterpret them
as voltage sensitivity or measured complex pressure.

Missing phase is not zero phase. An explicit idealized or fitted phase
assumption may be available for a study, but it is recorded as an assumption
and cannot acquire the status of measured loudspeaker data.

SOFA or another documented format may be an import route; a file extension
alone does not guarantee absolute calibration, suitable directivity, usable
phase, or near-field validity. GLL compatibility is a separate data-access and
licensing feasibility question, not a dependency of the first release.
S19/Section 16.4 defines the authorized Soundvision EASE-export adapter: retain
original XLD/SGLC assets, configuration/virtual-module identity, source-provider
version and processing ownership. Importing placement alone does not qualify
the complex radiation model or the QS milestone.

### Signals, DSP, and coherence

Represent signal buses and channel paths, then bind channels to radiators.
The initial supported relationship is:

- Sources reproducing one common signal form a coherent group.
- Apply each channel's gain, delay, polarity, and complex filter response.
- Sum complex pressures within each coherent group.
- Sum mean-square pressures between groups explicitly treated as independent.

Unknown relationships need an explicit assumption. Partial coherence can be
deferred; it must not be silently reduced to either full coherence or complete
independence. A future cross-spectral matrix is a possible extension.

Model filters/crossovers by their actual complex response, with sample rate and
implementation/reference information where applicable. Delay has one sign and
time-reference convention throughout the project. Avoid applying measured
latency or propagation phase twice.

Array objects own element transforms, splay/orientation where applicable,
channel routing, and configuration identity. Parameterized templates remain
editable objects, not baked collections of untraceable points.

### Materials and boundaries

Preserve native absorption, scattering, transmission, and fitting-zone
properties. Add separate optional complex reflection or impedance models with
frequency, incidence-angle, boundary-side, and provenance information.

Diffuse-field absorption data do not uniquely determine reflection phase.
Any conversion to reflection magnitude or fitted impedance must state the
assumed incidence, transmission, and boundary model. Preserve the original
measurements and store the fit separately.

Wave boundary fits must meet the selected solver's stability/passivity
requirements. Unmeasured phase or impedance must remain visibly assumed or
unknown.

## 14.4 Scientific result types and derivations

Require distinct, versioned logical datasets:

| Dataset | Meaning | Required restrictions |
|---|---|---|
| Complex transfer function | Real and imaginary response per source/input, receiver, and frequency | Record units, source calibration, phase/time reference, and propagated components. |
| Pressure impulse response | Signed pressure or normalized linear response over time | Record sampling, time origin, input normalization, and whether it is predicted or synthesized. |
| Complex particle-velocity response, when supported | Three vector components with the corresponding source/frequency/receiver reference | Required for a qualified velocity/intensity or legacy kinetic-energy profile; pressure alone must not be relabeled as this quantity. |
| Directional/multichannel response | Arrival directions with the required pressure/energy channels, or qualified binaural/ambisonic channels | Record orientation, coordinate/channel convention, HRTF asset and predicted/synthesized status; scalar SPL cannot supply this information. |
| Path/contribution record | Physical patch/edge/aperture sequence, reference geometry and frequency-dependent evaluator output | Distinguish search candidates from evaluated contributions, preserve ownership and validity/error estimates; a virtual point in empty space is not a physical specular bounce. |
| Band energy-time response | Non-negative energy or a specified mean-square-pressure estimator over time | Preserve normalization, time-bin interpretation, and engine/estimator version; it cannot recover lost pressure phase. |
| Legacy surface result | The original native area/crossing-based result and its defined estimator | Preserve receiver geometry, side/incidence conventions, averaging, and source engine revision. |
| Derived metric field | SPL, phase, RT, clarity, STI, or another explicitly defined quantity | Bind input hashes, algorithm/standard version, settings, validity, and derivation history. |

An ambiguous field named “impulse response” is insufficient.

SPL from a pressure transfer function also needs a defined excitation spectrum
or level. A normalized transfer function alone does not justify calibrated
absolute SPL. Band and broadband levels require a declared frequency
integration/weighting rule. Sum physical quantities before converting to dB.

Phase is meaningful at a specified frequency and reference. Preserve wrapped
and optionally unwrapped displays with their conventions. Near-null or
unresolved samples need a validity mask; a broadband average of angles is not
a default physical phase metric.

A total formed from independent signal groups has no unique complex phase.
Phase views require a named coherent group or source/input transfer function.

Maps, curves, tables, exports, comparisons, and reports use the existing shared
result-query controller. Display smoothing/interpolation never replaces raw
samples. No new engine owns a parallel results store.

Choose an on-disk bulk format after measuring complex-data volume, slicing,
compression, and portability. The logical contracts must not depend on one
candidate backend's private file layout. Avoid sending huge numeric arrays
through repeated JSON messages to React.

## 14.5 Geometry, spaces, and receiver sampling

Keep one authoritative CAD-derived scene and stable identities. Generate
immutable method-specific representations from a frozen scene:

- Native SPPS preparation retains its qualified tetrahedral-mesh workflow.
- Coherent free-field calculations need source and receiver coordinates.
  Optional geometric obstruction uses a qualified surface-intersection model.
- Image-source reflections need valid reflecting polygons, visibility checks,
  plane grouping, material mapping, and explicit reflection-order/path limits.
- The frequency-dependent path extension additionally needs physical patches,
  unbounded supporting planes, actual edge/aperture topology and lineage.
  Preserve these through re-tessellation and CAD updates; see Section 17.2.
- Wave calculations need the selected domain discretization and boundary
  mapping, with measurable resolution error.

A free-field calculation must not be blocked merely because no closed room
exists. An SPPS or wave calculation must not inherit a geometry waiver from the
direct solver.

Treat T-junctions, collinear boundary vertices, coincident faces, two-sided
partitions, thin features, intersecting/protruding faces, leaks, and openings
according to the selected method. When a face vertex meets another face's edge,
a conforming repair splits that edge and shares the vertex where the solver
requires it. A five-vertex rectangle with a collinear boundary point must retain
its shape and connectivity through a nondegenerate triangulation. Show any
welding tolerance and coordinate change before applying a repair.

A CAD opening, a hole in a mapping domain, an internal baffle, and an accidental
leak have different meanings. Do not close them all through a generic repair.
Reviewable repairs and CAD correspondence remain governed by Decision 0001.
A derived mesh or voxelization must not overwrite the editable scene.

Retain the current rule that Named Spaces arise from detected enclosed air
regions. A study selection or receiver group is not another detected Space.
Theatre/foyer studies distinguish open coupling, partition transmission, and
independent disconnected regions; each configuration needs its own fixture.
One project may contain multiple rooms/volumes and source/receiver sets. The
engine manifest states which regions a run can include and whether it models
coupling. An open doorway can make the connected air domain one enclosed region;
user labels for hall and foyer do not prove two separately detected Spaces.
Closed doors, open connections, and independently simulated disconnected rooms
must remain separate configurations with explicit source/receiver inclusion.

Use **Model → Receivers → Point receivers / Mapping surfaces**, matching the
receiver hierarchy review. A Mapping surface owns its editable geometric
domain and versioned sampling definition; it is not a physical wall or a
metric-specific object. Pressure methods generate explicit, stable sample
positions. Native adapters may derive their own qualified surface/area
receiver representation. Preserve the estimator distinction even when both
are displayed on the same audience domain.

Support inclined and irregular regions, exclusion holes, balconies, and
reviewed offsets from architectural surfaces. Each pressure sample records
position, orientation where relevant, domain identity, and validity. Generated
samples remain inspectable through the map but do not create thousands of
editable top-level Point receivers. Named point listeners remain separately
editable. An SPL-to-STI metric change does not duplicate the Mapping surface;
missing required calculation data produces an explicit unavailable state.

Changing display tessellation must not relocate acoustic samples. Changing
sampling density creates a new sampling definition, and a run freezes it.
After CAD updates, preserve or review the correspondence of the sampling
surface and its points.

Specify angular/frequency/spatial sampling and convergence checks. A coarse
grid can miss a cancellation region; smoothing must not claim to recover it.
Phase uncertainty from a single path-length error should be explainable using
approximately 360 degrees times frequency times path-length error divided by
sound speed. Relative phase between paths depends on the uncertainty in their
path-length difference, which may differ from either source's position error.

## 14.6 Engine adapters and capability rules

Add engines through the accepted Python application services and isolated
calculation jobs. Keep React/Three.js as presentation and interaction layers.
Keep the existing C++ TCR/CTR and SPPS engines intact except for separately
justified scientific corrections.

Each adapter provides a versioned contract for:

- Identity, exact version/build/hash, supported platforms, and availability.
- Supported source/material/receiver types and calibration bases.
- Propagation domain: statistical energy, geometric energy, coherent pressure,
  or a qualified wave method.
- Physical components: direct, specular, scattered, transmitted, diffracted,
  and any stated exclusions.
- Geometry requirements and preparation artifacts.
- Supported frequency/time ranges, sampling limits, and resource estimates.
- Input preparation, execution, progress/cancellation, output validation,
  result import, and recorded assumptions.
- Metrics that can be derived from its outputs and their prerequisites.

Unknown or unsupported requests are blocked with actionable explanations;
there is no silent fallback to another physical model.

libsimpa may assist with native I/O, but the legacy GUI's embedded uictrl
interface must not become a second application authority. Qualify each use
against the actual checkout. [REF-12]

Reference numerical implementations can be written in Python for independent
validation. First evaluate reuse of existing backend, signal-processing,
geometry, and metric libraries under Section 15. Choose a maintained public
API where suitable; document local patches and their removal/update route.
A tiny analytical fixture is useful even when production uses an external
backend, and is not a commitment to build a new room-acoustics engine.

Record additional solver/dependency choices under the accepted application
boundaries. A native library hidden behind the Python service/isolated-job
boundary does not create a second application authority. Any actual change to
Decision 0002's language/ownership boundaries needs its explicit revision.

## 14.7 First useful delivery: coherent direct sound

Evaluate existing coherent propagation and signal-processing components
first, using the S00 adoption record and S02 independent analytical fixtures.
Integrate the best qualified candidate through the shared contracts. Start
with calibrated ideal monopoles, then add qualified complex source data.

A small deterministic analytical reference should check calibration and
summation independently. A compact custom direct-field component may be a
production choice if documented capability, accuracy, performance, or packaging
evidence favors it; it is not a prerequisite or a default commitment to a
custom room solver.

For each receiver and frequency:

1. Obtain each source's complex response in the receiver direction.
2. Apply the channel's gain, polarity, delay, and DSP.
3. Apply propagation spreading, delay, and the declared atmospheric model.
4. Apply visibility only when the study requests the qualified obstruction mode.
5. Combine sources using the recorded coherent/independent grouping.
6. Store per-source transfer functions and derived group/total quantities.

A normalized point-source fixture can use a propagation factor proportional to
exp(-j 2 pi f r/c) / r. Production absolute pressure must use the declared
calibration and reference-distance convention.

This delivery supports coherent SPL maps, phase maps, receiver transfer
functions, comb filtering, idealized subwoofer arrays, and delay/polarity
studies. Its scope excludes unqualified cabinet near-field behavior, edge
diffraction, room modes, and a manufacturer-accurate line-array claim.

Reuse per-source transfer functions for gain/delay/filter experiments only
when the unchanged geometry/source/receiver/medium dependencies permit it.
Changing source pose, directivity, geometry, or other propagation inputs
invalidates the affected cache. Derived combinations have their own immutable
settings/provenance even when propagation need not be rerun.

Set measured performance budgets for representative source counts, frequency
counts, and receiver grids during S02. Chunk execution, cache safely, preserve
cancellation, and provide storage estimates before allocating large complex
arrays. Optimize with native code or Embree only after profiling identifies
the limiting operation.

## 14.8 Early reflections and hybrid calculations

The first-order implementation and its adoption/gap evaluation are recorded in
[Decision 0059](decisions/0059-first-order-reflection-workflow.md). It uses the
qualified direct-pressure evaluator, GEOS physical patches and two-leg
obstruction, with Pyroomacoustics as the independent room reference. It keeps
rigid/explicitly assumed absorption response and optional exact complex material
responses distinct. Point paths, reflected-only and coherently combined early
fields are separate typed results. Full conventional S08 and the later physical
engine are not inferred from this bounded implementation.

Evaluate an existing image-source/path backend before implementing a new one.
Pyroomacoustics is a first feasibility candidate, not a selected dependency;
verify the actual version's geometry/directivity support, complex-data and
boundary conventions, path validity, and performance. Reuse or contribute a
small missing capability when justified instead of copying an entire engine.

Qualify first-order specular reflections before higher orders. Validate path
length, visibility, source orientation, complex reflection coefficient,
material side, and time/phase convention. Coplanar triangle boundaries must
not create duplicate physical reflection paths.

Store included components, path/order/time limits, and boundary assumptions.
“No direct ray” is not a prediction of perfect silence when diffraction or
other omitted paths may matter.

**S08 is the conventional specular baseline, not completion of the new engine.**
S20–S23/Section 17 add supporting-plane near misses, frequency-dependent finite
footprints, complex finite-boundary response, physical edges/apertures and
qualified mixed paths. A specular point outside a patch is retained as candidate
geometry where the finite surface may contribute. Merely widening rays or
attenuating already-valid paths does not complete Q5.

Initially expose the coherent direct/early result and SPPS result separately.
A hybrid mode is another validated algorithm, not an addition of two complete
maps.

Before combining them, define:

- A disjoint allocation of contributions by path, time, or another justified
  partition.
- Compatible calibration, receiver normalization, frequency bands, and timing.
- Which contributions have coherent pressure and which are statistical energy.
- Why cross terms can be neglected where energies are combined.
- Tail treatment, truncation, and convergence tests.

If SPPS cannot produce the necessary qualified partition, hybrid completion is
blocked until a separately justified adapter/engine change provides it. Do not
subtract two noisy total estimates and assume a reliable late field.

Do not invent a unique phase for the statistical tail or the resulting total.
Any synthetic pressure response for auralization must be labeled synthesized,
with its randomization recorded. Combining wave and geometric results across
a frequency crossover requires an additional qualified blending rule.

## 14.9 STI as a qualified shared metric

The reference publication checked for this plan is IEC
60268-16:2020, corrected version 2025-07. The native contribution describes a
2011 basis. Select the intended edition explicitly and establish the required
reference material and test vectors before claiming compliance. This review
used the public IEC description, not a clause-by-clause conformity assessment.
[REF-2, REF-6]

S09 must:

- Audit the current native point and surface paths, branch logic, source
  normalization, noise presets, masking, threshold, and spectrum handling.
- Preserve archived legacy STI results and their original derivation identity.
- Provide a separate corrected/qualified derivation when justified.
- Accept a qualified pressure response or appropriately defined band-energy
  response; steady-state SPL, RT, or C50 alone is insufficient.
- Record speech level/spectrum, background-noise spectrum or fully specified
  preset, supported modulation processing, and applicable corrections.
- Require consistent frequency coverage, receiver identities, source basis,
  time axes, and run identity across all input bands.
- Reject missing/inconsistent inputs with an unavailable result, not zero.
- Validate response duration, time resolution, filtering, and truncation.
- Preserve intermediate modulation/weighting values for reproducibility.
- Exercise one calculation service from point, map, export, and report views.

STI work can progress with the existing SPPS path and need not wait for a
wave solver.

Evaluate reuse of pyfar/pyrato for signal processing and metric derivation
alongside the native audit. Pyrato's development documentation exposes indirect
STI/MTF functions referencing IEC 60268-16:2020. Verify the pinned release or
commit, input conventions, and actual covered conditions before adopting them;
an advertised function does not itself establish conformity. [REF-13]

Multiple coherent loudspeakers require a documented treatment
consistent with the prediction method. An energy model's limitations remain
visible.

State the selected prediction method's limits for nonlinear or time-varying
processing and fluctuating noise. A linear impulse-response calculation does
not qualify those operating conditions.

Predicted STI is not measured STIPA. A qualified algorithm does not by itself
establish that a whole installation satisfies a separate application standard.

## 14.10 Subwoofer and line-array scope

Ship array capability in two qualified stages.

**Stage 1: idealized coherent arrays.** Support element placement, routing,
gain, polarity, delay, and frequency response. Provide analytical examples of
broadside, end-fire, and directional arrangements. Label ideal sources and
state that the displayed result is the selected source model's prediction.

**Stage 2: qualified loudspeaker-array prediction.** Require a reference dataset
with sufficient complex directional or distributed-source information, correct
origins/orientations, configuration-dependent behavior, and applicable DSP.
Qualify near/far-field limits, element spacing/splay, interpolation, and
superposition assumptions against measured or independently established data.

A row of point sources is not sufficient evidence for every real line-array
cabinet. Source coupling, waveguide/aperture effects, and nonlinear operating
limits must either be represented by the qualified source model/data or remain
explicit limitations. Do not invent maximum SPL or headroom where data are
absent.

For delay alignment, show individual arrivals and complex responses with a
clear reference receiver/source. A fitted delay is a proposed edit with a
declared objective and frequency region. Applying it uses ordinary commands,
undo, scenarios, and frozen reruns.

## 14.11 Low-frequency wave capability

Run a feasibility study before committing to a backend. PFFDTD is a candidate,
not an adopted dependency. Upstream documents CPU and CUDA paths and a Linux
deployment; this does not qualify the other required platform lanes. [REF-9]

The first wave milestone targets small benchmark rooms and a declared
low-frequency range. It must include:

- Domain and boundary preparation from the shared geometry.
- Source injection and receiver sampling with calibrated normalization.
- Frequency-dependent boundary treatment with stable/passive fits.
- A declared upper valid frequency, discretization rule, time step, duration,
  and dispersion/error criteria.
- Predicted and measured memory/runtime/storage, plus cancellable execution.
- Grid/time refinement, rigid-room modal checks, mode-shape checks, and
  boundary-loss/stability checks.
- Native qualified CPU execution across the required platforms, or an explicit
  separately accepted platform/scope revision.

Optional GPU acceleration does not replace the required native Apple Silicon
path. A successful small-room run does not qualify an entire theatre over the
audio band.

Keep wave and geometric results separately identifiable. Low/high-frequency
hybrid display is available only after a validated crossover method exists.
Wavelength resolution does not establish geometry resolution: a grid may
resolve 50 Hz but erase a 1 cm slit. Explicit small openings need suitable
local/conforming resolution or a validated aperture/subgrid model. Array or
equivalent-source injection and genuine wave-based audience maps are separate
acceptance items; an omni point-source listener demo does not qualify them.

A wave method can also support a diffraction study where the selected
implementation, grid, domain and reference case qualify it. This is a bounded
extension of the wave milestone, not a promise of broadband diffraction in
SPPS or the direct/specular calculation. AC-19 is required for any shipped
wave-diffraction claim.

## 14.12 Scientific work packages and dependencies

Retain all **41 original application task IDs**, the original **15 scientific
packages S00–S14** and **five U tasks**. Add **nine pending scientific packages
S15–S23**, for **70 planned packages: 41 + 24 + 5**. The S14 completion scope and
applicable contracts/gates are expanded explicitly below; existing scientific
and application task identities are not renumbered.

The repository ledger is synchronized with this revision. Reconciliation
preserves completed work and existing evidence; adding a package or checklist
does not complete it. Reopen only affected acceptance items when an actual
closed contract/design baseline changes, and record prerequisite commits. A04 still includes
S01; R03 still includes U03. S14 depends on the physical EASE/path packages,
while S19/QS is required only for a claimed manufacturer exchange.

S00–S02 and S15 are discovery/contracts/reference work; S15 inventory and
oracle definition may proceed before desktop qualification. S12 can begin as a bounded
feasibility experiment. All production integration requires A07 and A06, in
addition to the dependencies below. S01 is part of A04's closure;
S01 does not depend on A04, avoiding a circular gate. If A04/A07 already closed,
reopen only affected contracts/design checks and record their new baseline.

| ID | Work package | Dependencies | Required completion evidence |
|---|---|---|---|
| S00 | Native extraction/reuse audit and scientific scope | A01, A03 | Pinned fork baseline; STI/receiver audit; source/output inventory; reuse-first comparisons; code/data licenses, public APIs and platform evidence; release scope recorded. |
| S01 | Scientific project, engine, and result contracts | S00, A02, A03 | Versioned types, calibration/coherence conventions, geometry/receiver rules, manifest schema, migration examples; integrated with A04. Specify the approved .isimpa format/required-feature contract and explicit legacy versus polygon-aware SPPS estimator versions (Decisions 0036–0037). |
| S02 | Independent analytical and reference corpus | S00, A03 | Fixtures, independent expected results, explicit tolerances, performance workload definitions, and provenance. |
| S03 | Signal buses, DSP, calibrated source assets, and arrays | S01, B1-01, B1-03, B2-04 | Undo/save/migration, phase/time conventions, source orientation, filters, provenance, and unavailable-data checks. |
| S04 | Method geometry adapters and Mapping surface sampling | S01, B2-02, B2-04, B2-05 | Stable sample identities, visibility fixtures, derived-mesh provenance, CAD-update preservation/review. Implement/qualify the approved passive polygon-aware SPPS sampler using retained-cell areas and independent references; preserve legacy receivers (Decision 0037). |
| S05 | Integrate and qualify coherent direct-pressure calculation | S02, S03, S04, B3-02, B3-03 | Analytic direct-field tests, calibration, coherent/independent groups, frozen execution, cancellation and output validation. |
| S06 | Coherent maps, transfer-function and phase views | S05, B4-01, B4-02, B4-03 | Exact raw exports; point/map consistency; frequency, smoothing, phase and validity semantics. |
| S07 | Sub-array and delay-alignment workflows | S06, B5-01, B5-04 | Analytic array studies, reviewable delay edits, sweeps with frozen inputs and declared objectives. |
| S08 | Reuse/integrate qualified specular early reflections | S05, S06, B2-03 | Candidate adoption/gap record; first-order analytic reflection, complex-boundary checks, occlusion/non-convex fixtures, then qualified higher-order scope. |
| S09 | Native STI audit, correction, and qualification | S01, S02, B3-02, B4-01, B4-02, B4-03 | Edition-specific references, noise/spectrum handling, legacy/corrected identities, point/map agreement, missing-input failures. |
| S10 | Hybrid coherent/energy calculation | S02, S08, B4-01 | Documented disjoint contributions, normalization, convergence, no double counting, traceable components. |
| S11 | Qualified distributed/commercial line-array model | S03, S05, S06, S07 | Suitable source data; configuration and valid-range evidence; independent/measurement comparison. |
| S12 | Wave-backend feasibility and platform decision | S00, S01, S02 | Resource/convergence spike, boundary/data compatibility, license/dependency audit, credible native-platform route. |
| S13 | Wave integration, modes, and standing-wave analysis | S12, S04, B3-03, B4-01, B4-02, B4-03 | Modal/field/decay convergence, stable boundaries, valid range, full run/results workflow and native execution. |
| S14 | Full scientific release qualification | S06, S07, S08, S09, S10, S11, S13, S15, S16, S17, S18, S23, B6-05 | All expanded physical capabilities, EP coverage rows and the finite-boundary engine pass numerical, theatre, offline, platform, migration, report and limitation checks. Include S19 only when claiming its authorized exchange. |
| S15 | EASE 4.4/5 coverage inventory and independent comparison corpus | S00, S01, S02 | Freeze product/build/module/manual profiles; instantiate EP-01–EP-32 with exact definitions, references, oracle scenes, tolerances and status; distinguish coverage, numerical compatibility and file access. |
| S16 | Statistical/standard mapping and arrival-derived coverage outputs | S15, S03, S04, B4-01 | Complete stages S16-A–C below. Basic statistical coverage can qualify before coherent arrivals or hybrid residuals; each stage retains its own dependencies/evidence. Full S16 closure requires every stage, without unlabeled surrogates or duplicate early fields. |
| S17 | Geometric-response extensions, local decay and shared room/speech metrics | S15, S02, S04, B3-03, B4-01 | Qualified native/extended full-length energy responses, receiver-origin local-decay jobs and EP metric derivations with directional/time/calibration prerequisites; reuse S09 for STI rather than duplicate it. Integrate the qualified S04 polygon sampler with versioned SPPS capabilities/results and legacy regressions; no propagation-model rewrite (Decision 0037). |
| S18 | Response analysis, directional measures and auralization | S15, S01, S06, S17, B4-02, B4-03, B5-03 | Probe-class path/time/frequency/phase/ETC/decay views, qualified binaural/IACC and mono/binaural/B-format rendering/convolution; preserve gain, channel/HRTF rights and predicted-versus-synthesized identity. |
| S19 | Authorized Soundvision/EASE-export source-provider adapter | S00, S01, S03, S04, S05 | Supported XLD/SGLC/configuration fixtures, suitable radiation-provider access, complex phase/calibration/processing agreement, import/update preservation and per-platform scope; placement-only import cannot qualify full QS. |
| S20 | Physical-boundary topology and frequency-dependent 3D candidate search | S01, S02, S04, FP-01 | Physical patch/support-plane/edge/aperture identities, deterministic low-order and conservative beam/edge candidates, retained missed-centre paths, exact Fresnel-footprint tests and cache/pruning contracts. |
| S21 | Complex finite-surface and aperture response | S02, S05, S08, S20, B2-03, FP-01 | Qualified first-order finite-boundary formulation, actual polygon/hole integration, amplitude/phase/error convergence and joint-aperture limits; no area-overlap attenuation shortcut or undeclared edge double count. |
| S22 | Explicit finite-edge and mixed/higher-order diffraction | S02, S05, S20, B2-03, FP-01 | Reuse-qualified finite-edge evaluator, visibility intervals, supported reflection/edge sequences, uniform boundary transitions and coupled-edge reference cases; independent single-edge products are identified approximations. |
| S23 | Integrated refined-path engine and audience-map qualification | S06, S08, S10, S20, S21, S22, B3-03, B4-01, FP-01 | AC-20–AC-29, exclusive contribution ownership, complex-source/group pressure, frequency-band and area integration, path/zone/order convergence, cache invalidation and measured resource/platform evidence. Full LF-room claims additionally require S13/Q4. |

### S16 acceptance stages

These are acceptance stages inside S16, not additional work packages. Each
inherits S16's core dependencies and production A07/A06 gates. Work can start on
S16-A without waiting for later-stage prerequisites. A completed stage may
support its named rows in a narrower release with evidence; it does not close
S16 or qualify QP. Full S16 completion requires all three stages.

| Stage | Scope | Additional prerequisites | Required completion evidence |
|---|---|---|---|
| S16-A | Statistical room estimates and standard Total SPL | None | EP-01/02/09 and the statistical portions of EP-04/08: calibrated inputs, definitions, diffuse-field limits, independent formula/native-profile comparisons and point/map agreement. No dependency on S05/S08/S10. |
| S16-B | Qualified direct/coherent arrival and coverage measures | S05 | Remaining applicable EP-04–08 measures: summation, shadowing/arrival references, overlap/density/localization thresholds, raw-data agreement and invalid/missing states. |
| S16-C | Selected early reflections and statistical residual | S08, S10 | EP-10 and applicable early/late/split derivations: exclusive field partition, calibration, coherent assumptions, validated residual and no duplicate early energy. |

### Finite-reflector feasibility prerequisite

**FP-01** is a scientific go/no-go gate, not another package or an application
release milestone. It requires S02's independent corpus and the protocol in
[finite-reflector feasibility](gates/finite-reflector-feasibility.md). Its state
is **pending**. Exact footprint geometry alone cannot pass it.

Production S20–S23 and broad higher-order/theatre optimization wait for FP-01.
Physical-topology contracts, independent references and the bounded single-panel
experiment may progress through S01/S04/S02 without a new engine being adopted or
A07/A06 being declared passed. FP-01 does not depend on S20 or S21, so the proof
experiment cannot acquire a circular dependency on its production implementation.
A failed/inconclusive experiment records limits and revisits the model/reuse
choice before committing the expanded implementation. Delivery I remains
independent of this gate and its later physics.

### Scientific release milestones

| Milestone | Required scientific scope | Relationship to application release |
|---|---|---|
| Q0 — Audited native acoustics | S00–S02 and native regression evidence | Establishes the baseline; new solvers are not required to complete the original redesign. |
| Q1 — Coherent system studies | S03–S07 plus their dependencies | Delivers coherent maps, comb filtering, idealized sub arrays, phase and delay studies. |
| Q2 — Reflections and intelligibility | S08, S09 | STI may qualify earlier; hybrid research belongs to Delivery III/S10 and does not block Q2. |
| Q3 — Qualified line arrays | S11 | Scope is the validated source models/configurations, not all commercial products. |
| Q4 — Low-frequency wave studies | S12, S13 | Scope is the demonstrated domain, hardware and frequency range. |
| Q5 — Refined frequency-dependent 3D paths | S20–S23 and their dependencies | Qualified finite surfaces, physical edges/apertures and missed-centre contributions in the declared range. Q4 remains the separate full LF-room milestone. |
| QP — EASE acoustic-calculation coverage | S15–S18 plus S05/S06, S08–S11 and their dependencies | Every applicable EP-01–EP-29/EP-31 row has qualified evidence for the pinned baseline/profile; no claim of proprietary internal or universal data-format equivalence. |
| QS — Authorized manufacturer exchange | S19 and its dependencies | Named source/export/provider versions and platforms only; independent of the base application and open-source room-engine milestones. |
| QF — Full expanded physical product | S14; marker after R03 | Includes the physical scope of Q4/Q5/QP and finalizes after the local U03/R03 handoff; QS/file access is added only when that interoperability is claimed. |

Each shipped milestone must pass the applicable B6/R02 platform, packaging, and
workflow checks. Later research milestones do not silently block an honestly
scoped earlier release; unfinished capabilities remain unavailable or explicitly
experimental. A feature cannot be called qualified solely because its panel
exists in the prototype.

### Ownership and parallel work

Retain one coordinator and up to three workers. Useful independent lanes after
contracts exist are: numerical/reference work, model/source/geometry adapters,
and result/metric integration. The coordinator owns shared schemas, registries,
and dependency changes. Benchmarks should have independently specified expected
results; agreement between two wrappers around the same algorithm is not an
independent validation.

Do not assign all scientific responsibility to general UI tests. Identify a
reviewer competent in numerical/electroacoustic modeling for algorithm choices,
physical assumptions, and validation evidence.

## 14.13 Changes to the existing beta gates

This table identifies integration points for the scientific capabilities named
in the release manifest. Common contracts are established now. Base beta tasks
can close on their defined native workflows without waiting for S tasks that
depend on them; those S tasks close under the selected Q milestone, followed
by the relevant repeated integration/platform qualification. Unselected later
milestones do not silently become conditions of the original beta gates.

| Existing work | Required integration for the claimed release scope |
|---|---|
| A01/A03 | Audit exact native versions and numerical defects; add analytic, native-estimator, STI, non-convex-theatre and source-data fixtures. |
| A02/A07 | Walk through the existing scientific states plus per-output EASE coverage approaches, the missed-centre/slit/edge cases in 3D, footprint-versus-SPL diagnostics, imported-processing review and unavailable directional/source data. No real-time prediction claim follows from an illustrative prototype. |
| A04 | Integrate S01 contracts before broad new scientific implementation; retain one project and result authority. |
| A05/A06 | Preserve the native full workflow; exercise a bounded additional adapter proof after contracts, and qualify transport/job isolation/native dependencies. Do not force all solvers into the architecture alpha. |
| B1 | Persist new identities and optional scientific fields without changing old project meaning; preserve unknown extension data. |
| B2 | Introduce source/DSP assets, optional complex materials, sampling surfaces, and per-method geometry diagnostics through the established commands and CAD-update workflow. |
| B3 | Add capability-driven preflight, resource/resolution checks, complete frozen scientific assets, adapter-specific output validation, finite-boundary search/evaluator tolerances and captured source/patch/edge ownership. |
| B4 | Add typed pressure/energy/directional views, raw exports, phase validity and provenance; inspect selected physical paths/edges/footprints and contribution ownership; no calculation is implied by changing a diagnostic display. |
| B5 | Add sub/delay/array studies; reject incompatible estimator/calibration/coherence/metric comparisons; carry assumptions into reports. |
| B6/R01/R02 | Qualify every claimed engine/metric on the required native platforms; identify release scope and unavailable capabilities precisely. |
| R03 | Include scientific capability matrix, known validity ranges, source-data assumptions, migration notes, and reproducible benchmark evidence. |

## 14.14 Scientific acceptance corpus

These are engineering acceptance cases for the planned capabilities. S02 fixes
tolerances, reference versions, and test inputs before implementation. They are
not certification thresholds; the shipped scope determines the applicable set.

| ID | Fixture | Required observation |
|---|---|---|
| AC-01 | One ideal calibrated monopole in lossless free field, with atmospheric attenuation disabled | Doubling distance gives -6.0206 dB; arrival time follows distance/sound speed. |
| AC-02 | Equal colocated/equidistant coherent pair | In-phase level is +6.0206 dB relative to one source. |
| AC-03 | Same pair in independent groups | Level is +3.0103 dB relative to one source. |
| AC-04 | Equal coherent pair with reversed polarity | Complex pressure cancels within a normalized absolute-pressure tolerance; no dB comparison at the exact null. |
| AC-05 | Equal two-path response with 2 ms delay | First ideal notch at 250 Hz and 500 Hz spacing; unequal amplitudes produce the expected finite notch depth. |
| AC-06 | Orientation, acoustic origin, and DSP | Rotation, gain, polarity, filters and delay agree with independent analytic transfer functions; no double-counted latency. |
| AC-07 | Pressure receiver grid | A map sample equals an individual receiver at the same position; exported raw values are unchanged by display smoothing. |
| AC-08 | Opaque obstacle and balcony geometry | Direct visibility and reflected path validity follow the declared model; no invented diffraction. |
| AC-09 | Rigid plane and complex boundary | Correct reflected path delay, amplitude and phase; no duplicate reflections from coplanar triangles. |
| AC-10 | Ideal sub array and qualified real array | Analytic array-factor agreement for the ideal case; separately defined independent/measurement errors for the real model. |
| AC-11 | Native surface receiver incidence | Normal/oblique/grazing behavior, area and particle-count convergence, pressure/intensity distinction, and historical-version handling. |
| AC-12 | STI reference suite | Correct edition-specific reference values, spectrum/noise effects, missing-band rejection, common point/map service, and legacy/corrected distinction. |
| AC-13 | Hybrid partition | Direct/early contributions appear once; total tracks disjoint components and normalization as the partition is varied. |
| AC-14 | Rigid rectangular room | Nonzero modal frequencies match the analytic rectangular-room formula and spatial mode patterns converge. |
| AC-15 | Wave boundaries and refinement | No energy generation by passive boundaries; stable decay and field/frequency convergence within the declared valid range. |
| AC-16 | Theatre, foyer, and CAD revision | Qualify non-convex/under-balcony geometry, open/closed connection scenarios, material/source preservation, map validity and reproducible reports. |
| AC-17 | Platform/offline/recovery | The claimed calculation works without network or developer tools on all required lanes, with cancellation, failed jobs, save/reopen and immutable reruns. |
| AC-18 | Vertex-on-edge, collinear boundary and room topology | Shared-edge splitting resolves the intended junction; a five-vertex rectangle retains area/connectivity without degenerate triangles. Accidental leaks, intentional openings, baffles, protrusions and disconnected regions receive method-specific diagnostics; undo/CAD lineage survive repair. |
| AC-19 | Wave diffraction, when claimed | A documented obstacle/aperture reference converges within the selected wave method's frequency/grid/domain limits; direct/specular/native-energy results do not inherit the claim. |
| AC-20 | 3D missed-centre finite reflector | S=(-10,0,10), R=(10,0,10), z=0 reference and a finite patch starting at x=1; retain the candidate and compare complex pressure with a qualified wave/boundary reference across frequencies. |
| AC-21 | Slit versus square hole at the nominal point | Keep distinct 3D openings, finite thickness/backing and real topology; compare nonresonant closing limits and relevant resonant/transmission cases without sealing the aperture. |
| AC-22 | Physical panel and mesh subdivision sweeps | Shrinking a real panel changes its complex response; re-triangulating an unchanged physical patch does not. |
| AC-23 | Receiver crosses a reflection/shadow boundary | Total complex pressure converges continuously; fixed-radius search, ownership changes or a missing central ray cannot create a numerical jump. |
| AC-24 | Finite 3D edge, corner and mixed reflection-edge paths | Validate finite-length integration, partial visibility, reciprocity and supported higher-order/coupled cases; never treat a shared solid vertex as a free opening. |
| AC-25 | Fresnel/candidate pruning and cache envelope | Verify exact contour geometry, compare expanded/unpruned candidate sets and zone/order/time limits; changing minimum frequency or physical geometry invalidates affected caches. A first-zone miss is not a zero-response oracle. |
| AC-26 | Finite-surface/edge/late-field ownership | Each represented field contribution appears once; turning evaluators on/off and changing a partition exposes disjoint components without negative residuals or duplicate reflected pressure. |
| AC-27 | Multi-input frequency-band and spatial SPL | Resolve interference before power integration; compare point/map/area outputs with independent quadrature and source-coherence references. No single centre-band phase or complex audience average substitutes for the defined estimator. |
| AC-28 | Small opening in an LF domain | Separate wavelength convergence from geometric/aperture resolution; compare actual resolved or qualified subgrid geometry and array/source injection, rather than only omni listener responses. |
| AC-29 | Club/theatre/hall resource and uncertainty corpus | Record source/material uncertainty, complex/band-SPL errors, grazing/near-boundary limits, CPU/GPU/storage/cancellation, and native execution for the claimed audience-map workload. |
| AC-30 | Pinned EASE profile and analytic room baseline | Reproduce EP inputs/settings, units, absorption/air-loss and source normalization; retain EASE/manual references separately from independently specified physics oracles. |
| AC-31 | Statistical total versus selected coherent reflections | Confirm the two distinct requested approaches, their source-coherence and residual rules, and the exact legacy estimator when compatibility is claimed. |
| AC-32 | Arrival, overlap, density and localization | Exercise thresholds, ties, missing/blocked arrivals, ITD gap and the named precedence/direction rule with analytic source layouts. |
| AC-33 | Shared room/speech metrics and local decay | Qualify decay windows/noise handling, calibrated strength, early/late quantities, historical speech definitions and receiver-origin jobs; directional metrics require directional inputs. |
| AC-34 | Directional rendering and response analysis | Validate channel ordering/normalization, orientation, HRTF/resampling/convolution, IACC windows and gain; preserve predicted/synthesized state and do not infer directions from scalar LF pressure. |
| AC-35 | Soundvision authorized exchange | Single cabinet, curved/virtual-module array, sub array, gain/delay/polarity/preset/Autofilter and revisions preserve coordinates/processing and qualified complex response; missing data blocks QS instead of becoming zero phase. |

For double-precision direct-field level fixtures, a proposed initial acceptance
band is 0.01 dB. Near ideal cancellation, use normalized residual pressure
instead (for example, below 1e-8 of the sum of component magnitudes in the
analytical reference calculation). Numerical solver paths, interpolated
datasets, and measured references need separate justified tolerances.

Timing tolerances reflect path precision and discrete time resolution. Comb
frequency tests include exact analytical sample frequencies and a refinement
test, rather than accepting a notch missing from a coarse frequency grid.
Wave tests record errors across multiple refinements; a plausible-looking
mode map is insufficient. SPPS tests use convergence/uncertainty evidence
rather than byte-identical stochastic reruns.

Before advertising commercial-system accuracy, add independently calibrated
measurements with recorded geometry/source/DSP/boundary uncertainty. A match
to another simulator alone is not proof that either model represents the
physical installation.

## 14.15 Reuse shortlist and immediate work order

This is an evaluation order, not a list of adopted dependencies. Pin exact
versions and recheck licenses, data rights, platform/build support, and public
APIs at S00/S12. A dependency may be suitable for one operation and unsuitable
for another. Section 15.3 defines the adoption record.

| Candidate | Intended reuse | Qualification issue |
|---|---|---|
| **I-Simpa SPPS, TCR/CTR, libsimpa and native utilities** | Preserve native calculations, mesh/scene/result I/O and suitable preprocessing. | Identify GUI coupling, executable contracts, data formats, numerical defects and install rules; extraction is not a full rewrite. [REF-1, REF-12, REF-14] |
| **Pyroomacoustics** | First coherent geometric/image-source feasibility candidate. | Verify current non-shoebox/non-convex behavior, directivity/complex data, pressure normalization, performance and packaging; do not repeat obsolete blanket shoebox-only limitations. [REF-7] |
| **pyfar / pyrato** | Shared acoustic signal processing, impulse-response analysis and qualified metrics. | MIT projects; audit pinned APIs, calibration/filtering conventions and development-versus-release STI availability. Their scientific outputs still need independent validation. [REF-13] |
| **ezdxf** | First direct-DXF parsing candidate behind the Python service. | MIT project; qualify the entity/version matrix and transformed blocks; preserve original entity/instance identity. It is not a general ACIS solid-modeling kernel. [REF-15] |
| **trimesh** | Mesh inspection, geometry queries and explicitly reviewed derived processing. | MIT project; disable implicit geometry mutation in identity-sensitive paths, track split/merge lineage, and qualify tolerances/optional dependencies. [REF-16] |
| **meshio** | Optional interchange for a demonstrated mesh-format need. | MIT project; preserve units, coordinates, cell/material tags, orientation and identities through round trips. Do not add a conversion layer without a concrete need. [REF-17] |
| **Embree** | Optional accelerated intersection queries after profiling. | Apache-2.0 geometry library, not an acoustic engine; qualify equivalent visibility/path behavior and the actual wrapper/native packaging on all four platform lanes. [REF-8] |
| **PFFDTD** | Later wave-engine candidate. | MIT code with CPU/CUDA routes and Linux-oriented deployment; qualify native portability, resources, boundary models and dataset rights. [REF-9] |
| **acoustic-spaces** | Evaluate as an integrated coherent/energy/wave prototype and selective adapter/kernel reuse candidate. | Audit a pinned implementation, not only its feature list. Demonstrate per-input coherence, preserved measured complex-source phase, array/equivalent-source wave injection, genuine wave audience maps, finite-boundary/edge ownership and independent validation; its existing workflow is not automatic Q5/QP qualification. [N7] |
| **EDtoolbox / UDFA** | Finite-edge reference/evaluation and efficient diffraction-filter candidates. | ED's currently documented external convex Neumann-boundary scope and MATLAB/dependency workflow are not a general impedance-room engine; audit package licenses/dependencies, supported edge orders, coupling and port/platform tests. [N5, N6] |
| **Bempp-cl / edg-acoustics** | Evaluate only for a concrete Helmholtz/scattering reference or alternative wave requirement. | Establish the actual acoustic formulation, geometry/impedance/source support, convergence, license and platform route; neither is a drop-in coherent room application. [N8] |
| **DEISM** | Research/reference only unless rights and technical blockers are resolved. | Supplied license restricts commercial use; current documented geometry is convex-only and Intel macOS is unsupported. Do not assume it is a generally redistributable open-source dependency. [REF-10] |
| **Wayverb** | Hybrid architecture reference; selective code only after a separate adoption case. | Upstream states it is inactive. Audit the exact license, dependencies, maintenance burden and platform support before reuse. [REF-11] |
| **Small analytical reference** | Independent fixtures; optionally a justified compact direct-field component. | Keep analytical expected values and validation independent of production code. If the reference becomes production code, retain or add independent oracles; it cannot validate itself. It is not a required replacement for a suitable external engine. |

Select a backend after a small representative fixture proves physics, data fit,
platform support, operational integration, and performance. A useful demo or
matching image is insufficient evidence of a calibrated prediction.

Immediate order:

1. Reconcile this plan with the actual fork, task ledger, status and decisions;
   inventory already implemented equivalents and preserve their evidence.
2. Complete A01/S00/U00, including native extraction, STI/surface-estimator audit,
   reusable components and the upstream contribution baseline.
3. Define S01 alongside A04, specify S02 independently, and update affected
   A02/A07 interaction examples without bypassing design readiness.
4. Compare candidate adapters using a bounded two-source analytical calculation,
   a pressure-map fixture, and a native project round trip. This feasibility
   work does not complete beta tasks or preselect a new application stack.
5. After A07/A06 and the required base bindings, integrate S03–S06 through one
   real open/edit/run/read/save workflow. Keep U02 changes reviewable.
6. Qualify S09 in parallel when native input/result prerequisites exist; reuse
   suitable metric libraries while retaining independent expected results.
7. Add S07, S08 and array fidelity. Start S15's EASE definition/oracle register
   early, then qualify S16–S18 against available native/coherent responses.
   S16-A can qualify before S05/S08/S10; S16-B/C retain their additional gates.
   S19/provider feasibility remains separate from acoustic-engine progress.
8. Define the independent single-reflector protocol under S02 and obtain an
   explicit FP-01 decision before production S20–S23 or higher-order/theatre
   optimization. Advance physical-topology contracts and bounded reference work
   while the gate is pending. Close S23/Q5 only on the combined complex field. Advance wave feasibility in a separate bounded lane
   and require its gate before production integration.
9. Deliver the qualified application scope and prepare U03. Attempt the major
   redesign contribution through U04 when its reviewable package and applicable
   submission requirements are ready; later science need not hold it back.

Avoid calendar estimates until the audit supplies current code evidence,
staffing, data availability, platform access, and measured prototype costs.

## 14.16 Primary evidence and reference limits

The following are primary upstream references checked on 2026-11-27. Repository
branches and “latest” documentation can change; S00 must retain the exact
versions used for implementation.

- **REF-1 — I-Simpa target preview release:** [Preview 1.4.0 release](https://github.com/Universite-Gustave-Eiffel/I-Simpa/releases/tag/v1.4.0_snapshot_14_01_2026).
- **REF-2 — Native STI contribution and stated edition:** [I-Simpa PR #218](https://github.com/Universite-Gustave-Eiffel/I-Simpa/pull/218).
- **REF-3 — Receiver incidence change:** [I-Simpa PR #373](https://github.com/Universite-Gustave-Eiffel/I-Simpa/pull/373).
- **REF-4 — Exact tagged STI source inspected:** [projet_calculation.cpp at the preview tag](https://github.com/Universite-Gustave-Eiffel/I-Simpa/blob/v1.4.0_snapshot_14_01_2026/src/isimpa/data_manager/projet_calculation.cpp). Retrieved file SHA: b1977886b0cf932250fc2048110418e1aa36ec0f. Static inspection only.
- **REF-5 — Native capability baseline:** [Official calculation-code comparison](https://i-simpa-wiki.readthedocs.io/fr/latest/code_characteristics.html) and [SPPS modeling documentation](https://i-simpa-wiki.readthedocs.io/fr/latest/code_SPPS_modelling.html), identified as 1.3.4 documentation.
- **REF-6 — STI reference publication:** [IEC 60268-16:2020, corrected 2025-07](https://webstore.iec.ch/en/publication/26771). Public scope/edition information; no certification or full-text review is claimed.
- **REF-7 — Pyroomacoustics:** [Repository](https://github.com/LCAV/pyroomacoustics) and [release notes](https://github.com/LCAV/pyroomacoustics/releases).
- **REF-8 — Embree:** [Official project and supported CPU platforms](https://www.embree.org/).
- **REF-9 — PFFDTD:** [Upstream repository, features, license and installation](https://github.com/bsxfun/pffdtd).
- **REF-10 — DEISM:** [Current scope/platform documentation](https://github.com/audiolabs/DEISM) and [actual license](https://github.com/audiolabs/DEISM/blob/main/LICENSE).
- **REF-11 — Wayverb:** [Upstream repository and inactive-development notice](https://github.com/reuk/wayverb).
- **REF-12 — Native integration interfaces:** [Maintainer discussion of libsimpa, uictrl and standalone SPPS](https://github.com/Universite-Gustave-Eiffel/I-Simpa/discussions/390).

- **REF-13 — Acoustic signal processing and metrics:** [pyfar](https://github.com/pyfar/pyfar), [pyrato](https://github.com/pyfar/pyrato), and [pyrato development parameter/STI documentation](https://pyrato.readthedocs.io/en/develop/modules/parameters.html). Development documentation is not a release/adoption guarantee.
- **REF-14 — Native build and extraction boundaries:** [Tagged root CMake](https://github.com/Universite-Gustave-Eiffel/I-Simpa/blob/v1.4.0_snapshot_14_01_2026/CMakeLists.txt), [SPPS target](https://github.com/Universite-Gustave-Eiffel/I-Simpa/blob/v1.4.0_snapshot_14_01_2026/src/spps/CMakeLists.txt), [TCR target](https://github.com/Universite-Gustave-Eiffel/I-Simpa/blob/v1.4.0_snapshot_14_01_2026/src/ctr/CMakeLists.txt), and [Python bindings](https://github.com/Universite-Gustave-Eiffel/I-Simpa/tree/v1.4.0_snapshot_14_01_2026/src/python_bindings). Root CMake retrieved SHA: 6f17b2ff5f86c78cc3503b43e5f32d492c162163; static inspection is not a successful build.
- **REF-15 — DXF parsing and identity:** [ezdxf](https://github.com/mozman/ezdxf), [INSERT/virtual entities](https://ezdxf.readthedocs.io/en/stable/blocks/insert.html), and [ACIS scope](https://ezdxf.readthedocs.io/en/stable/acis.html).
- **REF-16 — Mesh processing:** [trimesh](https://github.com/mikedh/trimesh) and [constructor/processing API](https://trimesh.org/trimesh.base.html).
- **REF-17 — Mesh interchange:** [meshio](https://github.com/nschloe/meshio).

The architecture, sequencing, task IDs, and acceptance cases are this project's
engineering plan, not promises made by the cited upstream projects. No candidate
was compiled, integrated, or numerically validated during this document update.
Retain primary-source versions in adoption records; the reference date is not
a claim that the dependency has remained unchanged.

# 15. Reuse, fork strategy, and upstream contribution

## 15.1 Keep the fork and make the application independently maintainable

The intended result remains an **open-source I-Simpa modernization fork with a
modular application and calculation architecture**. Its user interface may be
entirely redesigned and its runtime independently hosted while still retaining
I-Simpa history, native engines, formats, knowledge and attribution.

Continue in the existing fork and integration branch. Separate application
services, interfaces, engine adapters and independently useful libraries by
module boundaries first. A future repository split is an explicit decision,
justified by maintenance, governance, distribution or a concrete upstream
integration need; it is not an automatic consequence of adopting React or
adding other solvers. Do not restart from a blank repository merely to make
the architecture look independent.

Preserve the option for maintainers to adopt the whole redesign, integrate a
coordinated series, or accept selected components. The user's objective still
includes a genuine attempt to contribute the **major redesign**. A few minor
fix PRs alone do not fulfill it. If upstream declines, requests a different
integration path, or remains undecided, keep the independently releasable fork
available with accurate attribution and a documented outcome.

Maintain the inherited I-Simpa licensing and copyright notices. Record the
exact license and compatibility of each new code/data dependency rather than
assuming all “open-source” projects can be combined or relicensed alike. An
open-source distribution must not acquire a blanket noncommercial restriction
through an unsuitable dependency. Dependency licenses, scientific standards,
manufacturer datasets, icons/fonts and measurement data are separate inputs to
the release inventory. [U1]

## 15.2 Extract and reuse native components before replacing them

The inspected preview CMake already exposes a route that skips the old GUI
while retaining backend targets, plus a `LIBSIMPA_ONLY` build condition. That
is a starting point for extraction, not proof that headless installation and
all four desktop packages work. [REF-14]

A01/S00 must establish the following against the actual checkout:

| Existing component | Reuse boundary | Evidence needed before relying on it |
|---|---|---|
| **SPPS executable (`spps`)** | Isolated native job with a versioned preparation/result adapter. | Real XML configuration, scene/mesh inputs, working paths, exit/progress behavior, output validation and a reference project. |
| **TCR/CTR executable (`classicalTheory`)** | Same job lifecycle, preserving its native scientific assumptions. | Actual configuration and geometric inputs, supported outputs and comparison fixtures. Do not replace its interface with an assumed volume-only formula wrapper. |
| **libsimpa and standalone bindings** | Native scene/mesh/result I/O and qualified helper operations. | Supported Python/native ABI, ownership/lifetimes, round-trip preservation, build/install targets and platform evidence. |
| **Meshing, preprocessing and repair utilities** | Derived frozen geometry prepared by the authoritative Python services. | Input/output contracts, identity/material mapping, failure propagation, tolerances, licenses and reproducibility. |
| **ProjectManager, GUI serializers and postprocessors** | Extract/adapt specific needed logic into services or narrow compatibility readers. | Dependency/call graph, legacy project semantics, unknown-data preservation and independent metric evidence. Avoid importing the whole GUI as the new project model. |
| **Embedded `uictrl` and toolkit-dependent extensions** | Migrate supported actions to the versioned application API. | Extension inventory and explicit compatibility/adaptation policy; embedded GUI access is not a standalone authority for the new application. |
| **Build/install assets and rules** | Reuse and adapt packaging for the chosen host. | Required assets, scripts and install rules when the GUI target is skipped; installed offline workflows on all four lanes. |

The interfaces above are an extraction plan informed by the native source and
maintainer explanation. [REF-12, REF-14] Preserve original project/result readers
where feasible, add adapters with fixtures, and replace only components whose
coupling or limitations justify the work. Keep a narrow native defect fix
separate from UI migration so it can be reviewed and contributed independently.

## 15.3 Reuse-first adoption record

For each substantial dependency or proposed custom replacement, record:

| Decision item | Required record |
|---|---|
| Purpose | Exact operations and product capabilities it supplies; alternatives already considered. |
| Version and interface | Repository, exact release/commit, public API, build/runtime identity and adapter owner. |
| Scientific/data fit | Physical quantity, assumptions, units, calibration, supported geometry/source/boundary data and validated range. |
| Licensing and provenance | Code and transitive dependency licenses; separate assets/dataset rights; notices and source obligations; any restrictions relevant to distribution or contribution. |
| Installation | Reproducible dependency lock/build instructions and offline runtime packaging on Windows, Linux, Intel macOS and native arm64 macOS. |
| Reliability | Independent correctness fixtures, actual resource/performance measurements, error/cancellation behavior and relevant platform evidence. |
| Maintenance | Upstream activity, release/update route, local patch burden, fallback/replacement boundary and responsible owner. |
| Decision | Adopt for a named purpose, defer, reject with evidence, or implement a bounded missing component with a documented reason. |

Prefer a suitable maintained public API. Use a small wrapper or a targeted
upstreamable patch where that resolves the gap. If no candidate meets the
physical, interoperability, operational or platform requirements, implement
the smallest justified missing capability and keep the acceptance corpus
independent. This policy does not require adopting a library that makes the
system less accurate or harder to maintain.

Versioned application contracts own persisted study meaning. Do not make a
third-party in-memory class or private serializer the project-file format.
Retain original imported assets and native raw results; store normalized and
derived data with explicit provenance. New libraries extend the existing
Python services, commands, job lifecycle and shared result-query controller.

### CAD identity and geometry-library rules

When evaluating ezdxf, preserve source-document/entity identifiers, nested
block-instance lineage and transforms **before** expanding virtual entities.
Its virtual entities do not supply ordinary persistent entity handles, so
triangles generated after expansion are not sufficient update identities.
Use the qualified exporter/format's actual stable information and geometric
fallbacks under Decision 0001; a DXF handle is not guaranteed to survive every
external CAD export. ACIS support must be limited to the documented and tested
entity subset. [REF-15]

When evaluating trimesh or another processing library, control automatic
merging, cleanup and validation in identity-sensitive paths. Any accepted
repair/tessellation records source-to-derived vertex/face lineage and preserves
material/receiver references. A convenience import must not silently weld two
rooms, delete an intentional baffle or alter the original CAD revision. [REF-16]

Reuse does not waive scientific validation. A metric routine and two wrappers
around the same algorithm are not independent references for one another.

## 15.4 Make the major redesign reviewable throughout development

Preserve upstream Git ancestry and record the exact base, fork head, local
patches and any selectively imported upstream commits. Reconcile changes at
integration milestones and before submission. Use the existing serial merge
and shared-file ownership rules; do not rewrite collaborators' published
history or discard unrelated work to make a PR smaller.

Keep changes separated by purpose where practical:

1. **Native fixes and evidence:** demonstrated failure handling, result or
   numerical corrections, each with independent regression evidence.
2. **Reusable backend boundaries:** GUI-free build/install improvements,
   native I/O adapters, frozen inputs and clean engine/service interfaces.
3. **Application redesign:** authoritative Python services, React/Three.js
   host, project migration, commands and extension API.
4. **Integrated workflows:** Model/Calculate/Results parity, safe CAD
   updates, shared maps/metrics, reports and qualification evidence.
5. **Optional scientific expansion:** qualified coherent, array, hybrid and
   wave capabilities, each with its own scope and tests.

This is our contribution strategy, not a claimed upstream rule. A single
umbrella PR may be appropriate if maintainers prefer it; retain coherent
commits and an overview tying the pieces into the full redesign. Submit the
major redesign as a meaningful, working whole or clearly coordinated series,
not disconnected fragments that never provide the promised user experience.

Prepare an early architecture discussion once the design and a real integration
example are concrete. Explain why the changes are needed, what is reused,
what maintainers would need to support and how existing users migrate. Early
feedback can reduce divergence, but a preliminary maintainer reply is not an
extra design gate and does not suspend authorized local work.

This plan update does not post that discussion, contact maintainers, publish a
PR or submit an agreement. Prepare reviewable materials first; perform those
external actions only when authorized for the concrete action, honoring
authorization already given in the session.

## 15.5 Upstream work packages and submission evidence

The five U work packages are planned scope. Record actual progress from the
repository and communications; do not infer that an audit, outreach or PR has
occurred because it appears in the plan.

| ID | Work package | Dependencies | Completion evidence |
|---|---|---|---|
| **U00** | Upstream base, contribution and provenance audit | A01 | Exact fork/upstream baseline, current contribution instructions and PR template, attribution/dependency inventory, patch classifications and user-owned CLA status. Coordinate with S00 without blocking its independent work. |
| **U01** | Concrete architecture and optional outreach package | U00, A05 | Design/ownership note, working integration example, migration and maintenance implications, and proposed PR sequence. Draft readiness is independent of whether outreach is authorized or receives a reply. |
| **U02** | Maintain a modular, reviewable contribution series | U00, A06 | Task-scoped commits/branches, purpose and evidence per change, upstream reconciliation record, separated native/scientific fixes and an overall redesign narrative. Each production change also satisfies its own task prerequisites. |
| **U03** | Prepare the major-redesign submission package | U01, U02, R02 | Complete local diff/series, reproducible packages and fixtures, parity/migration/platform evidence, dependency/source inventory, documentation, limitations and a maintenance proposal for the claimed scope. Include applicable individual scientific milestone evidence and S14 for the full scope; the final QF marker is not a prerequisite. |
| **U04** | Attempt the major upstream contribution and record outcome | U03 | Actual major-redesign PR or coordinated series, exact base/head references, submitted description, review responses/revisions and observed outcome; requires applicable publication authorization and contribution process. |

U02 is ongoing maintenance with a release-scoped completion check, not a reason
to hold every task open indefinitely. R03 depends on U03's **local preparation**.
For the full expanded product, U03 consumes S14 and individual milestone
evidence; QF finalizes after R03. This prevents a U03/QF/R03 dependency cycle.
U04 has no return edge into application or scientific release gates. Record
“prepared,” “submitted,” “changes requested,” “accepted,” “declined,” or
“pending” from actual evidence. A prepared branch is not a submitted PR; an
open PR is not an accepted redesign. If submission is deferred, record the
real remaining reason and the next action.

### Contents of the major-redesign package

- **Purpose and scope:** concrete user problems, resulting workflows, the
  accepted architecture, included scientific milestones and why the redesign
  remains useful to existing I-Simpa users.
- **Demonstration and design evidence:** reviewed design revision, real
  open/edit/run/read/save walkthrough, usability results and remaining issues.
- **Legacy coverage:** preserved, intentionally changed, newly supported and
  unavailable capabilities, including material editors, fitting zones,
  extensions, localized text and established import/export workflows.
- **Scientific evidence:** effective native inputs, result/metric provenance,
  independent regression/convergence checks and separate treatment of corrected
  numerical behavior. Record unrun checks instead of presenting a UI demo as
  numerical evidence.
- **Migration and CAD evidence:** original-file preservation, unknown extension
  data, immutable historical runs, save/recovery, geometry-update correspondence
  and receiver/material/source preservation.
- **Builds and packaging:** pinned dependencies, clean-checkout instructions,
  installed offline workflow evidence for Windows, Linux, Intel macOS and
  native Apple Silicon, plus the exact tested versions/architectures.
- **Maintenance and reuse:** module boundaries, proposed ownership, extension
  API policy, test organization, dependency/asset licenses, attribution,
  temporary patches and adapter retirement/update plans.
- **Review structure:** exact base/head and PR sequence, rationale per change,
  known limitations, reproducible fixtures and concise instructions for review.

## 15.6 Contribution requirements and external outcomes

The current I-Simpa README and official contribution page describe individual
and entity contributor agreements. The inspected PR template says external
contributions will not be merged until the agreement documents are sent. The
linked code-contribution wiki currently contains only a placeholder, so this
plan's PR sizing, discussion sequence and evidence package are recommendations,
not an invented upstream contribution policy. Recheck the actual branch,
template, agreement and submission route before posting. [U1–U3]

The user must review and, if they decide to contribute under it, execute the
applicable agreement themselves. Preserve third-party authorship and license
notices: the user cannot grant additional rights over reused code or datasets
that they do not own or have authority to license. A dependency's inclusion in
a public repository is not sufficient evidence of that authority. [U4]

Maintainers decide whether and how to adopt the redesign. The project's
controllable objective is to build a qualified, maintainable open-source
application and make an honest, reviewable major contribution attempt. Record
requested revisions and the actual outcome. Upstream acceptance is desirable
but cannot be promised; the fork remains a viable delivery route.

### Primary contribution references

Checked on 2026-11-27; recheck at submission time:

- **U1 — Project, license and contribution entry point:** [Current I-Simpa README](https://github.com/Universite-Gustave-Eiffel/I-Simpa/blob/main/README.md).
- **U2 — Official code contribution page:** [Contribute to the code](https://i-simpa.univ-gustave-eiffel.fr/support/contribute/contribute-to-the-code).
- **U3 — Repository guidance:** [PR template](https://github.com/Universite-Gustave-Eiffel/I-Simpa/blob/main/.github/pull_request_template.md), retrieved SHA 88d2911350aafc6534b7594a6490234878b947ce; [linked contribution wiki](https://github.com/Universite-Gustave-Eiffel/I-Simpa/wiki/Contribute-to-the-code).
- **U4 — Contributor terms:** [Individual CLA](https://i-simpa.univ-gustave-eiffel.fr/support/contribute/individual-cla) and [Entity CLA](https://i-simpa.univ-gustave-eiffel.fr/support/contribute/entity-cla).


# 16. EASE 4.4/5 acoustic-calculation coverage

## 16.1 Define parity and freeze the comparison profile

The objective is **at least one independently qualified approach for every
target acoustic calculation family**, integrated into Model/Calculate/Results.
It is not a commitment to reproduce proprietary source code or hidden algorithms.

| Promise | Qualification boundary |
|---|---|
| Physical calculation/output coverage | A qualified method supplies the named physical quantity, supported inputs, receiver domain and declared valid range. This is the QP target. |
| Numerical EASE compatibility | A named compatibility profile reproduces documented definitions/settings and comparison results for an exact product build/module. Differences from a physically improved method remain visible. |
| File/database/manufacturer compatibility | A separately authorized, tested reader/provider supports named versions and datasets. This is not established by implementing the same equations. |

S15 freezes an EASE 4.4 comparison build (4.4.78 is the candidate legacy
baseline) and a specific EASE 5 edition/build/module set. Do not use a moving
"latest EASE" target. The available EASE 5 Third Edition manual, Rev. 72,
April 2025, has Chapter 19 **Appendix A - Calculation Background**, printed
pp. 185–194. Use it as a definition crosswalk and independently test its
equations; audit later-edition differences separately. The Fourth Edition
feature inventory establishes additional families to check, not numerical
equivalence between editions. [N1–N3]

**Retain the correction from the research:** EASE's ordinary Standard Total
SPL includes a statistical reverberant contribution. AFMG also describes
Standard Mapping with Reflections using selected early reflections in complex
summation when Interference Sum is enabled. Therefore "EASE ignores reflection
phase" is not the differentiator. The new scope is validated finite-boundary,
edge/aperture and LF-room behavior with explicit source/boundary assumptions.
Do not infer undocumented scattered-phase or AURA internals. [N4]

Every coverage entry records its exact reference/manual section, product
profile, method/estimator ID, input/result prerequisites, owner, independent
oracle, tolerances, datasets/rights, platform evidence and current state.
Use planned, implemented-unqualified, qualified-for-profile, blocked or
not-applicable-with-reason. A new panel or a single matching map is not qualified.

## 16.2 Calculation and analysis coverage register

The rows below are this project's implementation requirements. S15 verifies
their exact applicability and names against the pinned EASE profile; rows with
explicit extensions are not claims that every EASE edition supplies them.
S17/S18 extend the shared analysis services rather than create another engine
for each metric. The coverage register remains separate from the native-I-Simpa
legacy workflow inventory. [N1–N3]

| ID | Capability or output family | Implementation owner / completion requirement |
|---|---|---|
| EP-01 | Room/air parameters and source/input spectrum | S03/S16: SI units, area/volume, material coverage, atmospheric model, noise, input/global EQ and calibrated source basis; independent unit/reference checks. |
| EP-02 | Absorption area, Sabine/Eyring RT and fast room estimates | TCR/S16: audit native formulas/options, air-loss convention, measured-versus-estimated RT and singular/invalid geometries; numerical references. |
| EP-03 | Direct SPL at points and audience/physical surfaces | S05/S06: calibrated pressure samples, source orientation, visibility mode and receiver estimator; no dependence on a closed-room mesh for free-field studies. |
| EP-04 | Power/complex summation, weighting and bandwidth | S03/S05/S16: recorded source coherence, tonal versus band-integrated results and supported A/C/Z filters; legacy pressure/velocity-energy estimators remain distinct typed definitions. |
| EP-05 | Arrival times and direct shadow handling | S05/S16: defined acoustic/electrical time reference, valid/missing arrivals and qualified obstruction; a blocked ray is not a diffraction solution. |
| EP-06 | Loudspeaker overlap and density | S16: frozen level thresholds, source qualification, ties and counts; distinguish angular/coverage overlap from a sound-pressure sum. |
| EP-07 | ITD gap and localized-source direction | S16: explicit first/next qualifying arrivals, relative-level/precedence rule, direction frame and unavailable states. |
| EP-08 | D/R ratio and critical distance | S16/S17: define direct/reverberant components and the statistical or response-derived estimator; do not equate an estimate with a resolved modal field. |
| EP-09 | Standard statistical Total SPL | S16: defined direct and diffuse/statistical contributions, source normalization and valid-room assumptions; exact legacy profile only when separately tested. |
| EP-10 | Selected early reflections plus a statistical residual | S08/S10/S16: complex early paths where supported, exclusive residual allocation, order/time limits and profile-specific normalization; preserve separately inspectable components. |
| EP-11 | Reflection paths and reflectograms | S08/S18: stable path IDs, surfaces, arrival direction, length/delay, losses and frequency response; distinguish discovered candidates from evaluated arrivals. |
| EP-12 | Full-length geometric response with scattering | SPPS/S17: supported specular/scattered/transmitted energy, complete response duration, stochastic convergence, source radiation and receiver normalization; equivalent output family rather than claimed identical AURA internals. |
| EP-13 | Local decay at receiver locations | S17: a separately qualified receiver-origin/local-decay calculation, domain/loss rules and convergence; do not relabel one source's RT estimate as source-independent local decay. |
| EP-14 | EDT, T10/T20/T30 and user decay fits | Shared metrics/S17: onset, backward integration, decay window, noise/truncation handling, fit diagnostics and invalid results. |
| EP-15 | Early/late sound levels and split-time levels | S16/S17: named L7/L50/L80/custom windows where applicable, absolute calibration and consistent discrete-arrival/energy-bin integration. |
| EP-16 | Clarity and definition | S16/S17: C7/C50/C80/custom splits and D50/other explicitly defined windows; statistical and response-derived approaches have different identities. |
| EP-17 | Centre time and sound strength G | S17: correct time weighting and calibrated reference energy; normalized responses do not automatically supply absolute G. |
| EP-18 | Lateral metrics and directional room measures | S17/S18: LF/LFC and applicable lateral quantities require suitable directional channels; stage-support outputs are separately tagged research extensions when outside the pinned EASE inventory. |
| EP-19 | STI, MTF and speech/noise corrections | S09: the selected standard edition/corrigendum, qualified temporal inputs, level/noise/masking and intermediate values; reuse one service from all result views. |
| EP-20 | STI operating-level optimization | S09/S17/B5-04: recombine unchanged propagation over permitted operating levels, define receiver/area objective and constraints, and version the optimization; no propagation rerun solely for eligible noise/level changes. |
| EP-21 | Historical RaSTI, ALcons, AI/privacy quantities | S17: each named definition/profile has its own references and tests; empirical conversions are not renamed current STI. |
| EP-22 | Speech/music echo criteria | S17/S18: identified criterion, frequency weighting, integration and directional prerequisites; show diagnostic curves and criterion limits. |
| EP-23 | Probe-class response analysis | S18: pressure IR, reflectogram/energy echogram, ETC, frequency/phase, decay and waterfall views with meaningful axes, filtering and predicted/synthesized identity. |
| EP-24 | Binaural response and IACC | S18: qualified left/right responses, orientation/HRTF identity, correlation windows and independent signal tests; unavailable from scalar SPL alone. |
| EP-25 | Mono, binaural and B-format/ambisonic auralization | S18: directional rendering where supported, channel normalization/order, resampling, multichannel convolution and gain preservation; listening normalization is a separate playback setting. |
| EP-26 | Source/directivity/frequency response inspection | S03/S11/S18: calibrated complex response, supported angular/frequency interpolation and near/far-field range; acoustic power requires the corresponding source definition/integration. |
| EP-27 | Arrays, clusters, steering and line-source configurations | S07/S11: element/configuration identity, complex routing/filters and qualified radiation model; manufacturer-specific support only for authorized datasets/providers. |
| EP-28 | Operating level, headroom and maximum SPL | S03/S11: expose only quantities supported by source data and declared RMS/peak/nonlinear limits; a linear normalized radiator does not supply limiter behavior. |
| EP-29 | Maps, distributions, comparisons and reports | B4/B5 plus scientific owners: clipped sampling-domain areas, raw exports, threshold statistics and explicitly defined dB/power averaging; no silent resampling or estimator substitution to match a legend. |
| EP-30 | Project, material, configuration and loudspeaker-file exchange | S19/relevant adapters: independent version/rights/support matrix. Missing FRD/GLL/SGLC or database access does not erase physical capability, and physical capability does not qualify the reader. |
| EP-31 | Calculation controls and captured provenance | B3/scientific adapters: effective source sets, order/time/particle/scattering settings, bands, seeds/threads and convergence; unsupported vendor controls are mapped explicitly or reported, never silently ignored. |
| EP-32 | Remaining legacy/non-acoustic features | S15 inventories light/infrared, texture/visualization and database/editor gaps separately for a scope decision. QP is acoustic-calculation coverage; it is not literal parity with every historical EASE feature or separate AFMG product. |

QP requires qualified evidence for applicable EP-01–EP-29 and EP-31.
S15 cannot quietly mark a difficult acoustic row not applicable merely because
its implementation is missing. A narrower release names its qualified rows
and does not claim QP. EP-30/QS and EP-32 have separate compatibility/scope
records. SysTune, FIRmaker and other separate products are not implicit additions.

### Chapter 19 crosswalk and comparison corpus

S15 links the manual's room-parameter definitions, Direct/Total SPL, overlap,
critical distance, D/R, first arrival, ITD, clarity/split levels, speech/privacy,
density, S/N, direction and bandwidth/weighting sections to the corresponding
EP entries. Preserve the exact manual revision and any later correction. A
manual equation supplies a reference definition, not proof that all versions
or modules implement it identically. [N2]

For each profile save the original project/settings and permitted numerical
exports, source/material versions, receiver coordinates/areas, input spectra,
coherence, calibration, timing, weighting and noise. Add independent analytic,
numerical-convergence and measured cases; EASE is a comparison implementation,
not the sole physics oracle. No screenshot digitization can establish calibrated
complex transfer-function agreement. Tolerances distinguish deterministic
formula checks, source interpolation, stochastic variance and measurement error.

## 16.3 Integrate approaches into the existing UI and run model

Follow Decisions 0005/0007/0009. Outputs remain user-facing quantities; an
approach selector identifies the physical calculation supplying them. Candidate
SPL approaches include coherent direct, statistical total, selected early plus
residual, full geometric energy, refined finite-boundary pressure, and LF wave.
Shared Method settings resolve into one captured effective request.

The same label "Total SPL" must not hide a change between statistical mean
energy and coherent wave pressure. Capture approach/estimator ID, components,
frequency/time/sample definition, source normalization and validity in every
run/result. Existing historical runs keep their original definitions.

Preflight checks the actual data prerequisites for each requested output.
Directional measures need directional data; STI needs its qualified response;
complex phase needs the selected input/group and a valid pressure response.
Unsupported data produces unavailable/blocked output with a repair path.
Switching a Results diagnostic does not secretly calculate missing physics.

An interactive preview has a stated model and measured latency/accuracy scope.
Acousteer-style responsiveness is a performance objective to qualify, not
evidence that a browser prototype already performs a real-time simulation.
Parameter sweeps, delayed recombination and reference comparisons use frozen
runs and the shared query authority.

## 16.4 Authorized Soundvision/EASE 5 exchange

The desired workflow remains: design the system in Soundvision, use its EASE 5
export route through an authorized adapter/provider, then calculate the room
in this application. S19 prepares the concrete interface/data questions and
qualifies a supported implementation; it does not presume a proprietary
decoder, agreement or permission already exists.

L-Acoustics' v15.0 bulletin describes XLD placement/type/orientation/gain and
SGLC configuration data, including mechanical/electronic settings, with GLL
dependencies. It also documents virtual-module representations. Its collaboration
announcement describes configuration and Autofilter preservation. These are
requirements for the adapter, not an open general-purpose evaluation API. [N11]

Separate placement import, configuration import and calibrated radiation-provider
qualification. The full QS claim needs all three for the named products.
Preserve originals, source/export/provider versions, array/splay/virtual-module
structure, origins/axes, phase/time/reference-distance conventions, gain,
polarity, delay, filters/presets/Autofilter and calibration/headroom rules.
Declare which processing is already embedded so it is applied once.

The provider contract must evaluate suitable complex radiation in the source
directions required by reflections/diffraction, and supply distributed or
equivalent sources where a far-field balloon is insufficient. A placement
export alone cannot provide this. A GLL's support for phase data does not
establish rights or an available third-party runtime. [N12]

Manufacturer fixtures cover one box, curved and virtual-module arrays, subs,
processing changes and revised exports. Check transforms/configuration first,
then calibrated complex direct response and band SPL. Import/update is an
atomic reviewable command preserving CAD/source identities and historical runs.
Source references with missing phase or calibration remain missing; idealized
assumptions are explicitly different providers. Open analytic/measured providers
keep other scientific work independent of manufacturer negotiations.

Prepare any manufacturer questions as reviewable material; sending messages,
accepting terms or distributing restricted datasets follows the user's actual
authorization and data rights. This plan does not contact third parties.

# 17. Frequency-dependent 3D finite-boundary path engine

## 17.1 Scope and shared architecture

The new engine discovers candidate fields even when a zero-width specular
ray misses material, then evaluates complex pressure on the actual geometry.
It combines geometric beam/support-plane search, finite-boundary response,
and explicit physical-edge/aperture candidates. S08 remains the ordinary
specular baseline; S20–S23 are the new extension.

All state, jobs, frozen requests and results use the existing Python services.
Native kernels or external workers remain behind versioned adapters. React/
Three.js presents geometry, captured diagnostic paths and result queries; it
does not own another solver, editable scene or persistent result authority.

```mermaid
flowchart TD
    G["Frozen physical scene and source inputs"] --> P["S20 planes, patches and beam candidates"]
    G --> E["S20 physical edges and apertures"]
    P --> F["S21 complex finite-boundary evaluation"]
    E --> D["S22 finite-edge and mixed paths"]
    F --> C["S23 exclusive field ownership"]
    D --> C
    C --> H["Complex transfer function per input and receiver"]
    H --> B["Source coherence, band power and area statistics"]
```

Q5 covers a measured validity range. Retaining phase, widening rays or adding
one Fresnel factor per bounce does not establish a general LF-room solution.
Full low-frequency modes/standing waves remain S13/Q4. An ideal rigid shoebox's
coherent image solution is a special reference case, not proof for arbitrary
geometry and impedance. [N15]

## 17.2 Physical scene and invariant topology

S20 derives an immutable physical-boundary model from the frozen CAD scene:

| Record | Required information |
|---|---|
| Plane group | Unbounded normalized supporting plane, coordinate transforms and member references; grouping does not occupy or seal empty space. |
| Physical patch | Actual polygonal domain, outer/hole loops, side/orientation, material/impedance model, original-to-derived lineage and numerical tessellation. |
| Physical edge | Finite endpoints, adjacent faces/normals, wedge geometry, boundary classification, visibility intervals and stable identity. |
| Aperture | True opening, finite thickness/lining/backing/cavity/connected-space context and boundary identity; distinguish a long slit from a square hole. |
| Candidate/contribution | Source/input, receiver samples, ordered interaction topology, reference geometry, evaluator, owned components, complex response, validity/error and provenance. |

Coplanar mesh seams do not become physical diffraction edges. Material
discontinuities remain relevant even without a geometric wedge. Shared solid
vertices do not become free apertures. Preserve T-junction repair and CAD
lineage under Decision 0001/AC-18. Group nearly coplanar surfaces for acceleration
only with a documented geometric/phase error budget; retain the actual geometry.

## 17.3 Discover candidates before evaluating their field

Start with deterministic first-order references for plausible physical
patches, using each supporting plane. Mirror the source and reconstruct the
nominal point, exact reference distance and incidence/launch/arrival geometry.
For a normalized plane n dot x = d:

\[
\mathbf{S}'=\mathbf{S}-2\mathbf{n}(\mathbf{n}\cdot\mathbf{S}-d).
\]

If the nominal point lies outside the patch or inside an opening, retain the
candidate when nearby physical boundary can contribute. Record its classification;
do not label the virtual point a physical reflection in empty space.

Add low-order surface sequences and conservative beam-guided higher orders.
Geometric beams group angular ray bundles, split/clip at real boundaries and
store interaction topology. Their width is not an acoustic wavelength or an
automatic diffraction model. Classical acoustic beam tracing is a reuse/reference
route, not a reason to write an entire tracer before candidate qualification. [N10]

Build edge/aperture candidates independently so an absent valid central ray
does not erase a path class. Reconstruct exact receiver geometry rather than
using a receiver capture-radius hit distance as the phase distance. Deduplicate
candidate paths by physical topology and geometry, not triangle IDs.

Visibility applies to the contribution being evaluated: a blocked reference
ray can invalidate its geometric specular term without proving the full
finite-boundary/diffracted field is zero. Partial patch/edge visibility must
be resolved by the selected evaluator, including its shadow-boundary treatment.

## 17.4 Frequency-dependent Fresnel footprints

For a valid single-plane reference, q on that plane has path excess

\[
\Delta L(\mathbf{q})=|\mathbf{S}-\mathbf{q}|+|\mathbf{q}-\mathbf{R}|-L_0,
\qquad L_0=|\mathbf{S}'-\mathbf{R}|.
\]

The first zone uses 0 <= delta L <= lambda/2, lambda = c/f. Further zones
use successive half-wavelength boundaries. In unfolded space, intersect the
constant-total-path ellipsoid (foci S' and R) with the supporting plane.
The footprint depends on source, receiver, frequency, distances and incidence.
It is not a fixed cylinder emitted once from a source for all map receivers.

Near the specular point, the paraxial half-width across the incidence plane is
approximately sqrt(lambda*r1*r2/(r1+r2)); along it the half-width is divided by
abs(cos(theta)). Use exact path-excess geometry when the approximation breaks
down, including grazing cases. The footprint is a phase/search construction,
not an SPL distribution or the physical width of a sound wave.

The mandatory 3D fixture lifts the earlier 2D example into z-height coordinates:
S=(-10,0,10) m, R=(10,0,10) m, z=0, c=343 m/s. The reference point is
Q=(0,0,0), L0=20*sqrt(2) m. Exact first-zone half-widths are:

| Frequency | Wavelength | Along x | Along y |
|---|---:|---:|---:|
| 50 Hz | 6.860 m | 9.242284 m | 7.172778 m |
| 500 Hz | 0.686 m | 3.087596 m | 2.209109 m |
| 5000 Hz | 0.0686 m | 0.984070 m | 0.696685 m |

For a finite patch 1 <= x <= 14, -11 <= y <= 11 at z=0, Q misses material
at every frequency. Material overlaps the first zone at 50/500 Hz and is just
outside it at 5 kHz; neither overlap nor its absence specifies the pressure.
Separately test a long slit 1 cm wide and a 1 cm square opening at Q, with
their out-of-plane dimensions and thickness explicitly defined.

Use footprint/zone tests to prioritize evaluation. A first-zone or third-zone
boundary is not a universal zero-response cutoff. Initially compare expanded
or unpruned searches and establish complex-pressure convergence; later pruning
needs an error budget and evidence. No width-equals-wavelength merge rule may
silently seal an aperture.

## 17.5 Thick-ray bounds and acceleration

A capsule, cylinder, ellipsoid bound or BVH query may collect nearby patches
and edges, followed by an actual domain/path-excess test. For an unfolded
segment L0 and permitted excess delta=m*lambda/2, the ellipsoid has semiaxes
a=(L0+delta)/2 and b=sqrt(a*a-(L0/2)^2). Any cheaper search volume must
conservatively bound the chosen region in the correct transformed geometry.

Do not reflect an entire thick ray when one corner touches a panel. Partial
geometric coverage requires splitting/clipping or finite-boundary evaluation.
An intercepted cross-section percentage is not a pressure or energy coefficient.
Overlapping search volumes must not multiply count the same contribution.

Cache source-level beam topology separately from receiver-conditioned footprints.
Batch receiver tiles and reuse spatial structures. Record the minimum frequency,
zone/order/time envelope and pruning policy; lowering the requested frequency
can require candidate rediscovery. Profile before choosing a native/GPU kernel.

## 17.6 Complex finite-surface evaluation

S21 evaluates the occupied patch and openings with a derived, benchmarked
formulation. A schematic physical-optics expression is

\[
H_\Gamma(f)\approx\int_\Gamma
W(\mathbf{S},\mathbf{q},\mathbf{R},f)
e^{-ik(|\mathbf{S}-\mathbf{q}|+|\mathbf{q}-\mathbf{R}|)}\,dA.
\]

This is a work specification, not a complete formula for W or an exact solver.
The chosen boundary formulation supplies source radiation, spreading,
normal/obliquity factors, boundary pressure/normal-derivative information,
material response and visibility. Physical optics approximates boundary fields;
a BEM reference solves the corresponding unknown boundary fields. Rindel's
finite-reflector work is one approximation/reference route to evaluate. [N9]

Use complex source data in the directions relevant to each contribution;
a large footprint may require more than the central ray's directivity value.
Numerical subdivision is quadrature, not a set of independent tiny physical
reflectors. Establish phase-aware integration and both absolute and relative
error tolerances, especially near deep nulls.

An intact-boundary reference plus a complex aperture correction is possible
when consistently derived. Subtracting a guessed missing-area percentage is
not generally exact: the aperture changes the boundary field. Partial visibility
clipping also introduces a shadow boundary that needs an appropriate transition.
Thickness, backing/cavities and close-edge interaction define the joint model's
scope; compare difficult cases with a suitable wave/boundary reference. [N14]

## 17.7 Finite edges, mixed paths and exclusive ownership

S22 uses a qualified 3D finite-edge formulation or reusable implementation.
An edge is a finite line of secondary contributions; its stationary/shortest
point is useful for search but is not the entire edge response. Resolve
visibility intervals along the edge. Qualify a uniform transition through
shadow/reflection boundaries and supported source/receiver positions.

Evaluate ED/BTMS and UTD/UDFA-type methods for their actual rigid/soft/impedance,
finite-edge and higher-order regimes. ED's documented external convex Neumann scattering scope
and UDFA's transfer/filter functions are useful boundaries, not claims of a
general arbitrary-impedance room solver. [N5, N6]

Progress from source-edge-receiver to supported reflection-edge, edge-reflection
and multiple-edge sequences. Close edges, slots, thin screens and repeated
diffraction may be coupled; independent per-edge products need quantified
limits or a joint/wave model. Likewise, a multi-patch finite reflection is not
universally a product of independent first-order Fresnel factors.

Every evaluated contribution has one owner. A finite-boundary formulation
may already include the edge effect that an explicit diffraction term would
represent. Define either a consistent geometric-plus-edge decomposition or a
finite-boundary representation with its required remaining terms. Do not add
two descriptions of the same field. Preserve exclusive ownership across
geometric paths, finite-surface corrections, diffraction, wave frequency bands
and any statistical tail; validate the continuous total field. [N13]

## 17.8 Pressure, band SPL and the LF-wave boundary

Return calibrated complex transfer functions per independent input and receiver,
not only one scalar attenuation per band. Preserve source/DSP phase and the
defined sign/time origin. For one-sided input spectra:

\[
S_{pp}=\mathbf{H}\,\mathbf{S}_{xx}\,\mathbf{H}^H,\qquad
L_{p,B}=10\log_{10}\left(\frac{\int_B S_{pp}(f)\,df}{p_{\mathrm{ref}}^2}\right),
\quad p_{\mathrm{ref}}=20\,\mu\mathrm{Pa}.
\]

The initial coherent-group/independent-group model may use the corresponding
block structure; this contract does not require unsupported arbitrary partial
coherence to be invented. Resolve frequency interference before power integration.
Integrate area-weighted squared pressure over mapping cells after point
evaluation. Do not average complex pressures across an audience as its SPL.
Pressure and velocity/intensity estimators retain distinct units and definitions.

Use full LF wave calculation where geometric finite-boundary approximations
are outside their demonstrated range. A geometrically unresolved 1 cm slit
does not become resolved because the wave grid samples a 50 Hz wavelength.
Qualify real aperture geometry or its subgrid model, actual array/equivalent-source
injection and wave-based audience output separately.

Align calibration, phase/time origins and source models before any wave/geometric
overlap. Validate the crossover itself; disagreement can introduce artificial
cancellation. The full wave response already includes the interactions and decay
in its modeled band/time range, so it cannot receive the same paths or an extra
LF reverberant tail again. Statistical energy totals have no unique phase.

## 17.9 Captured settings, inspection and completion gates

Extend S01's requests/manifests with physical-geometry and boundary-model hashes,
candidate/search algorithm version, frequency envelope, beam/zone/order/time
limits, pruning criterion, edge order/coupling mode, evaluator/formulation,
quadrature/error settings, source-provider version, contribution ledger,
receiver discretization and resource/convergence evidence. A material change
may reuse geometry, but can invalidate amplitude-based pruning; source pose,
geometry, provider radiation or frequency-envelope changes invalidate affected
caches. Every recombination remains a new recorded derivation.

Results can inspect a selected contribution's physical patches/edges, virtual
reference points, actual path/evaluator, frequency footprint, delay, amplitude,
phase, owned terms and validity. Search-only constructs are labeled diagnostic;
a footprint overlay is not a sound-level result. Preserve the captured run
geometry even after CAD revisions.

The first concrete milestone is FP-01: one finite reflector with Q moving
from inside material, across an edge and into a hole, with independent complex-
pressure comparison and convergence in the declared configurations. Its protocol,
predeclared tolerances, source/boundary definitions, resource budget and recorded
go/no-go decision precede production S20–S23. The large exact-footprint example
is a geometry fixture, not a completed pressure benchmark. Only after a go
decision add broader edges, mixed/higher orders and integrated audience workloads. S23/Q5 requires AC-20–AC-29 and
independent references, not simply visually plausible paths.

Before claiming club/theatre/hall prediction, record runtime/memory/storage,
cancellation/recovery, per-platform execution, source/material uncertainty,
grazing/caustic/near-boundary limits, sampling and geometric-resolution sensitivity.
Use analytic limits, wave/boundary references and calibrated measurements as
appropriate. Model agreement alone is not experimental validation.

## 17.10 Repository integration and continuing work

The scope/ledger reconciliation below is recorded in
[reconciliation-2026-11-29.md](reconciliation-2026-11-29.md). Continue from the
actual preserved task states; no scientific completion is implied:


1. Keep S15–S23 pending until real work/evidence changes their state. Preserve
   the original 61 IDs, states and evidence recorded at reconciliation.
2. Maintain synchronized S14 closure, staged S16 and Q5/QP/QS/QF scope in the
   ledger/validator and applicable release manifest;
   keep the A04/S01 and U03/R03/QF graph acyclic. S19 is conditional on a
   manufacturer-exchange claim, not a hidden prerequisite for physical acoustics.
3. Reconcile the capability/legacy inventory, S01 schemas, physical topology,
   output approaches, independent AC/EP fixtures and affected design examples.
   Do not fabricate changed decision files or an approved design revision.
4. Preserve the existing web-first/native-integration order and all four
   platform lanes. S15 scope/oracle work, provider feasibility and bounded
   numerical experiments may progress without declaring production gates passed.
5. Record the real diff, validation and outstanding evidence. This document
   does not implement an engine, alter a repository task state, contact a
   manufacturer, submit a PR or establish numerical EASE equivalence.

## 17.11 Additional primary evidence and reference limits

Checked 2026-11-29 for this scope update. Pin actual source/data revisions at
adoption. Existing REF-/U references retain their earlier inspection dates.

- **N1 — EASE 4.4 definitions:** [Official manual](https://www.afmg.eu/sites/default/files/2021-09/Ease44Help_0.pdf) and [upgrade history](https://www.afmg.eu/en/ease-4-upgrade-history).
- **N2 — EASE 5 definition crosswalk:** [Third Edition manual, Rev. 72, April 2025](https://www.afmg.eu/sites/default/files/2025-04/EASE_5-TE_UsersGuide.pdf), Chapter 19, printed pp. 185–194; historical document, not an assertion of the latest build's internal implementation.
- **N3 — EASE calculation families:** [Official Fourth Edition feature inventory](https://www.afmg.eu/en/ease). Public feature descriptions require profile-specific numerical qualification.
- **N4 — Statistical total and coherent selected reflections:** [AFMG staff clarification](https://afmg-network.com/viewtopic.php?t=1566).
- **N5 — Finite-edge code/reference:** [Peter Svensson's EDtoolbox](https://github.com/upsvensson/Edge-diffraction-Matlab-toolbox); documented external Neumann-boundary scattering, README BSD license. Audit the selected files and dependencies.
- **N6 — Complex diffraction functions:** [Kirsch/Ewert UDFA toolbox](https://zenodo.org/records/13771101), including underlying UTD/BTMS methods; validate the adopted functions and audit the actual package license.
- **N7 — Integrated candidate:** [acoustic-spaces](https://github.com/naelolaiz/acoustic-spaces) and [simulation documentation](https://github.com/naelolaiz/acoustic-spaces/blob/main/docs/simulation.md). Candidate claims and self-tests do not replace independent source/map/edge/wave qualification.
- **N8 — Additional boundary/wave candidates:** [Bempp-cl](https://github.com/bempp/bempp-cl) and [edg-acoustics](https://github.com/Building-acoustics-TU-Eindhoven/edg-acoustics). Evaluate only for a defined formulation/reference need.
- **N9 — Finite reflector approximation:** [Rindel, Sound Reflections, BNAM 2026](https://odeon.dk/pdf/RINDEL_BNAM2026.pdf).
- **N10 — Beam discovery architecture:** [Funkhouser et al., A beam tracing method for interactive architectural acoustics, JASA 2004](https://min.nl/publications/funk04.pdf).
- **N11 — Manufacturer exchange facts:** [L-Acoustics collaboration announcement](https://www.l-acoustics.com/press-releases/l-acoustics-announces-collaboration-with-afmg-on-ease-5-integration-enhancing-soundvision-workflow/) and [manufacturer technical bulletin v15.0, hosted by distributor](https://www.bestecaudio.com/wp-content/uploads/GLL_EASE_TB_EN.pdf).
- **N12 — Source-format capabilities:** [AFMG GLL description](https://www.afmg.eu/en/gll-loudspeaker-file-format); phase-capable data does not establish an openly redistributable evaluator.
- **N13 — Contribution ownership precedent:** [Treble geometric hybridization documentation](https://docs.treble.tech/geometrical-solver/impulse-response).
- **N14 — Aperture coupling reference:** [Holley/Schnitzer, Extraordinary transmission through a narrow slit](https://arxiv.org/abs/1812.06753).
- **N15 — Ideal room image reference:** [Allen/Berkley, Image method for efficiently simulating small-room acoustics, 1979](https://jontalle.web.engr.illinois.edu/Public/Allen-PDFs/PDFs/AllenBerkley79.pdf).

The work packages, EP/AC cases, scope boundaries and proposed architecture are
project requirements. No cited vendor or library promises this implementation,
its performance, permission to use restricted data, or numerical qualification.


### Browser candidate WB-A07-C1 — 2026-11-30

The broader calculation workflow is now a concrete web design under
[Decision 0021](decisions/0021-broader-calculation-workflow.md): captured queued
requests, staged logs/recovery/retries, six representative advanced input/result
fixtures, compatible relative-energy response comparisons and saved printable
report definitions. Use the [calculation walkthrough](calculation-workflow-demo.md)
and the [A07 baseline review](reviews/2026-11-30-a07-baseline-review.md).

A07 is still pending. The 35-family audit identifies remaining legacy routes,
including fitting-zone creation/properties and industrial workflow, normals and
repairs, library operations, linked receiver/directivity and format/native-result
states. Complete those reachable designs and required human/technical evidence
before accepting the candidate. Fixture captures, browser checks and source review
do not qualify scientific outputs or replace representative-user sessions. One
shell and browser-first iteration remain the accepted direction.

### Browser-doable A07 pass — WB-A07-C2 (2026-12-01)

[Decision 0023](decisions/0023-browser-a07-completion.md) completes the enumerated browser design routes with shared models, explicit backend-unavailable variants and original-data retention. The [register](reviews/2026-12-01-a07-browser-register.md) separates interactive browser behavior from native parity. No beta/scientific/installed task closes. Human comparison/acceptance and the technical/platform review remain formal A07 requirements.

### Engine frequency ranges and standards preference — 2026-12-01

[Decision 0024](decisions/0024-engine-frequency-capabilities.md) records the user's
requirement for engine/method/output-specific frequency capabilities and European
standards preference. S01 capability/result contracts and calculation/result UI
must support one shared selection over method capabilities, captured per-method
axes/provenance and
explicit coverage/compatibility handling. Existing shared-band browser/native
adapters are retained until those capabilities are implemented and qualified;
no engine is assigned an invented 20 Hz lower limit. Task/gate states unchanged.

The shared-selector browser implementation follows the latest user clarification:
one selection, available-band union, method-specific effective subsets. Decision
0024 and contracts describe actual current browser scope; native range extensions
and narrowband grid adapters remain unqualified. Existing task/gate states stay
unchanged.

### Linked echogram inspection — 2026-12-01

[Decision 0025](decisions/0025-linked-echogram-inspection.md) implements the saved
EASE-path reference in the browser: linked peaks/routes/faces, optional Haas,
one face/group exclusion control, aligned band plots and view exports. Imported
path events retain provenance and are separate from synthetic energy responses.
This adds browser evidence to A07; no native path decoder/solver, scientific or
platform task/gate is promoted.

### Minimum frontend–Python boundary — 2026-12-01

[native-wire-v1.md](native-wire-v1.md) now defines the first native material-edit /
SPPS / result / save-copy workflow boundary. The canonical JSON schema, generated
TypeScript DTO/decoder, Python guards and shared conformance fixtures are delivered.
A04/S01 task states remain unchanged: native service dispatch, durable identity/
revision/receipt ownership, output semantics and bindings are not qualified by
schema tests. Bind the existing services through this boundary next.


### First real web → Python → SPPS loop — 2026-12-01

[Decision 0026](decisions/0026-real-native-web-workflow.md) and the
[workflow guide](native-web-workflow.md) record the connected bounded native
adapter: real old-project geometry, material reassignment, atomic method settings,
compiled SPPS execution, raw native receiver-energy inspection/CSV, preserved
separate .proj copy and fresh-service reopen with exact result hashes. This adds
A04/S01/A05 evidence without closing their broader criteria or A07/platform/
scientific gates. The three public reference projects are pinned with source URLs
and hashes. Elmia Hall is the next valuable measured comparison after full
geometry/mesh preparation is qualified; it is currently blocked explicitly.


### Fresh native study and workbench alignment — 2026-12-01

[Decision 0027](decisions/0027-fresh-native-study.md) and the
[workflow guide](fresh-native-study.md) record the completed current-input export,
fresh TetGen meshing, native material/source/receiver edits and actual point/map
results, declared Pa²/SPL references, guarded Schroeder/EDT/T20/T30/C50/C80 and
separate-copy persistence. Elmia runs without a historical recipe. Native
localization, surface incidence and LP64 triangle serialization defects were
corrected and tested. Wire v1 has 19 operations; an exact schema fingerprint
prevents old-service/new-frontend combinations. The native UI retains the reviewed
workbench chrome, shared panels and energy chart rather than the temporary bare
shell. The [evidence gate](gates/fresh-native-study.json) separates 17 full-workflow
browser checks, the layout follow-up, analytical/native controls and fresh-service
reopen evidence from scientific, old-GUI, A07 and platform qualification. Existing
task/gate states remain unchanged; native creation/import/recovery/advanced-scope
parity and measured/convergence work remain open.


### Native progress and reconnect — 2026-12-01

[Decision 0028](decisions/0028-native-calculation-progress.md) adds real SPPS
reported progress, indeterminate preparation/checking phases, serial polling and
explicit connection loss. The actual user run was reattached without restarting
or cancelling it. Fresh runs retain durable exit receipts; working inputs and
managed run metadata can be restored. Legacy outputs lacking an observed exit
remain explicitly recovered/unverified rather than successful. This is scoped
current-Mac integration evidence, not full lifecycle/scientific/platform/A07
qualification. See `gates/native-calculation-progress.json`.

### Result frequency selection — 2026-12-02

Approved: individual band, Broadband (all calculated bands), or inclusive continuous
custom range; no arbitrary subsets. Shared selector and typed result query policy;
sum linear energy before logarithms, Schroeder integration or parameter derivation.
Native point responses and surface maps opt in through quantity capabilities;
synthetic SPL views/comparisons share the selector and common-scale level sum.
Non-additive/independently normalized data remain single-band with explanation.
Details/evidence: decisions/0029-result-frequency-aggregation.md.

### Native UI must use the approved workbench baseline — 2026-12-02

Decision 0030: the HTML design remains the presentation source of truth for native
Model, Calculate and Results, with the later continuous frequency selector and
persistent manual legend corrections. Shared ribbons/catalogue/section controls
and matching panels replace the separate minimal native UI. Unsupported native
bindings remain explicit in their baseline locations; no synthetic functionality
or scientific/platform/A07 acceptance is implied. Evidence and binding gaps:
`decisions/0030-native-ui-design-baseline.md`, `gates/native-ui-baseline.json`.

### Laboratori real-study integration — 2026-12-02

Completed the first saved seven-listener MAN NORM NEW native run with all 21 source
bands and fresh meshing. Referenced balloon assets are captured without substitution;
the two source-importer fixes pass the supplied full-grid oracle. Both native runs
reopen with unchanged samples. Next: convergence and numerical-loss checks, then
qualified audience-grid mapping and matched EASE comparison. Decision/evidence:
`decisions/0032-laboratori-native-study.md`, `gates/laboratori-native-study.json`.

### Native CAD annotation and audience-map integration — 2026-12-02

Decision [0033](decisions/0033-cad-groups-and-receiving-domains.md) defines a
repeatable DXF classification/import path for existing native studies: CAD groups,
EASE-AREAS receiving polygons, stable identities, original coordinates and captured
result provenance. Laboratori adds 66 audience domains alongside its seven
listeners without replacing room geometry/materials. Cover-grid clipping uses
native parent-cell levels, with its approximation disclosed. This is a bounded
integration step; initial CAD-to-room creation, revised geometry reconciliation,
legacy extension round trips and scientific/platform gates remain unqualified.

### Recover triangular receiving domains — 2026-12-02

[Decision 0035](decisions/0035-recover-triangular-receiving-domains.md) adds explicit
CAD-parent recovery for EASE's three-quad receiving partitions. The current native
study has 46 receiving domains (ten triangles plus 36 quads); historical runs
retain their 66-area snapshots. Coplanarity alone never triggers a merge.
Matching native settings, identity/provenance retention, exact Undo/Redo and a new
real SPPS validation are required. No room geometry or material merge is implied.

### Approved project format — 2026-12-02

[Decision 0036](decisions/0036-isimpa-project-format.md): normal project files use
**.isimpa**, with version/required-feature information inside the file. **.proj**
remains legacy import and explicit compatibility-checked export. There is no
third production `.isimpa-study` format: retire its prototype writer and convert
only retained prototype fixtures, preserving synthetic provenance.

S01/A04 specify container/authority/migration contracts; B1-03 implements complete
safe migration, saving, reopening and recovery. Preserve original bytes, unknown
data, assets, stable identities, receiver lineage and immutable captures/results.
Faithful legacy export requires a named target/profile check; unsupported
semantics are reported and block that export rather than being silently dropped.
B3/B4 retain provenance; B6-03/B6-04 qualify COMP cases and file associations.
The bounded native adapter now uses the schema-1 `.isimpa` reader/writer, verified migration and recovery of Decision 0038. Legacy `.proj` export is checked and never replaces the modern save point; full compatibility/platform acceptance remains pending.

### Approved SPPS polygon-aware sampling — 2026-12-02

[Decision 0037](decisions/0037-spps-polygon-aware-receiver-sampling.md): extend our
SPPS fork's passive receiver recording to retain only crossings inside each
actual polygon cell and normalize by its actual area. Keep emission/propagation,
reflections, material/air losses, scattering, extinction and legacy receiver
estimators intact. Do not turn receiving geometry into physical barriers.

S01/A04 define versioned estimator/capability/capture semantics. S02 freezes
independent analytical and legacy-reference fixtures/tolerances. S04 implements
and qualifies the bounded geometry/sampling work; S17 integrates it with SPPS
execution and results. B3/B4 expose unsupported capabilities, retained-cell areas,
algorithm versions and provenance throughout preflight, queries and exports.

Acceptance includes rectangle equivalence, uniform/nonuniform analytical fields,
edge/vertex/concave/hole/empty-cell cases where supported, once-only contribution
ownership, passive-receiver/point-response regressions, particle/grid convergence,
resource cost and platform/round-trip evidence. Stochastic comparisons use
justified tolerances, not an unconditional byte-identical requirement.

Legacy inputs and captured results retain their original meaning. Upgrading a
live sampler is a recorded algorithm/input change requiring a new run; no silent
fallback or reinterpretation is allowed. Existing parent-cell display clipping
remains a labelled legacy approximation until the new capability is qualified.
This receiver-estimator work does not add a dependency on later finite-boundary,
coherent-pressure or wave milestones, and does not change Delivery I's scope.

Both approvals are allocated within the existing 70 packages. The native authoring implementation below supplies bounded format/runtime evidence. Polygon-aware sampler implementation, scientific, full legacy compatibility, A07 and platform gates remain separately pending.


### Native project authoring implementation — 2026-12-02

[Decision 0038](decisions/0038-native-project-authoring.md), the
[native workflow guide](native-authoring.md) and
[gate evidence](gates/native-authoring.json) record the connected local workflow:
new empty/simple room → initial acoustic DXF review/import → native material,
source/listener/polygon creation/import → fresh SPPS → actual results → complete
`.isimpa` save/reopen and recovery. The reviewed workspace design is reused.

The schema-1 container retains a single authoritative native document, stable
identities, original bytes, optional unknown data, referenced assets and frozen
runs/results. Laboratori migration preserves the current 46-area/7-listener
working inputs, all seven runs and exact raw report members. The production
native file paths offer `.isimpa` and checked legacy `.proj`, with historical
prototype fixtures outside that native file lifecycle.

Initial DXF support is deliberately a declared subset into empty room geometry.
Revised-CAD reconciliation, every legacy workflow/format, full scenarios, advanced
methods, desktop packaging and representative-user/scientific/platform acceptance
remain open. Existing covering-grid polygon sampling is unchanged; Decision 0037
is a separate pending implementation. This evidence does not promote production
package states or bypass A07/A06.

### Native calculation selection and progress refinement — 2026-12-02

[Decision 0039](decisions/0039-native-calculation-scope-and-progress.md) records
calculation-only source/receiver selection, one-run combined-source semantics,
actual native subset/output preparation, persisted request scope, selected-source
band capabilities, visible active progress and responsive calculation labels.
Verified prepared never-started queue recovery preserves accepted jobs across
service updates without rerunning started work. This is bounded integration
within A04/A05/B3/B4; task states and qualification dependencies are unchanged.

### Multiple mapping groups and Results review — 2026-12-02

[Decision 0040](decisions/0040-mapping-group-views-and-results-review.md) connects
multiple captured mapping groups to display/query/export consumers, with explicit
empty selection, unchanged frequency/manual legend state, per-run session choices
and shared HTML/native controls. It also resolves bounded Results/Calculate layout
and navigation findings. This is interface work within A02/A05/A07/B4; numerical
engines, project formats, package states and qualification dependencies are unchanged.

### Native scenarios, linked inspection, comparisons and reports — 2026-12-03

[Decision 0042](decisions/0042-native-scenarios-inspection-comparisons-reports.md)
and the [native study guide](native-studies.md) record the implemented local
phase under Decision 0041: independent cases, frozen-source markers and actual
2D/3D patch inspection, shared-group/scale maps and supported differences,
response/metric comparisons, captured input summaries, offline HTML/PDF reports
and complete `.isimpa` save/reopen/recovery. The real Laboratori demonstration
retains both cases and all 13 runs. [Gate evidence](gates/native-studies.json)
separates integration checks from convergence/scientific qualification.
Production package states/dependencies, A07/A06, the pending polygon estimator
and required platform qualification are unchanged.

### Step 1 only: feature-preservation review — 2026-12-03

The user requested review before further desktop work.
[The current review](reviews/2026-12-03-feature-preservation.md) and
[35-family ledger](reviews/2026-12-03-feature-preservation.json) retain legacy
and agreed HTML capabilities as requirements, with zero approved removals.
The native subset does not establish full parity; stored data and usable
operations remain distinct. Bounded visibility/draft/context regressions are
corrected, with source, real-project and browser evidence kept separate.
This scope starts no desktop packaging, solver or broad native feature phase;
A07 acceptance and existing production dependencies/states remain unchanged.

### Native checklist correction in progress — 2026-12-03

[Decision 0043](decisions/0043-native-feature-connections.md) records real native
connections after the preservation review. The user authorized correction of
the remaining checklist, not a documentation-only reclassification.
[Remaining work](native-feature-connections.md) stays explicit. All required
legacy/design capabilities remain in scope; no missing feature is retired and
no complete checklist, A07, desktop, scientific or production pass is inferred.

### Real-project workflow verification — 2026-12-06

[Decision 0050](decisions/0050-laboratori-workflow-verification.md) records a
separate Laboratori browser review: real scenario edits and fresh-mesh SPPS,
native map/cell/response inspection, group-filtered comparison, captured-input
context, report export and portable save/reopen, independently verified in a
fresh Python service. Source-band capability validation and comparison-context
error handling are repaired. The original project and user preview are protected.
Closed-component/air-space classification remains an explicit finding; bounded
workflow success does not change A07, scientific/platform qualification or any
production task state. [Verification](gates/laboratori-workflow-acceptance.json).

### Full current UI verification — 2026-12-10

[Decision 0051](decisions/0051-full-current-ui-audit.md) records the requested
agent-based visual and UI-edit verification on a frozen current build. All 35
retained families and 246 cases are accounted for in the final
[evidence record](gates/full-ui-20261210.json), with failed paths and unavailable
qualification preserved. The audit identifies source frequency-table alignment,
scene-fitting preparation, draft handling and result-reader problems that need
correction and regression checks before accepting those workflows. No required
feature, dependency, production task state or qualification gate is retired or
promoted by a successful alternate path or an automated UI observation.

### Audit correctness and interface repairs — 2026-12-10

[Decision 0052](decisions/0052-audit-correctness-and-ui-repairs.md) records the
implemented follow-up to the full UI audit: sparse native frequency alignment,
conforming region constraints, protected asynchronous/modal edits, accessible
actions and keyboard focus, reusable typed readers and immutable derivation
bases. Renderer/recording lifecycle corrections and additional clipboard,
archived geometry and topology-diagnostic paths have separate scoped evidence.
The [repair gate](gates/full-ui-repairs-20261210.json) does not replace the
historical audit or retire unavailable host/provider/scientific requirements.

### Repaired-release review — 10 December 2026

The fresh [visual/UI review](decisions/0053-postrepair-visual-ui-review.md)
classifies all 246 retained cases: **220 passed, 4 failed, 22 blocked**. The four
confirmed failures are valid-only receiving-polygon draft loss, changed map
derivation after reopening a study, overlapping result-catalog columns and
standalone meshing that silently omits an opened room. Acoustic execution remains
correctly blocked for that open room. These failures and the unresolved longer
Chromium-session stall remain acceptance work; successful alternative paths do
not retire them. Platform/provider/scientific/corpus blocks remain requirements.
The [complete evidence](gates/postrepair-ui-review-20261210.json) pins the frozen
release and preserves original projects/previews. No production task is promoted.

### Intel desktop alpha implementation — 14 December 2026

The user authorized the native-alpha phase. [Decision0054](decisions/0054-native-intel-desktop-alpha.md)
connects the same frontend to native Intel Mac windows, files, lifecycle and
packaged engines/runtime. Browser-first development remains the normal UI loop.
[Evidence](gates/desktop-alpha-20261214.json) includes a complete Laboratori
roundtrip, raw numerical controls and native transport/file/window tests.
Platform, physical-device, clean-machine, signing and scientific qualification
boundaries remain explicit; no required capability or platform is dropped.

### Old/new numerical and usability comparison — 14 December 2026

The user requested stability of deterministic results alongside improved workflow
and features. The [initial numerical gate](gates/old-new-numerical-comparison-20261214.json)
compares retained older1.4-derived and packaged engines on matching frozen inputs:
seven SPPS bands/two fixed seeds, repeatability, classical direct/Sabine/Eyring
tables and a dense-equivalent sparse-spectrum correction control. Stable lanes
matched raw files byte for byte. Meshing/export changes, changed polygon sampling,
official-release GUI parity, convergence and physical-platform acceptance are
separate lanes. A paired task/timing/error scorecard accompanies the evidence;
feature count is not treated as proof of better usability. No production or
scientific gate is promoted by these representative controls.

### Desktop reliability and full-pipeline validation — 14 December 2026

[Decision 0055](decisions/0055-desktop-reliability-qualification.md) implements
document-scoped file ownership, moved/external-change conflict detection,
atomic-save interruption and metadata recovery protections. The packaged corpus
covers the tutorial, Elmia Hall, Laboratori and a generated room through fresh
preparation/TetGen/SPPS, nonzero actual responses and complete save/reopen.
Native tests cover startup, picking, navigation routing, close guards, large
saves, results, window recovery and forced host loss during a real run.
The [qualification record](gates/desktop-qualification-20261214.json) retains
performance observations and pending physical, clean-machine, other-platform,
signing, accessibility and scientific lanes. The existing accepted frontend,
features and task dependencies are preserved. No production gate is promoted.

### Polygon-aware SPPS sampling — 15 December 2026

[Decision 0056](decisions/0056-polygon-receiver-sampling-v1.md) connects actual
polygon-cell crossing/area measurement through native SPPS, typed physical-cell
results, inspection, comparisons, exports and `.isimpa`. New receivers use v1;
existing definitions/captures retain their estimator until an explicit upgrade.
Classical theory keeps its own sampling meaning. Unsupported coplanar pressure
sources are rejected before calculation. The real Laboratori test required a
precision correction: frozen float64 geometry reconstructs drawing slivers
without changing the native measurements.

The [evidence](gates/polygon-sampling-20261215.json) records analytical and native
controls, regression/UI tests and the complete two-scenario Laboratori save/reopen.
All 46 domains, 695 entity identities and historical/new runs remain present;
point/total response bytes stay unchanged. These bounded controls do not establish
whole-theatre cell convergence or promote A06/A07, all platforms or the wider
scientific programme.

### Coherent direct point fields — 15 December 2026

The approved implementation phase has four linked milestones: source processing,
single-source calibration, multiple-source coherence, and Results/persistence.
[Decision 0057](decisions/0057-coherent-direct-point-field.md) fixes the bounded
point-radiator model, reuse/adoption decision, discrete-frequency/RMS conventions,
reference phase, obstruction mode, sample support, comparison and replay rules.
[Acceptance controls](acceptance/coherent-direct-point-v1.md) cover the numerical,
lifecycle, UI and demonstration requirements.

The shared native path now supports explicit ideal point radiators and calibrated
complex omnidirectional CSV responses; gain, polarity, delay and named signal
inputs; complex pressure summation within inputs and mean squares between them.
SPPS retains its energy model and receives channel gain/delay. Original source
assets remain retained; unknown manufacturer phase is never inferred.

`coherent-direct-point-v1` produces direct SPL and input phase maps, point values,
and per-input/per-source complex transfers through the existing immutable job,
buffer and Results services. It needs no closed room or TetGen mesh. Frequencies
are discrete tones, without band edges or broadband averaging. Phase is masked
near numerical nulls; pressure components remain retained. Mapping samples are
explicit interior points, separate from polygon drawing triangles/areas.

Results retain compatible transfer overlays, wrapped/unwrapped phase, manual
magnitude limits, typed map/value comparisons and circular phase differences.
Scenario-owned inspection definitions, frequency markers, raw channels and
provenance survive `.isimpa`; CSV/SVG and self-contained printable reports expose
the retained basis. The method complements the existing SPPS workflow.

The [dated evidence register](gates/coherent-direct-20261216.json) records the scoped implementation checks and the
separate ideal-pair/Laboratori demonstrations. Laboratori's illustrative source
substitution must remain labelled; it is not a manufacturer-calibrated EASE
comparison. This phase does not close general source/directivity/DSP/array work,
reflection/hybrid, cabinet near-field, diffraction, wave or broader platform and
scientific gates. S02/S03/S04/S05 umbrella states retain those prerequisites.

### Independent free-software direct-field comparison — 16 December 2026

[Decision 0058](decisions/0058-free-software-direct-reference.md) records the
user-authorized free-software validation phase. The
[frozen profile](acceptance/free-reference-direct-v1.md) and
[evidence register](gates/free-reference-direct-20261216.json) compare the real
Pyroomacoustics 0.11 Room/RIR/simulation pipeline and the unmodified
Acoustic-Toolbox 0.2.2 ISO standards module against the production direct kernel
and checksum-verified native captures. No production solver or app dependency
was changed.

All 21 matched cases, four sample-rate controls and 450 atmospheric checks pass
the retained tolerances after explicitly matching the reference's postprocessing
and refining its sampled RIR. Initial HPF/default-resolution mismatches remain
available; no output normalization, receiver peak alignment or tolerance change
was used to hide them. The case set includes over one million per-source complex
sample/frequency comparisons, source calibration/reference-travel controls,
coherent/independent grouping, delay/polarity, finite-door and non-convex
visibility, retained mapping points and the ideal-model Laboratori captures.

This is bounded agreement for direct point propagation. The Laboratori pass
does not validate the full theatre visibility model, reflected SPPS responses,
manufacturer source behavior, diffraction, room modes or physical-room accuracy.
Those scientific and platform prerequisites remain open.
