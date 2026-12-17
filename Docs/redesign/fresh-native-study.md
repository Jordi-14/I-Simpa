# Historical fresh native study — 1 December 2026

Current setup uses the canonical in-repository frontend and locked environment. Start with the [build recipe](reproducible-build.md) and [authoring guide](native-authoring.md). The dated studies below retain their original numerical observations.

Date: 2026-12-01. Decision [0027](decisions/0027-fresh-native-study.md).

## Historical launch and workflow

Start from the repository root:

```sh
python3 scripts/fetch_native_examples.py
python3 scripts/run_native_web.py
```

Open **http://127.0.0.1:4188/?native=1**. The frontend is the same React/Three.js
bundle built in the sibling `web-prototype-v2` directory with `npm run build`.
Native SPPS/TetGen builds already exist on this workstation. `--engine`,
`--mesher`, `--frontend`, `--storage` and `--port` select explicit host resources.
No Qt application rebuild is needed for ordinary frontend changes.

The UI follows the approved HTML workbench hierarchy. Project structure selects
objects; Properties edits their acoustic inputs; Edit selection shows the current
selection and supports coordinate/power edits. Panels share the existing float and
separate-window controls. The native workflow binds the features below, not every
prototype-only command. The source project and original archive remain protected.

1. Open Teaching room or Elmia Hall from the native opening screen, or a local
   `.proj` from File → Open native project.
2. Select a face group. Assign a material or choose Edit material. Copy a library
   definition to the project before editing coefficients. Apply changes; Undo/Redo
   acts on the native document. Select a source/receiver to edit its real settings
   and coordinates. Apply changes before switching objects/projects.
3. Calculate → select bands and settings. Random/Energetic, extinction, receiver
   radius and surface SPL/intensity are explicit. Run generates a fresh mesh from
   current input; it never falls back to a historical mesh on failure.
4. Results → select captured run, point receivers or mapping surfaces, receiver and
   one band. Inspect energy and Schroeder curves, guarded parameters, spectra/raw
   values, or Plan/XY and 3D maps. Result details exposes warnings and fitting ranges.
5. Save a separate native copy and reopen it. Original library definitions,
   input identities, current edits and real run files are retained. Captured runs
   do not change when live inputs change.

## Evidence from real studies

The public sources remain pinned in
[native-reference-projects.json](research/native-reference-projects.json).

| Study | Fresh native preparation and output |
| --- | --- |
| Teaching room | 180 m³; 2,157 new tetrahedra; 1,137 floor receiver triangles after the stored 0.1 m² receiver-area constraint. Two real point responses and one surface map. |
| Elmia Hall | 125,009 new tetrahedra from the current 7,860-triangle scene. Six point responses and two audience-plane maps (1,702 and 1,156 triangles). |

The Elmia input's current mesh volume is approximately **10,389.10 m³**. This is
the downloaded project geometry, not an assertion that it matches the tutorial's
separate 9,624 m³ remeshing example or the measurement reference exactly. Geometry,
source selection, material definitions and convergence must be reconciled before
a measured Round Robin comparison.

The browser study edited ceiling absorption at 1 kHz to 0.45, source Lw to 86 dB,
source X to 3.2 m and receiver X to 1.2 m. An Energetic run used a 1.5-second
window, 5 ms bins, threshold n=6 and a 0.25 m receiver radius. These edits, native
mode/settings and all actual result files survived reopening in a new service.
The exact browser CSV matched the freshly decoded .recp values.

A separate 100,000-particles/source, 2-second Elmia run checked the numerical
incidence fix. Its native map values were finite; the portable triangle-writer
fix was subsequently checked on both scene and plane receivers. These are sample
integration runs, not a completed particle-count convergence study or measured
agreement claim.

## Checks and reproducibility

- `tests/workbench/test_fresh_study.py`: 3 checks, including library copy/edit/
  Undo/save, current source/receiver export, and a real fresh-mesh run after all
  historical report members have been removed. The direct-field SPL is checked
  against the analytical spherical-spreading result; native floor triangles are
  nondegenerate and their total area is 60 m².
- `tests/workbench/test_acoustic_analysis.py`: 6 analytical/quality checks, including
  known exponential RT/clarity, delayed onset, missing samples, sparse Random tails,
  truncated windows and the correct SPL integration scale.
- Native service: 8 checks. Wire: 18 Python and 14 generated TypeScript checks.
- Existing model/execution regressions: 32 and 20 checks. Native SPPS: 3 tests,
  including normal/grazing incidence robustness.
- `web-prototype-v2/qa/fresh-workflow-browser.mjs`: 17 actual browser checks and
  7 screenshots, covering real input edits, interpolation/Undo, both projects'
  new SPPS runs, curves/parameters/CSV, native 3D maps, detachable details and
  save/reopen. No synthetic data hooks are used.
- `python3 scripts/check_fresh_study_copy.py`: 7 independent fresh-service reopen
  checks against the browser downloads. Evidence is in
  `build/native-web/fresh-study-copy-evidence.json`.
- Native layout follow-up: `qa/native-workbench-layout-results.json` in the sibling
  frontend. Shared report/reflection contract regressions remain separately scoped.

The [evidence gate](gates/fresh-native-study.json) pins current code and artifacts.
The browser scripts use an isolated Chrome CDP endpoint selected by
`ISIMPA_QA_CDP_PORT`; Node 20 requires `--experimental-websocket`. They expect their
own fresh local service storage. Preserve actual users' open projects before
restarting the service.

## Boundaries

Native nominal bands retain their decoded meaning; no EN band qualification is
invented. Pa² response bins are not signed pressure/audio or individual reflection
routes, so native Haas/path filtering remains unavailable. Fit-quality heuristics
do not establish measurement conformance. Active fitting zones, specialized acoustic
volumes, balloons and arbitrary mesher arguments still fail with explicit reasons.
Native creation/import/geometry-update parity and complete draft/recovery/lifecycle
behavior remain tracked work. Fresh meshing has a bounded synchronous preparation
step; the engine queue/cancellation operates after it. Stock legacy-GUI roundtrip,
representative-user and four-platform acceptance remain open.

The user's four earlier runs were copied unchanged to the workspace's
`Native workflow review/User runs before fresh preparation.proj`. Their point
responses remain available. Historical maps with degenerate LP64 triangle exports
retain their original files and receive an explicit unavailable reason, rather
than a fabricated repaired drawing.

Definitions and implementation references:
[I-Simpa room parameters](https://i-simpa-wiki.readthedocs.io/fr/latest/room_acoustics_parameters.html),
[SPPS configuration](https://i-simpa-wiki.readthedocs.io/fr/latest/code_configuration_SPPS.html),
`src/spps/sppsInitialisation.cpp`, `src/spps/input_output/reportmanager.cpp`,
`src/lib_interface/input_output/baseReportManager.cpp`,
`src/lib_interface/input_output/importExportMaillage/mbin.cpp` and
`src/isimpa/3dengine/Core/Objet3D_maillage.cpp`.


## Live progress and reconnect follow-up

[Decision 0028](decisions/0028-native-calculation-progress.md) adds SPPS-reported
percentage bars, phase labels and durable runner/controller recovery. A detached
local service is used for the current preview so it is independent of the task
terminal. The current long calculation was preserved and reattached. Recovered
files without an observed native exit carry an explicit warning and do not become
a confirmed successful run. Broader lifecycle/platform qualification remains open.
