# A01 — source and integration audit

State: source audit complete; existing build and ordinary-study execution are coordinator-owned and must be appended to the execution record before A01's runtime acceptance is complete.

Examined base: `929a5c8` (`v1.4.0_snapshot_14_01_2026`), integration branch `redesign/1.4`. The initial workspace contained only the user's `original_plan.md`; no repository `AGENTS.md` was found. The attached brief and `original_plan.md` contain the same execution structure; the additional linked Library document is not part of the local source.

All line numbers below refer to the examined upstream base. This audit describes code inspection, not a claim that a graphical or numerical workflow passed.

## Existing architecture and reusable boundaries

| Area | Current implementation | Consequence for the redesign |
| --- | --- | --- |
| Native shell | `src/isimpa/main/i_simpa_main.h:54`: `MainUiFrame : wxFrame`; wxAUI notebooks, docking, scene/core/result trees and property grid are members. | A workspace shell can initially reuse the existing renderer and scientific exporters with relatively little hosting work. Replacing wx requires extracting services rather than wrapping the existing frame. |
| Application orchestration | `src/isimpa/data_manager/projet.h:87`: `ProjectManager`; `projet.cpp:2001` injects concrete wx tree, frame, GL, property, console and AUI pointers; initialization starts Python at `2017`. | This class is the main shared-file collision point. It is not a toolkit-independent domain service and cannot simply be linked into Qt without wx ownership. |
| Model and properties | `src/isimpa/data_manager/element.h`, `element.cpp`; many typed `E_Data_*` property classes and scene/core/report subclasses. `Element` also owns tree identity and UI events. | Preserve existing property names and engine export semantics, but put edits behind a single command boundary. Do not create an independent editable JSON mirror. |
| Scientific and file library | `src/lib_interface/CMakeLists.txt`: `lib_interface` contains geometry, tetra meshes, atmospheric quantities, GABE, RSBIN, particle and directivity readers/writers. | Strongest reusable boundary for new result adapters and engine tools. It has no dependency on the application frame. |
| Solvers | `src/ctr/CMakeLists.txt`: `classicalTheory` 1.0.1; `src/spps/CMakeLists.txt`: `spps` 2.2.1; both link `lib_interface`. TetGen, preprocessing and volumetric mesh repair are separate executables. | Keep engines unchanged for application work. Compare effective exported inputs and archived outputs before introducing numerical changes. |
| Renderer | `src/isimpa/3dengine/OpenGlViewer.h:48`: `wxGLCanvas`; it routes input to `OpenGLApp` and holds `CObjet3D` at `126`. Existing particle, surface-receiver and point-intensity animators are wired in `projet.cpp:1956`. | Hosting includes event routing, GL context ownership, selection callbacks, animation timers and object lifetime; a Qt decision needs real evidence for all of these. |
| Result UI | `src/isimpa/data_manager/tree_rapport/e_report_gabe*.cpp`, `IHM/GabeDataGrid.cpp`, `3dengine/Core/Recepteurs_surfacique.cpp`, `simpleGraph*`. | Existing tables, plots and map readers provide fixtures and behavior references, but there is no common typed result-query controller. |

## Critical integrity findings

1. **Nonzero solver exits are accepted.** `src/isimpa/manager/processManager.cpp:172` uses `wxExecute(..., wxEXEC_SYNC, ...)`; this returns the exit code. Lines `173–178` reject only negative values and accept positive failure codes. A new supervisor must distinguish launch failure, nonzero exit, cancellation and valid outputs. The current function's `processId` name obscures that it is an exit code.
2. **A meshing failure is reported and then returned as success.** `src/isimpa/data_manager/projet_maillage.cpp:233` captures `uiRunExe`, and `280–282` log failure but unconditionally `return true`. Therefore `projet.cpp:751` cannot reliably stop a failed mesh. The successful path at `246` also ignores the mesh-loading result. Require process success and valid mesh files before continuing.
3. **The solver result is discarded.** `src/isimpa/data_manager/projet.cpp:811` assigns `bool result`, then settings are copied and results refreshed at `820–843` without checking it. Output-directory existence or result-tree discovery cannot establish run success.
4. **Current run context is mutable and global.** `projet.cpp:726–727` sets `ApplicationConfiguration::GLOBAL_VAR.workingFolderPath`; preparation and meshing consume the live `sceneMesh` (`projet_maillage.cpp:206`, `246`). A dated output directory is not isolation. Keep one active job until each run owns all preparation, mesh and asset context.
5. **Saved XML IDs are recreated on load.** `src/isimpa/data_manager/element.cpp:134` always calls `SetXmlId`; `143–144` remove and replace saved `wxid`; `231–233` use a process counter. These identifiers cannot serve as persistent project/run/entity identity. Migration must add persistent identity separately and retain a deterministic correspondence to legacy local IDs.
6. **Save state is cleared before archive success.** `projet.cpp:2594–2605` changes `urlsave` and clears the dirty title before `ZipFolder`. `ZipFolder:2312–2338` writes the destination directly and returns true without checking stream close. Existing archives use `UpdateZip` (`2305–2306`). A replacement save must stage, close, verify and atomically replace before marking the model saved.
7. **Unknown extension preservation is not assured.** `Element` creates known property and Python-extension nodes in `element.cpp:169–209`. `SaveChildren:723–750` deletes XML children with `wxid` that have no in-memory child. Preserve unrecognized subtrees and assets losslessly; test with an unavailable extension and future schema.
8. **Geometry correspondence is heuristic and silently chooses a winner.** `projet.cpp:2991–3015` records old triangles/groups; `3073–3102` queries by new face center, picks the nearest non-pointer group, and assigns it. No ambiguous, split or merged state is presented. This is useful matching evidence, not a safe automatic reimport contract.

These are application integration defects; correcting their control flow does not justify changing solver parameters or algorithms.

## Persistence, geometry and material meaning

Projects are ZIP archives with a containing directory. `ProjectManager::Open` (`projet.cpp:2507–2530`) clears the working folder, extracts the archive, loads XML and initializes the view. `UnZipFolder` (`2462–2503`) removes the first path component and writes members; it does not establish a schema/integrity manifest. Loading failure is not propagated by `LoadCurrentProject`, which returns `void` (`1851–1923`). Opening should first stage and validate an archive, then replace the current document only after success. Extraction needs explicit path containment and archive limits.

`UpdateXmlFile` (`projet.cpp:3123–3146`) updates `appversion` and asks core, scene and report roots to serialize. Existing `appversion` is an application version, not an independent format-version contract. Do not infer that a `.proj` extension means backward writable compatibility.

Surface membership lives outside the main XML: `E_Scene_Groupesurfaces_Groupe` reads `facesFile` (`tree_scene/e_scene_groupesurfaces_groupe.cpp:57–58`), creates names from runtime IDs (`80–92`), and loads binary `.finfo` pairs `(face, group)` from the global cache (`119–134`). Materials are assigned through integer `idmat`, resolving through the application material registry (`208–220`). Persistent surface identity must cover these external files and mesh-local indexes, including revisions, rather than only adding IDs to tree nodes.

Undo currently snapshots the whole XML document on a time threshold (`projet_undo_redo.cpp:62–96`) and rebuilds the project for undo/redo (`34–57`). It does not express atomic user intentions, and geometry/group files require separate coverage. Command transactions need prevalidation, before/after values, an intention label, and one logical commit for bulk edits, with the legacy serializer remaining the authority until extraction is complete.

Selection is held in concrete trees and rendered faces: `projet.cpp:1708` queries tree selections; `2820` handles viewport face selection. A single context-qualified selection service should be the authority, with adapters updating trees, tables, viewport and inspector without recursively emitting new selection commands.

## Simulation capabilities and compatibility

`tree_core/e_core_sppscore.h` defines energetic/random methods (`38–42`), receiver radius/transmission (`50–54`), distinct intensity/SPL surface export (`56–64`), frequency/source output controls (`77–85`), and backward property updates (`88–130`). `tree_core/e_core_tccore.h` defines atmospheric absorption, direct/Sabine/Eyring output names and existing engine filenames (`53–98`). These property keys and method assumptions are the starting capability inventory. Presets must list actual changes; neither a simplified setup nor a frontend migration may silently change them.

Sources, point receivers, surface receivers and fitting volumes have separate scene element families. Preserve their distinct engine export semantics. The shipped `src/isimpa/resources/doc/tutorial/tutorial 3/Industrial.proj` is an important fitting-zone corpus candidate; fixture qualification belongs to A03.

## Results and numerical evidence

`src/lib_interface/input_output/gabe/gabe.h` represents typed columns and labels, including float32 numeric storage (`61–67`, `138–195`). It does not provide a complete physical-quantity/band/source/provenance contract. A historical adapter must derive only what surrounding run/configuration evidence supports and mark the rest unknown.

`src/lib_interface/input_output/exportRecepteurSurf/rsbin.h:62–74` distinguishes SPL, gain, RT, EDT, pressure, clarity, definition, center time, strength and STI. It also carries receiver indexes/names, node positions, faces and sparse time records (`81–155`). Preserve raw energy and sparse records; absence is not automatically an invalid metric or a numerical zero. The existing map display converts SPL/gain from energy with its reference (`3dengine/Core/Recepteurs_surfacique.cpp:394–431`); retain that established meaning until separately validated.

Existing CSV export formats floats with `%e` (`IHM/GabeDataGrid.cpp:638–639`), which is not an exact-value export policy for general doubles. New export should use underlying typed samples, sufficient round-trip precision, quoting, units, band and provenance metadata, independent of rendered cell strings.

Existing surface differences check time-step/count and receiver/face counts (`3dengine/tools/recepteursurf_difference.cpp:134–160`), then compare receivers and faces by their positions in arrays (`153–179`). Equal counts do not establish spatial correspondence or quantity/source/band compatibility. Keep this behind explicit legacy behavior until B5-02 provides the full compatibility check.

## Extension lanes

1. **Standalone utilities:** existing scripts consuming `libsimpa`, GABE/RSBIN/mesh data. Preserve binary readers and provide typed, versioned adapters. `src/python_bindings/libsimpa.i` and its `tests/check_retrocompat*.py` form the compatibility seam.
2. **Model/application API:** `src/isimpa/data_manager/python_interface/py_ui_module/Application.cpp:146–153` looks up the single `ProjectManager`; operations directly call save/open/import/events (`198–285`). New editing actions must route through command validation and return persistent IDs. A bridge must disclose unsupported old actions.
3. **Toolkit-dependent extensions:** Python callbacks synthesize wx events and manipulate tree selections (`Application.cpp:232–272`, `482` onward). Embedded extensions and wx controls cannot be promised to work unchanged in a Qt frontend. Audit these separately from standalone Python utilities.

`ProjectManager::Init` invokes project-loading scripts (`projet.cpp:1981–1983`); this affects both migration and immutable runs. New project reads must not automatically execute untrusted archive scripts or let live extension hooks mutate historical evidence.

## Build and platform audit

- The root `CMakeLists.txt` declares minimum CMake 3.10 but unconditionally sets newer policies CMP0177 and CMP0175. `Docs/Building.md` lists old Boost/wx/Python versions and is not a reliable dependency lock.
- Actual dependency setup requests Boost 1.89.0 and downloads a SHA256-pinned archive through CPM (`cmake/SetupBoost.cmake`). The GUI requests wxWidgets 3.3.1, falling back to source (`src/isimpa/CMakeLists.txt:510`, `551–553`). Python/SWIG configuration is unconditional even in solver-oriented root builds (`CMakeLists.txt` and `src/python_bindings/CMakeLists.txt`).
- GUI uses legacy OpenGL/GLU (`src/isimpa/CMakeLists.txt:401–405`, `625`), including deprecated macOS APIs. A Qt shell does not remove this renderer dependency by itself.
- Existing macOS CI configures Xcode, builds and produces a DMG (`.github/workflows/sub_buildMacOS.yml:38–54`), but does not run CTest or a cold-install/user workflow. Windows CI likewise builds/packages (`sub_buildWindows.yml:108–124`). Packaging history is not proof of current platform qualification.
- Existing CTest targets include `lib_interface`, `io_lib_interface`, SPPS core tests and Python model/mesh/GABE/RSBIN compatibility tests. Coordinator must run relevant targets and record exact commands, failure logs and environment; this worker has only inspected their definitions.
- The local host is Intel macOS with CMake/Ninja/Clang, Python and Qt 6 available. The presence of tools is not a build result. Network, SDK and dependency availability remain practical build constraints.

## Recommended contracts and integration order

1. Preserve a single authoritative project document and original imported archive; add document/scenario/run identity and persistent entity mapping before bulk editing.
2. Introduce command and selection interfaces independent of view widgets; wrap existing exporters rather than rewrite scientific mappings.
3. Stage safe save/recovery with unknown-data preservation and semantic reopen comparison before writing migrated projects.
4. Freeze configuration, model, face assignments, mesh prerequisites, assets and executable/runtime integrity in a run-owned directory. Capture actual exported inputs as evidence. Restrict execution to one active run initially.
5. Use observed process state and an expected-output validator. Record failure/cancel/interrupted states, stdout/stderr, input/output hashes and missing files. Do not show success on directory discovery.
6. Introduce typed historical/new result adapters and one generation-token query controller before linking views or exposing comparisons.
7. Compare wx and Qt using the same real open/select/assign/undo/run/read/save/reopen workflow. A06 should explicitly resolve event loops, GL hosting, input, accessible widgets, DPI, menus, extensions and packaging; this audit does not make that decision in advance.

Coordinator-owned files remain root/application CMake, application bootstrap/frame, `ProjectManager`, `Element`, global registration and all shared project/run/result schemas. Feature modules should depend on the contracts and avoid parallel modifications to those shared files.

## Validation and remaining A01 acceptance

Completed: source read of the files cited above; source and dependency inventory; critical integration risk review. Read commands used `rg --files`, `rg -n`, `nl -ba`, `sed` and `git show HEAD:<path>` against the pinned base. No application or numerical result is marked pass by this audit.

Remaining: coordinator's existing build; one existing ordinary study; runtime behavior observation; append build/version/log evidence; reconcile the audit with A02 interaction requirements and A03 fixture baselines in A04. Graphical, platform and human usability checks must remain `not run` until actually exercised.
