# Legacy workflow preservation

The [implementation overview](current-status.md) and [acceptance index](acceptance/README.md) identify current native coverage and the remaining acceptance inventory. The dated reconciliation and initial discovery table below retain their recorded scope.

Updated 2026-11-29. Baseline: the actual 1.4 preview checkout identified in
[audit.md](audit.md), with historical projects in [baselines.md](baselines.md).

**Requirement:** a supported workflow available in the old UI must remain
achievable in the replacement, with its scientific meaning and user data
preserved. Menu locations and interaction details may change. Removing a
capability requires an explicit product decision; absence from a prototype is
not such a decision. Known unsafe behavior is corrected and documented rather
than reproduced as a compatibility requirement.

The React/Three.js workbench includes the reviewed browser design and a bounded
native Python/SPPS adapter. Current native runs, input editing and `.isimpa`
round trips are real; they do not establish full legacy/UI/scientific/platform
parity. The reconciliation below separates working subsets, retained data and
unconnected operations. No full parity, design-readiness pass or beta
qualification is claimed.

## Historical reconciliation — 2026-12-03

Use the [current feature-preservation review](reviews/2026-12-03-feature-preservation.md)
and its [35-family native/HTML ledger](reviews/2026-12-03-feature-preservation.json).
It supersedes the older coverage descriptions below, retains all capabilities
as requirements, and separates working native subsets from preserved-but-unbound
fields/results. The source inventory records individual menu/property declarations;
required checks are not claimed as executed acceptance. No removal is approved.

The table below is historical discovery evidence from 2026-11-29, not a current
statement that all native readers, meshing, jobs or save/reopen are missing.

## Initial browser coverage inventory — 2026-11-29

This initial inventory groups 35 capabilities, grounded in the checked-in
manual and source. It is not a completed command-by-command audit. Expand each
group into individual actions, property families, formats and acceptance cases.

Status in this initial table describes **the browser prototype on 29 November 2026**:

- **Interaction:** available with fixture data; production qualification pending.
- **Partial:** only the specifically named part is available.
- **Demo:** scripted or synthetic stand-in, not the real operation.
- **Missing:** no usable web implementation of this workflow.

Every row remains unqualified for production. Keep native baseline evidence,
web interaction checks and production acceptance results separate.

| ID | Legacy workflow and evidence | Web coverage now | Required proof in the replacement / plan ownership |
| --- | --- | --- | --- |
| P01 | Empty project and rectangular room: [File](../menu_file.rst) | Interaction: New blank/dimensioned project, protected rectangular-room creation, theatre and two-room examples; production native bindings pending | New blank project and dimensioned room, then prepare/run/save without mandatory objectives or wizard. B2-05, B2-06. |
| P02 | Native Open, Save, Save As, Save Copy, recent projects: [File](../menu_file.rst) | Partial: reviewed native archive projection; complete portable Workbench Save/Open/Save As/Recent and local recovery; edited stock-format writing pending | Old archives open, original preserved, edited copy saves/reopens with identity and assignments intact. B1-03, B6-03. |
| P03 | Undo/Redo: [Edit](../menu_edition.rst), [audit](audit.md) | Interaction: edits, bulk paste, transforms, arrays | Atomic commands across affected data; invalid/locked batches never partially apply; dirty/save state agrees. B1-01, B1-03. |
| P04 | 3DS, ASCII/binary PLY, POLY, STL import; scale, groups, repair, approximation: [File](../menu_file.rst), [options](../import_options.rst) | Partial: actual ASCII DXF surface/block/units preview; legacy 3DS/PLY/POLY/STL routes remain missing | Fixtures for formats/options, units/dimensions/normals/groups, cancellation and failed import preservation. Direct DXF is an additional fork requirement, not claimed as legacy support. B2-02. |
| P05 | PLY, MAT.PLY, POLY, MESH, NFF, BIN, ASC scene export: [File](../menu_file.rst) | Missing | Per-format geometry and supported group/coordinate round trips, with explicit limitations. B2-02, B2-06. |
| P06 | Replace scene retaining acoustic work: [options](../import_options.rst), [audit](audit.md) | Browser interaction: reviewed DXF identities/geometry fallback, changed/new/removed/ambiguous faces, explicit parent lineage, locked/stale/cancel/Undo safety and protected old runs; qualified exporter/production path pending | [Decision 0001](decisions/0001-cad-roundtrip-and-geometry-updates.md) CAD-01–14 and DXF-01–06: new panels, tilted ceiling, ambiguous/split/merge matches, rollback and historic evidence. B2-05, B2-06; production run/report integration B3/B5. |
| P07 | Selection, grouping, hierarchy and tree actions: [Scene](../tab_scene.rst), [main frame](../../src/isimpa/main/i_simpa_main.cpp) | Partial: shared selection, spatial tree, search, worksheet, saved selections; full hierarchy editor absent | Inventory every context action, group vs face scope, mixed selection, drag/drop and keyboard route. B1-01, B2-01, B2-04. |
| P08 | Camera/first-person, inside/outside faces, original/material colors, line modes, mesh and XYZ grids: [View](../menu_view.rst) | Partial: pan/orbit/zoom, printed cube, true perspective/orthographic projection, Home, X-ray/shaded/wireframe, split view, basic grid; named cameras/sections/clipping remain missing | Account for every old view mode. Complete named cameras/sections/clipping; qualify interior picking and input devices. B2-01. |
| P09 | 3D view export and custom resolution: [View](../menu_view.rst) | Partial: canvas PNG capture | Required formats/resolutions and legends exported with complete intended view/context. B5-03. |
| P10 | Surface group membership and inverse normals: [Scene](../tab_scene.rst) | Partial: groups/layer edits plus selected-face normal arrows and reviewed reversal; topology repair and full membership remain incomplete | Create/reorganize groups, preserve face membership, inspect/correct normals and undo. B2-02, B2-05. |
| P11 | Material assignment to groups/faces: [Scene](../tab_scene.rst) | Interaction: illustrative materials, uses and undo | Bindings reach engine surfaces after save/reopen and geometry updates. B2-03, B2-05. |
| P12 | Reference/user materials, copy/create, CATT/Odeon import; absorption, scattering/law, transmission and physical/reference data: [Scene](../tab_scene.rst), [overview](../I_Simpa_overview.rst) | Partial: EASE project absorption references, illustrative glazing and editable Custom material spectra/metadata, search, usage and project snapshots; native bands/imports pending | Complete editable schema/library operations with exact bands/units and engine exports; no dropped fields. B2-03. |
| P13 | Source power and receiver background spectra libraries: [Scene](../tab_scene.rst) | Partial: 27-band source power editor, reference/Project Custom shapes, sparse CSV import, trim/attenuation and room/Space/receiver noise; full native database operations remain pending | Create/copy/import/assign spectra; verify per-band/global level and attenuation semantics. B2-03, B2-04. |
| P14 | Source/group creation, line generation, transforms, orientation and activation: [Scene](../tab_scene.rst), [manipulation](../manipulate_sources_receivers.rst) | Interaction: source drafts, point/line creation, viewport/numeric placement, move/rotate/copy, activation and group labels; full hierarchy/native generation qualification pending | All generation/group actions and exact engine coordinate conventions. B2-04. |
| P15 | Source directivity models/balloons, delay, attenuation and power: [Scene](../tab_scene.rst) | Partial: point/receiver aiming, 27-band power, trim, attenuation, delay, theoretical categories and XHN data; GLL/SPK files retained with explicit native-reader requirement; engine/calibration qualification pending | Supported balloons and spectral/directional/time parameters survive export/reopen. An aim cone is not directivity support. B2-04, B3-01. |
| P16 | Point receivers/groups, arrays, transforms and orientation: [Scene](../tab_scene.rst), [manipulation](../manipulate_sources_receivers.rst) | Partial: fixture receivers, arrays, transforms, coordinate editing | Inventory all generation/orientation/group actions and engine inclusion; verify atomic undo. B2-04. |
| P17 | Receiver directivity, background noise and linked source orientation: [Scene](../tab_scene.rst) | Partial: noise inheritance/override; directivity and dynamic links missing | Preserve receiver properties and dynamic links; disclose broken references. B2-04. |
| P18 | Scene-bound and planar/grid surface receivers: [Scene](../tab_scene.rst) | Partial: 66 EASE audience patches, finite plan creation and sampling editor; full native scene-face bindings/export pending | Create both types, edit bindings/plane/resolution, mesh and inspect real surface outputs. B2-04, B3-01, B4-01. |
| P19 | Cuboid/scene-bound fitting zones, alpha/lambda, diffusion laws: [Scene](../tab_scene.rst) | Partial: basic position/dimensions/activation for loaded prototype volumes; no fitting-zone creation or complete property editor | Both zone types, band properties and active flags export correctly; industrial corpus retains both zones. B2-04, B3-01. |
| P20 | Volumes from faces, auto-detection, inside point, properties, fitting conversion: [Scene](../tab_scene.rst) | Partial: planar boundary detection, volume and named Spaces; native/manual volume operations pending | Volumes remain distinct from fitting zones; industrial corpus proves conversions and preservation. B2-04, B2-05. |
| P21 | Environment, atmosphere and propagation conditions: [Scene](../tab_scene.rst) | Partial: shared temperature/humidity/pressure fields and stored noise inputs | Inventory pressure, atmospheric absorption, meteorological/ground values and method applicability. B2-04, B3-01. |
| P22 | TCR/SPPS advanced settings and outputs: [TCR](../code_configuration_TCR.rst), [SPPS](../code_configuration_SPPS.rst) | Partial setup form; no effective engine configuration | Every supported parameter has a reachable editor and exact engine mapping; external calculation modules accounted for. B3-01, B3-02. |
| P23 | Full octave/third-octave selection: [bands](../code_configuration_frequency_bands.rst) | Interaction: all 27 native third-octave bands, explicit sparse data and selected interpolation; native export qualification pending | All supported bands and selection actions preserved through save/export/query. B3-01. |
| P24 | TetGen topology, correction, quality, constraints and user parameters: [meshing](../code_configuration_meshing.rst), [toolbar](../toolbar_meshing.rst) | Missing | Good/bad geometries, locate diagnostics, debug vs actual mesh and constraints; mesh failure stops execution. B2-02, B3-01, B3-03. |
| P25 | Run, progress/logs, interruption, job list: [run](../code_configuration_run.rst), [jobs](../code_configuration_job.rst) | Demo: cancellable timer, fixture input snapshot | Real processes, frozen inputs, prerequisites, queue, exit/output checks and rerun; failures never appear successful. B3-02, B3-03, B3-04. |
| P26 | Result files/folders, refresh, rename, external access and archived configurations: [Results](../tab_results.rst) | Partial: per-project frozen synthetic run catalog persists in Workbench files/local recovery; native archived files are protected originals, not interpreted web datasets | Old/new run discovery and file management; historical geometry/inputs accessible after edits, preserved from overwrite. B3-04, B4-01. |
| P27 | RECP, GAP, GABE, CSBIN, RPI, PBIN and native actions: [Results](../tab_results.rst) | Missing native web readers | Fixtures/operations per format and version, typed/sparse/missing/nonfinite samples and provenance. B4-01, B6-03. |
| P28 | Tables, selected-cell charts, curve editing/copy and numerical export: [charts](../create_charts.rst), [audit](audit.md) | Demo: linked point/mapping datasets, plots, tables and filtered CSV | Underlying values/precision agree across views/export, with units/bands/context; inventory chart operations. B4-02, B4-03. |
| P29 | Acoustic metrics and decay post-processing: [source](../../src/isimpa/data_manager/projet_calculation.cpp) | Partial: real statistical Sabine/Eyring previews; receiver total/direct SPL and T20 remain synthetic | Qualify SPL/dBA, Schroeder, EDT, configurable RT, clarity/definition windows, Ts, ST, LF/LFC/LG, G and STI, including prerequisites/conventions/validity. B4-01, B4-03. |
| P30 | Surface maps/contours/legends/scales and surface/particle/intensity time animations: [SPPS](../code_configuration_SPPS.rst), [View](../menu_view.rst) | Partial: mapping-sample display and synthetic point energy echograms; native surface/time/particle readers missing | Correct sampled domains and supported time/display modes; raw/interpolated values distinguished; scale/context preserved in exports. B4-02, B4-03, B5-03. |
| P31 | Surface-result differences: [audit](audit.md) | Demo: real editable scenario contexts and point/clipped-map comparisons with conservative project/approach/identity/position/footprint guards | Supported comparison tasks with physical/spatial compatibility, changed inputs and reproducible export. Counts alone never establish correspondence. B5-01, B5-02. |
| P32 | Python console, startup hooks, API, user tools/menus/elements, libsimpa, external codes: [audit extension lanes](audit.md) | Missing; compatibility unverified | Separate tests for standalone utilities, model/API and toolkit-dependent extensions, with migration/bridge per supported integration. B5-05, B6-03. |
| P33 | Docking, floating 3D, multiple screens, reset layout: [Windows](../menu_windows.rst) | Partial: shared floating/resizable browser panels and independent browser windows; production desktop qualification pending | Ordinary laptop/multiple-screen work, focus and layout recovery. B1-02, B6-02. |
| P34 | Render preferences, language, app data, help, console export/clear: [File](../menu_file.rst), [Windows](../menu_windows.rst), [Help](../menu_help.rst) | Partial: Controls help and limited display/layout settings | Inventory settings/help/console actions, project/application scope and language/platform behavior. B1-04, B6-02, B6-04. |
| P35 | Project archives with results/assets: [File](../menu_file.rst), [audit](audit.md) | Partial: complete Workbench ZIP contains scenarios, captured synthetic runs and original assets/unknown JSON; full native archives/unknown XML retained byte for byte; native edited writing and production compatibility pending | Unknown extension data/assets preserved, relocation/missing data/interrupted saves tested; historic evidence intact. B1-03, B3-04, B6-03. |

## Complete the inventory before claiming coverage

For A01/A02/A03/A07, enumerate every main menu, toolbar, scene/calculation/result
tree context action, property editor and keyboard command in the reference build.
Include dynamically registered Python tools and calculation modules. Manuals
are discovery evidence; actual reference-build behavior resolves stale docs.
Record disabled actions and their prerequisites too.

Each child entry needs: legacy entry point and version/source, user task,
data/parameter semantics, new entry point, coverage status, fixture, expected
outcome and acceptance evidence. Format/metric variants need separate cases.
An internal API without a reachable user action does not establish UI parity.

Use **pass, fail, blocked or not run** for qualification, separate from coverage.
No unreviewed missing capability can disappear at release. An obsolete or unsafe
action needs a recorded decision and supported replacement workflow. Start the
audit during design and maintain it through R01, rather than waiting for R01.

## Immediate user testing

Use the [local beta walkthrough](acceptance/local-beta-20261217.md) and
[full acceptance protocol](acceptance/human-acceptance.md).
Prioritize physical trackpad navigation, cube predictability, group/face
selection, worksheet stability, materials, batch edits/undo and finding results.
Record time, failed attempts, accidental edits and assistance, with device/browser
and explicit tests not run. These observations establish interaction problems,
not native/scientific/extension compatibility.

## Historical implementation sequence — 2026-11-29

1. **Test and complete the design (A02/A03/A07).** Expand this inventory to
   concrete actions and place the missing workflows in the existing workspaces:
   blank/simple-room creation, native files and CAD/DXF import/update, editable
   materials/spectra, point/surface receivers, volumes/fitting zones, advanced
   setup and real-result operations. Cover empty/error/recovery states. Resolve
   user findings and satisfy [design readiness](gates/design-readiness.md).
   Keep one interface, with no competing layouts/control presets or study wizard.
2. **Prove one real ordinary study after A07 (A05/A06).** Open a copy of tutorial
   1, select faces, assign a material, undo/redo, export the edited state to an
   existing engine, run it, inspect actual receiver data, save and reopen. Prove
   the edit reaches engine inputs rather than replaying archived output. Evaluate
   the production toolkit against this workflow; the web prototype does not
   silently settle that decision. Existing native work remains provisional.
3. **Expand through the inventory under the existing beta tasks.** Use tutorial
   2 for hall/receiver workflows, industrial projects for zones/volumes, archived
   outputs for format/metric cases and representative extensions for all three
   compatibility lanes. Include the accepted CAD and DXF revision checks.
4. **Prove scientific/data equivalence.** Compare effective inputs and typed
   outputs against the reference. Deterministic checks use exact or justified
   tolerances; stochastic checks use method-specific/statistical criteria.
   Missing metrics remain unavailable. Test migration, save/reopen/relocation
   and historic results independently from live project edits.
5. **Prove the experience improved.** Repeat equivalent engineering tasks in
   old and new UIs on normal input devices. Compare completion, time, errors,
   recovery and help required. Agree task acceptance from the measured baseline
   before comparative scoring. Appearance and fewer clicks alone are insufficient.

No beta/release passes while its required capability cases or applicable
scientific, compatibility, usability and platform gates remain unresolved.

The planned EASE EP-01–32 calculation register is maintained separately in
[ease-calculation-coverage.md](ease-calculation-coverage.md). It does not replace
this native-I-Simpa inventory or turn browser demonstrations into qualified
calculations. See Decision 0010 and S15 for independent profile/evidence work.

The [2026-11-29 full UI review](reviews/2026-11-29-full-ui-review.md) and
[readiness matrix](reviews/full-ui-readiness.json) locate every family in the
three-workspace design, record corrected defects and identify missing design.
Coverage descriptions above remain separate from production qualification.

Decision 0013 and [project-lifecycle.md](project-lifecycle.md) supersede the
previous input-only JSON/session-only-history boundary for the browser adapter.
The native compatibility gates remain independently not run; protected original
bytes and a projected editor do not qualify native edited writeback or engines.
