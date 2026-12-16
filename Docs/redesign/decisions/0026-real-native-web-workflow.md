# Decision 0026 — First real web → Python → SPPS workflow

Date: 2026-12-01 (Europe/Madrid). Status: implemented and exercised on this Mac;
broader compatibility, scientific, A07 and platform qualification remain open.

## Boundary and first working slice

Serve the existing React/Three.js bundle from a loopback Python service. File →
Open native I-Simpa project enters its bounded native adapter. Python owns the
document, stable identities, selection, Undo/Redo, revisions, command receipts,
capability checks, immutable runs and results. The illustrative demo store does
not become an authority for a native project. The Model/Calculate/Results task
structure and navigation cube are retained. The complete production UI is not
yet bound to these services.

The demonstrated material edit is an **assignment change**: select the native
Ceiling face group and replace its 30% absorbing material with the existing 10%
absorbing material. Library coefficient definitions remain read-only. Native
surfaces are explicitly face groups, with group-wide selection and assignments;
individual-face editing is not implied by clicking a display triangle.

`method.configure` validates and commits bands and settings as one undoable
transaction. This extends wire v1 to 16 commands. Capabilities identify their
native method entity explicitly; labels are not identities. Read-only queries do
not write full command receipts on every poll. Edits and native launches retain
session-scoped idempotency receipts. `project.get` may refresh an older revision
of the same open document; stale writes still fail.

## Real preparation and result semantics

Use the existing ProjectDocument, native geometry decoder, preparation pipeline,
JobSupervisor, compiled C++ SPPS executable and GABE/.recp reader. Reuse an archived
mesh only when geometry and mesh settings match the verified historical recipe.
Missing correspondence disables Run. No replacement mesh, room, output or
acoustic values are synthesized.

The first output is `receiver_echograms` / `energy_time`, for all active native
sources and point receivers. Native bands are decoded nominal third-octave bands;
exact centers/edges and EN compliance are not guessed. Raw native values and
artifact hashes survive queries, CSV, save and reopen. Material lineage hashes
include both coefficient definitions and the face-group assignment map; input
lineage also includes the prepared native model/tetra mesh hashes. Time coordinates are bin
starts `i × pasdetemps`, in seconds from emission. The plot uses dB relative to its
own peak; the physical unit/calibration remains unknown in this adapter. Energy
bins do not establish individual reflection routes, signed pressure, direct/total
splits, Haas classification, auralization or derived room parameters.

## Native copy and reopen

Never overwrite the imported asset. Save builds a separate native ZIP/.proj,
retaining original XML/extensions/archive members and frozen library evidence.
Successful new runs include native configuration, mesh/input/output files, logs,
integrity records and a `workbench/native-web-runs.json` index under the original
project prefix. CRC and stable entity identity are checked before replacement.

A fresh service reopens the copy and reads the archived actual .recp files again;
buffer hashes must match. These runs are labelled imported native evidence in
the new service. Their captured input revision remains distinct from the current
document revision. Old native report members are preserved; their full legacy
catalog is not yet exposed in this web adapter. This is native-reader round-trip
evidence, not a stock legacy-GUI compatibility certification.

## Scope and next integration work

The [workflow guide](../native-web-workflow.md) records reproduction, public
examples, actual measurements and evidence. Full geometry/mesh preparation is the
next enabling adapter for Elmia Hall and fresh rooms. Continue with material
definition editing, additional typed outputs and the existing designed Results
views once their native semantics are established.

The loopback service uses Host/Origin checks, a session token and managed file
handles. General desktop hosting/authentication, unsaved document recovery across
service restarts, retained event replay after gaps, multiple method instances,
captured-recipe retries and installed four-platform behavior remain open.
Disconnecting a browser does not cancel its native run. Save a copy before
stopping the service; this slice does not promise automatic unsaved recovery.
