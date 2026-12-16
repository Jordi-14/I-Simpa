# Decision 0021: Broader calculation workflow and review baseline

Date: 2026-11-30 (Europe/Madrid).
Status: browser implementation for A02 and an A07 reviewable candidate. Executed
checks and the final standalone hash belong to the prototype verification manifest;
this decision does not mark A07 or any native/scientific/platform gate complete.

The user requested the next calculation-workflow block: representative advanced
inputs/results, failures/interruption, logs, retries, response comparison and
reports, followed by review of remaining old-UI workflows and usability gaps.
Retain one **Model | Calculate | Results** shell. Do not add a mandatory objective
wizard, acoustic targets, workflow/quality presets or another primary workspace.

## Calculation records and recovery

The global Calculations panel replaces the single success timer with a serial
browser demo queue and selectable records. Enqueue captures a detached Project
snapshot and versioned output/method request. Subsequent input edits do not alter
that snapshot. Records expose preparation, mesh preparation where the selected
method needs it, execution, output reading and terminal status. A direct-field
request does not invent a room-meshing stage.

Cancellation, failed preparation, missing output and interrupted execution retain
their captured inputs, progress and timestamped log. They do not create a successful
result. On successful generation, the completed record and linked synthetic Run
are adopted together. Generation/adoption failure becomes a failed record rather
than false success. Queue work runs against captured inputs, not the changing
editable scenario.

Terminal records offer **Restart captured inputs** and **Run current inputs**.
Each creates a fresh identity with a retry link; the original record remains.
Captured and current requests are validated separately. Current input changes and
scenario identity are inspectable before choosing. A restart is a complete new
attempt: no resumable native solver checkpoint is claimed.

Calculation journals are retained with the Study, local recovery and portable
Workbench project files. Loading an active or queued record marks it Interrupted;
it never silently restarts or becomes Complete. Archive/restore changes record
visibility. Remove requires a concrete confirmation and retains any linked Run
in Results. Active records cannot be archived or removed. Logs can be downloaded
with calculation identity, captured context, stage and severity.

The **Recovery examples** disclosure queues deliberately scripted preparation,
missing-output or interruption cases from a valid current request. This is an
opt-in design exercise, not an execution-method setting or a real geometry defect.
The ordinary model is preserved. The global **File → Examples & lifecycle demo…**
page also offers **Open calculation recovery example**, which opens a separate
prepared project through the normal lifecycle guard.

## Representative advanced states

The same File → Examples page provides six separate example projects. Their
Calculate editor captures a **design preview**, and Results inspects its frozen
example definition. These records carry an explicit design-fixture execution
meaning and no invented scalar simulation samples.

| Example | Input/result state reviewed | Qualification boundary |
| --- | --- | --- |
| Shared signal & phase | Two-source signal group, relative gain, delay and polarity; relative magnitude/nulls and wrapped phase | No calibrated SPL, room propagation, manufacturer DSP or qualified coherent backend. Deep-null phase is not presented as reliable. |
| Decay fit & noise floor | Fit limits and example noise floor; invalid range versus an illustrative valid decay fit | Invalid fit has no numerical RT. The fixture is not a native decay-estimator validation. |
| STI missing inputs | Example speech/noise levels, missing noise and unavailable derivation | No STI score is supplied, including after the example band inputs are filled. Full-band/native metric qualification remains required. |
| Finite reflector & paths | Physical patch width, candidate centre, edge/patch identifiers and frequency-dependent footprint illustration | Candidate geometry, physical support and pressure/SPL contribution remain distinct; no diffraction calculation is claimed. |
| Directional response | Example receiver yaw, directional energy versus binaural channel request, missing/named HRTF reference | Relative directional illustration only; naming an HRTF does not decode it or create calibrated binaural data/playback. |
| Wave resources | Frequency/mesh request, memory limit, resource-limited and unavailable-backend states | The 8 GB request is a fixed resource-state fixture, not a calibrated estimate; no pressure field, native run or convergence pass is fabricated. |

These compact examples make input, validity, error and inspection choices concrete.
Their dedicated preview fields do not complete the native source/DSP/array,
directional receiver, finite-boundary or wave editors in the full plan.

## Responses and reports

Results adds **Responses** beside the existing scalar comparison. Select two
completed energy-response runs, a common point receiver and frequency. Project
identity, response approach/catalog meaning, receiver identity/position, captured
bands and finite response inputs must be compatible; an incompatibility is shown
with its reason. Different response durations share a maximum time axis without
truncating the longer trace. CSV exports each complete original time series.

Both energy traces remain independently peak-normalized. The comparison reviews
shape/timing in relative energy; it does not imply calibrated pressure, absolute
SPL or a pointwise dB difference. Measured/reference response import and qualified
native response readers remain pending.

**Results → Report** selects captured runs and a supported scalar quantity or
energy echogram, frequency, receiver where relevant, notes, fixed legend and
optional sample tables. It uses frozen run inputs, not live editable geometry.
Missing data is labelled Unavailable rather than zero. A missing selected Run
requires removal/restoration; unavailable quantities cannot be silently exported
as valid results.

**Save definition** retains report selections with the Study. **Export HTML**
creates a standalone printable report with inline figures, IDs, method settings,
input/geometry/source/material context and the reproducible definition. **Print /
PDF** uses the browser print path. The complete `.isimpa-study` file remains the
portable project package; HTML does not replace its original assets or raw inputs.
Advanced fixture inputs may be documented, but the report does not add unsupported
complex/directional/wave result exports or calibrated scientific meaning.

## A07 boundary and review

The walkthrough is in [calculation-workflow-demo.md](../calculation-workflow-demo.md).
The A07 review must reconcile old-UI coverage and the current concrete design,
record remaining gaps and user findings, and identify the reviewed artifact.
Automated browser checks support this work; they do not replace representative
acoustic-user sessions, industrial/fitting-zone coverage, physical-device review,
platform targets, native project semantics or scientific baselines.

Python remains the intended production project/command authority, with the
accepted React/TypeScript/Three.js frontend and existing native engines. This
browser queue is a reviewable adapter, not native SPPS/TCR/TetGen execution,
installed job supervision, native output-reader parity or a production scheduler.

Saved report definitions reopen with the latest saved definition selected. Edited
report inputs/notes participate in the shared draft guard. Closing, switching a
saved definition or creating a new report reviews unsaved changes with Save and
continue, Discard changes and Keep editing; unavailable definitions can still be
reviewed without inventing results.
