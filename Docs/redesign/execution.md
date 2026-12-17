# Native execution adapters

Current native runs use `fresh_preparation.prepare_fresh` with current inputs, fresh TetGen and the shared supervisor. The [implementation overview](current-status.md) and [authoring guide](native-authoring.md) describe the active routes. The archived-recipe adapter below retains its supported compatibility boundary.

`src/workbench/isimpa_workbench/execution.py` executes the original native CTR
and SPPS programs. It contains no replacement acoustics solver. The historical archived-recipe path below is retained alongside the fresh
preparation adapter. Each recipe freezes its supported effective inputs and
retains process/output validation.

## Supported preparation boundary

`prepare_run(document, method_id, executable, storage_root, mesher=None)` returns
a `RunSnapshot` and process-stage tuple. Method IDs are `ctr` and `spps`. It reads
the one authoritative `ProjectDocument`, never a second editable model.

A historical recipe is accepted only when its entire vertex list and oriented
triangle list exactly match the current geometry, its mesh settings agree, and
its surface-receiver memberships have explicit `.finfo`/triangle correspondence.
The archived tetrahedral mesh is then frozen into this run. No live temporary
folder, application-wide working directory or previously generated output is
used. The optional `mesher` parameter is reserved for the full preparation
adapter; supplying it does not bypass these checks or start a fake mesh stage.

The adapter binds supported current state into the frozen native input:

- Material assignments are applied to the actual core mesh's face-material
  fields. Other mesh identifiers and topology are retained. Material rows come
  from the document's loaded project/library definitions. Additional static
  library materials use native `bfreq`/`ex=1` serialization; absorption,
  diffusion, transmission bounds and missing-band data are checked. Existing
  recipe definitions must agree at the native float32 boundary before reuse.
- Source/point-receiver coordinates and supported exported scalar properties
  come from the current document. Receiver aiming uses the document's coupled
  command binding. Active-source changes are reflected in the native source
  list. Unsafe or duplicate output labels are rejected.
- Current calculation properties, frequency selection and environmental scalar
  properties use the native export flags and names.
- The legacy interface reloads/normalizes source and receiver spectra from its
  database before exporting. This adapter preserves an archived *effective*
  spectrum only after matching the complete spectral/database configuration,
  object type and unhandled parameters unambiguously. It rejects unsupported
  spectrum changes; it never treats stale displayed `db` cells as fresh native
  engine input. List order and names alone do not establish that correspondence.
- Native source, receiver, surface-receiver and material IDs are mapped to
  persistent application UUIDs in `entity-map.json`, qualified by the frozen
  project/scenario context.

New/replaced geometry, changed meshing, new acoustic objects without a verified
spectral recipe, changed surface/cut receivers, active fitting zones, acoustic
volumes, directional/balloon source assets, and coupled spectrum editing fail
preparation explicitly. These are unfinished production bindings, not supported
beta features. A mesh being present in an archive is insufficient evidence to
ignore changed inputs.

## Captured evidence and runtime

Each unique run directory contains the effective `config.xml`, actual core
geometry and tetrahedral mesh, current and original project XML, active project
assets, the loaded application-library snapshot, identity mappings and a copied
executable. Every captured input has a length and SHA-256. Inputs are made
read-only, and their integrity is checked before each stage and after execution.

`runtime.json` records the operating-system build, architecture, dependency
identities and the child locale. Available native library files are hashed and
checked; macOS libraries resident in its system shared cache are identified with
the OS build. The engine is launched from this run's directory with a run-local
temporary directory and explicit C locale. Capturing runtime identity is not a
claim that this is a portable, self-contained native-runtime package.

`original_engine_status(snapshot)` reports `unchanged`, `changed` or `unavailable`
for the executable from which the frozen copy was made. Changing that original
does not alter the captured executable. Production rerun/storage UX still needs
to present original-input/current-input and changed-runtime choices explicitly.

## Supervisor and observable states

`JobSupervisor` exposes `submit(snapshot, stages)`, `cancel(run_id)`,
`drain_events()`, `state(run_id)`, `wait(run_id, timeout)` and `close()`. The GUI
drains typed `JobEvent` values on its own thread. There are no worker-thread GUI
callbacks, invented percentages or blocking engine waits in the application
event loop. `progress=None` represents indeterminate progress.

One active process is permitted. Different queued calculations own different
frozen inputs, working directories, binaries, temporary directories and outputs.
The worker checks actual process return codes. Meshing/preparation failure stops
dependent stages. Exit zero is followed by output existence and format checks;
old output files cannot satisfy a fresh run. Corrupt GABE/RECP/GAP/RECPS or CSBIN
outputs cannot become successful evidence.

Native stdout and stderr remain under `logs/`; state transitions are persisted
atomically in `job.json` and journaled in `events.jsonl`. `outputs.json` records
integrity for every raw output, including formats the initial workbench cannot
display. An unsupported raw-animation format receiving a hash does not imply its
physical semantics or parser has been qualified.

Cancellation terminates the active POSIX process group, escalates to a kill if
needed, and preserves logs/partial output. Cancelling a queued job prevents its
launch. The same run identity cannot execute twice. A new snapshot is required
for a fresh run. On restart, `JobSupervisor(storage_root)` marks persisted active
states interrupted instead of promoting partial data to success. Native Windows
descendant-process cancellation still requires supported-platform qualification.

## Exact validation and retained run evidence

On 2026-11-27:

```sh
PYTHONPATH=src/workbench python3 -m unittest discover -s tests/workbench -p test_execution.py -v
```

Twenty execution tests passed in 18.334 seconds, including controlled real child
processes and real native engines. They exercise meshing failure, nonzero engine
exit with partial output, missing/empty/corrupt expected outputs, input tampering
before and during execution, stale outputs, cancellation/restart, queued
cancellation, per-run working-directory/input isolation, one active process,
persisted interruption, path escape rejection, material assignment/undo,
source-coordinate freeze/save/reopen, static-library material export and changed
original executable identity. These tests do not certify graphical usability,
all-platform packaging or every native engine configuration.

The real CTR regression freezes tutorial 1 before and after assigning its ceiling
from material 21 (30% absorbing) to material 25 (10% absorbing), undoes the live
edit after freezing, and executes both captured studies. Both parse all 87
required outputs. The tetrahedral mesh stays identical, core material linkage
changes, and the original solver reports an increased reverberation time for
the lower-absorption ceiling. No scientific formula was substituted in the test.

Retained local CTR context:

```text
build/workbench-runs/f262b4d9-19a5-4117-84bb-573b5e11a152/
```

A real SPPS smoke test uses command edits on tutorial 1 to select only 1000 Hz,
1000 particles/source, simulation duration 0.05 s and time step 0.01 s. It checks
actual parsed particle statistics, five-step point-receiver data and a surface
dataset. It makes no claim of byte-identical stochastic reruns.

Retained current SPPS context:

```text
build/workbench-runs/d9757234-f029-45d5-9c82-64baf5db0aa7/
```

That run succeeded with 12 required outputs and 13 hashed raw outputs, including
advanced GAP, source-contribution RECPS and raw RPI animation. The particle
statistics were `[11, 662, 0, 0, 0, 327, 1000]`: atmosphere absorption, material
absorption, fitting absorption, loop loss, mesh loss, remaining and total. Its
1000 Hz surface file contains 934 faces and five time steps. Different stochastic
runs can produce different legitimate values.

The native programs were built under `build/legacy/src/ctr/classicalTheory` and
`build/legacy/src/spps/spps`. Their exact captured bytes and runtime identities
are recorded in each run rather than inferred from those path names.

## Remaining release gates

The full production geometry/mesh/export path, source/material coupled editors,
fitting zones and other acoustic volumes, directional assets, original-input
rerun UX, deliberate storage archive/cleanup, true application-crash recovery,
multi-process concurrency, demanding-project performance and supported-platform
packaging remain open. Controlled process failures and one-active-job isolation
are established; they do not complete B3's whole integration gate. Human and
graphical qualification must retain explicit pass/fail/not-run evidence.
