**I’ve written a complete Codex execution brief with 40 tasks, an internal alpha, six cumulative betas, explicit branch dependencies, and release gates.** The dependency graph is checked for cycles, and every task leads to the final release-readiness gate.

**Give Codex this file:** [I-Simpa-1.4-Codex-Execution-Plan.md](https://chatgpt.com/library?file_id=libfile_fde3_f-eb2148d1162081918f322e2307cee416_74135bbf40a481918ea92e9bcb217029&account_id=personal)

The file contains the detailed implementation requirements, ownership rules, acceptance tests, compatibility policies, source references, and instructions for resuming work across sessions. The execution structure is below.

# 1. The mandate for Codex

Implement a complete redesign of I-Simpa’s user experience around four workspaces:

| Workspace | Purpose |
|---|---|
| **Model** | Prepare geometry, materials, sources, receivers, fitting zones, and other acoustic objects. |
| **Simulate** | Configure methods and outputs, validate inputs, manage calculations, and recover from failures. |
| **Results** | Explore a calculation through linked maps, plots, and numerical tables. |
| **Compare** | Evaluate scenarios, inspect changed inputs, compare compatible results, and produce reports. |

**Everything needed to deliver that experience is modifiable:** UI toolkit, renderer, project model, commands, persistence, import/export, job execution, result processing, and extension integration.

Preserve scientific behavior and existing project meaning. Any change to numerical methods or parameter semantics needs a specific justification and separate validation.

Codex should execute the plan through working increments. It should choose the next unblocked task, implement it, verify it, integrate it, and continue. Routine implementation choices should be resolved from the specification and repository evidence.

The brief identifies the source examined for the plan and requires Codex to inspect its actual checkout before making changes. The public 1.4 preview and application build provide the initial reference point. [GitHub](https://github.com/Universite-Gustave-Eiffel/I-Simpa/releases/tag/v1.4.0_snapshot_14_01_2026?utm_source=chatgpt.com)

# 2. Release order and implementation order are different

This is the most important organizational decision.

**Beta releases are cumulative checkpoints. Development follows dependencies.**

For example, result readers can be improved while the application shell is being built. The job supervisor can be developed before the material editor is complete. Neither needs to wait for the beta in which its functionality becomes fully visible.

| Phase | Checkpoint | User-visible promise |
|---|---|---|
| **0** | Internal foundation alpha | A real project completes the proposed architecture’s open/edit/run/read/save loop. |
| **1** | Beta 1 — Safe workstation | Coherent navigation, shared selection, dependable editing, safe saves, and basic calculation/result access. |
| **2** | Beta 2 — Model preparation | Precise geometry interaction, materials, acoustic objects, focused modeling, and safe reimport. |
| **3** | Beta 3 — Trustworthy simulations | Clear setup, immutable inputs, responsive execution, honest failures, cancellation, and reruns. |
| **4** | Beta 4 — Integrated analysis | Linked maps, plots, tables, supported metrics, and exact numerical export. |
| **5** | Beta 5 — Design decisions | Scenarios, comparisons, parameter studies, reference data, reports, and expert workflows. |
| **6** | Beta 6 — Daily-use qualification | Performance, accessibility, compatibility, guidance, extensions, and supported-platform packaging are qualified. |
| **7** | Release candidate | Stabilized candidate, complete evidence, migration notes, and publication-ready deliverables. |

Every beta must support an ordinary study from opening a project through calculation, result inspection, and safe saving.

Performance, accessibility, and compatibility work begin with the foundation. Beta 6 completes their qualification.

# 3. Phase 0: establish the foundation and choose the architecture

### Tasks

| ID | Task | Dependencies | Owner |
|---|---|---|---|
| **A01** | Audit repository, build, architecture, capabilities, and integration risks | None | Integration |
| **A02** | Specify interactions and concrete visual references for the four workspaces | None | UX |
| **A03** | Establish project, result, extension, numerical, performance, and usability baselines | None | Fixtures/QA |
| **A04** | Define shared application contracts and module ownership | A01, A02, A03 | Integration |
| **A05** | Implement a complete functioning integration prototype | A04 | Integration |
| **A06** | Make and record the toolkit and hosting decision | A05 | Integration |

**A01, A02, and A03 should run in parallel.**

A01 must establish what exists and how it behaves. A02 defines the intended experience. A03 establishes the evidence needed to avoid losing functionality or changing scientific meaning.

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

## Decide the toolkit once

The interaction specification should drive the choice. Evaluate a Qt 6 shell if it offers a demonstrably better route to the intended product. Compare it with the existing application using the same workflow.

The decision must cover renderer hosting, event-loop ownership, input routing, accessibility, platform behavior, and extension implications.

After A06:

- Select one production frontend.
- Archive the rejected prototype.
- Record temporary adapters and their replacement tasks.
- Keep subsequent branches working against the same contracts.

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

The import preview must show units, transformed dimensions, axes, origin, groups, and detected issues. Cancelling it must leave the project unchanged.

Geometry problems must have a description, relevant method, affected objects, and a **Locate** action. Proposed repairs must be reviewable and undoable.

Focused modeling includes room primitives, planar surfaces, partitions, transformations, normal correction, treatment patches, and supported splitting/opening operations.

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

Fitting zones and other acoustic volumes need an explicit editor destination. Include an industrial project containing a fitting zone in the acceptance corpus.

## Reimport

Geometry replacement must show:

- Matched surfaces.
- New surfaces.
- Removed surfaces.
- Split or merged surfaces.
- Ambiguous matches.

Preserve assignments using reliable identities and documented correspondence rules. Ambiguous matches must not silently inherit materials.

## Beta 2 gate

Complete an import-to-model-preparation workflow, then revise and reimport the geometry.

Test unit equivalence, material assignment, receiver creation, fitting-zone editing, treatment patches, ambiguity handling, and undo.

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

**B3-03 can start after A04** using controlled fixture processes. It is complete only when its production path consumes B3-02’s real frozen inputs.

## Setup

Show the method, model/scenario, sources, receivers, bands, environmental conditions, mesh/sampling settings, requested outputs, and relevant assumptions.

Basic and advanced controls must edit the same properties.

Presets must reveal the values they change. Output choices must expose their prerequisites.

Preflight issues must lead directly to the relevant object or setting.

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

**B4-01 can start early**, using historical output fixtures.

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

Provide changed-input summaries, shared-scale maps, synchronized cameras, curve overlays, receiver tables, and supported differences.

Before calculating differences, check quantity, units, weighting, bands, source basis, receiver positions, time conventions, and derivation definitions.

Receiver or surface correspondence must be explicit. Row numbers and display names are insufficient.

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
| **R03** | Stable-readiness handoff | R02 |

These qualification lanes can run concurrently. Fixes return to their module owners and merge serially.

## Qualification must include

- Small, ordinary, and demanding projects.
- Large geometry, receiver arrays, maps, and time series.
- Open/save latency, selection latency, viewport performance, memory, and cleanup.
- Keyboard-only essential workflows.
- Focus behavior, text scaling, density, themes, and locale handling.
- High-DPI and monitor changes.
- Cold installation on supported platforms.
- Old projects, unknown extension data, future unsupported schemas, missing assets, and interrupted saves.
- Relocation, relinking, archiving, and deliberate cleanup.

Each check is **pass, fail, or not run**, with evidence.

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

The full graph is in the file. These are the essential rules:

1. **Stable identities and commands precede production bulk editing, topology changes, reimport, and scenario differences.**
2. **Geometry correspondence precedes automatic material retention after changing geometry.**
3. **Frozen inputs precede production queueing, edit-during-run behavior, and trustworthy reruns.**
4. **Typed result semantics precede production aggregation, metric switching, comparisons, and reporting.**
5. **Spatial correspondence precedes pointwise differences.**
6. **Observed process and output status precede a successful job state.**
7. **One shared selection/query state precedes linked views.**
8. **Tested save/migration behavior precedes writable conversion of existing projects.**

The main convergence points look like this:

```mermaid
flowchart TD
    A["Audit, UX specification, fixtures"] --> B["Shared contracts"]
    B --> C["Prototype and toolkit decision"]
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

Do not require byte-identical stochastic reruns. SPPS’s published documentation specifically describes limitations to random initialization under multithreaded calculation. [i-simpa-wiki.readthedocs.io](https://i-simpa-wiki.readthedocs.io/fr/latest/code_configuration_SPPS.html?utm_source=chatgpt.com)

## Separate compatibility promises

These need individual policies and tests:

- Opening an old project.
- Saving a migrated project.
- Reopening a new project.
- Preserving unknown extension data.
- Reading historical results.
- Refusing or safely opening an unsupported future schema.
- Optionally exporting a subset for an older release.

An unchanged file extension does not establish compatibility.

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

- `docs/redesign/plan.md`
- `docs/redesign/tasks.yaml`
- `docs/redesign/decisions/`
- `docs/redesign/status.md`
- `docs/redesign/gates/`

Before merging, update against the current integration head, resolve conflicts deliberately, and rerun the checks covering the affected behavior.

Merge serially. A branch passing tests against an old base is insufficient evidence for the new combined application.

On resumption, compare the execution record with the actual working tree and commits. Continue from the real state instead of restarting completed work or trusting stale pass flags.

## First execution session

Codex should begin by:

1. Reading repository instructions and preserving unrelated changes.
2. Establishing the actual base and integration branch.
3. Running **A01, A02, and A03 in parallel**.
4. Building and exercising one existing ordinary study.
5. Establishing **A04’s contracts**.
6. Starting **A05**, while independent workers tackle the supervisor, result adapters, or isolated viewport work.
7. Making **A06’s architecture decision**.
8. Continuing into the next dependency-ready implementation tasks.

The supplied file is written as the implementation brief for that process, including the detailed acceptance requirements behind each row.