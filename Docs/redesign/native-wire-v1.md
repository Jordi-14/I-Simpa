# Minimum frontend–Python contract — native workflow v1

Updated: 2026-12-02. Protocol: `isimpa.workbench/1`.

Current authoring extension: [Decision 0038](decisions/0038-native-project-authoring.md)
and [native-authoring.md](native-authoring.md) document new/list/activate/recover/
discard/save, initial geometry review/import, actor create/duplicate/delete,
source layout/spectrum/balloon imports, originals and legacy compatibility checks.
Normal Save writes `.isimpa`; explicit legacy export does not establish a save
point. `ProjectSnapshot.projectFormat` and `storageState` report the current
format and checkpoint/session-only status. Initial geometry review may include
readonly preview buffers. All added operations use the existing typed schema,
revision authority, asset IDs and exact development schema-SHA negotiation.
No protocol-major bump or second mutable document is introduced. The historical
operation counts and first-slice descriptions below retain their original scope.

Current extension: [Decision 0027](decisions/0027-fresh-native-study.md) connects
fresh meshing and real input/result adapters. There are 19 operations, including
`entity.update`, `material.clone`, `result.details`; scalar datasets may carry
verified sample/captured geometry, and acoustic analyses carry an algorithm ID.
Bootstrap must match the generated schema SHA-256 exactly during this development
phase. The earlier first-slice descriptions below retain their original scope;
current coverage and qualification limits are in [fresh-native-study.md](fresh-native-study.md).
State: schema, generated frontend DTO/decoder, Python validation helpers and
conformance fixtures implemented. The bounded loopback service and first real
open/assignment-edit/SPPS/inspect/save/reopen slice are now connected; see
[Decision 0026](decisions/0026-real-native-web-workflow.md) and its
[workflow evidence](native-web-workflow.md). Remaining service/format requirements
below are contracts, not blanket claims of production implementation.
A04/S01/A05 and scientific/platform gates remain open.

The first integration slice is: open an existing `.proj`, inspect its actual
geometry/properties, assign/edit a material, run the existing SPPS preparation and
engine, inspect a native receiver energy result, save a separate `.proj`, reopen.
Existing Python `ProjectDocument`, `CommandStack`, `JobSupervisor`, result readers
and C++ engines retain their responsibilities. This is a new wire boundary, not a
replacement implementation of those services or a second editable project model.

## Single source and validation

- Authoritative schema: `src/workbench/isimpa_workbench/schemas/workbench-wire-v1.schema.json`.
- Python decoder/semantic guards: `wire_contract.py` in that package.
- Generate the frontend with `python3 scripts/generate_wire_contracts.py`.
  `--check` rejects generated-file drift. The generated sibling frontend file is
  `src/native-contract.generated.ts`; it is not connected to the prototype store.
- Golden messages: `tests/workbench/fixtures/wire-v1.json`. Python and TypeScript
  accept/reject the same structural fixtures. Python adds cross-field authority
  checks; the browser additionally checks query generation and buffer integrity.
- Standard-library validators implement exactly the vocabulary used by this schema,
  not arbitrary JSON Schema. The schema itself is draft 2020-12 and may also be
  consumed by full JSON Schema tooling. No new runtime dependency is introduced.

The browser decoder establishes shape, not scientific validity. Native adapters
must establish units, input correspondence, valid samples, monotone finite time
axes and artifact applicability before publishing a ready descriptor.

## Authority, identities and revisions

Python owns documents, command history, selection, capabilities, captured requests,
jobs and result queries. React owns camera/layout/form drafts and caches of those
projections. DOM order, names, native `wxid`, triangle indices and filesystem paths
are never persistent entity identity. Identifiers are opaque strings; preserve the
Python persistent project/scenario/entity UUIDs without re-keying them in React.

Every live command carries `{documentId, projectId, scenarioId, revision}`.
`documentId` identifies an open service document, regenerated after reopening;
project/scenario IDs persist through save/reopen. Input revision increases on edits,
Undo and Redo; it is not the command-stack index and must never move backwards.
Stale document/revision writes fail with `stale_context`, never apply to a newer
project. `project.get` may refresh an older revision of the same open document;
its document/project/scenario identity must still match. Entity refs must match the context and resolve in the authority. Selection
has its own compare-and-swap `selectionRevision`; it does not dirty acoustic inputs.
The frontend translates plain click / Command-Ctrl intent into a proposed selection
set, submits its base selection revision and reconciles the accepted event.

First-slice native surface entities can represent **face groups**. The snapshot
explicitly declares `nativeScope: face_group` versus `logical_face`. Highlight the
whole command target and label it as a group. Do not bind a clicked display
triangle to a group-wide edit while presenting it as an individual-face edit.
Logical-face editing remains unavailable until its identity adapter is verified.

Unprojected archive content remains preserved by `ProjectDocument` and original
asset records. Unknown properties are not replaced with widget defaults. A missing
value has explicit state and null; it is not a known zero. Unknown/future native
schemas stay read-only. Property commands use advertised property keys/specs,
not XML paths or arbitrary attribute access.

## Envelopes and commands

Commands contain protocol, kind, sessionId, requestId, op, args and, where needed,
context. Replies echo request/session/op and contain either the operation-specific
result or a structured error. Events carry a session-scoped increasing sequence.
Unknown versions, operations and extra fields are rejected in v1. A version
negotiation mismatch opens an unavailable/read-only state, not a best-effort write.

| Operation | Purpose and authority rule |
| --- | --- |
| `project.open` | Open an authorized original asset and optional explicit resource bundle. Never execute embedded scripts. Return a new document snapshot. |
| `project.get` | Fetch the authoritative snapshot for the same open context, allowing an older revision to refresh. |
| `material.assign` | Atomically assign a material to explicit surface refs and side. Validate every target before applying any delta. Rear-side support is advertised only when its adapter is verified. |
| `method.configure` | Validate advertised settings and band IDs, then apply one atomic native method transaction with one Undo. |
| `property.set` | Atomically change an advertised writable property. Validate units/type/bounds/choices and all targets first. |
| `project.undo`, `project.redo` | One accepted user-intention transaction; increment input revision and invalidate relevant projections. |
| `selection.set` | Set qualified object refs with expectedSelectionRevision; no acoustic revision/history entry. |
| `project.save_copy` | Capture the declared revision to a host-issued destination token, preserving unknown native content. Protect all imported originals. Return saved asset and captured context. |
| `engine.list` | Actual method/runtime capabilities and explicit unavailable reasons. |
| `job.submit` | Preflight the complete captured request and create a fresh immutable run/job. No native launch on invalid/unsupported input. |
| `job.cancel` | Request cancellation; an acknowledgment is not proof the native process has stopped. |
| `job.retry` | Captured recipe or explicitly supplied current request. New job/run IDs and output directories; never silently replace the failed capture. |
| `job.get` | Recover current observed job state and capture identity. |
| `result.list` | Captured ready/unavailable dataset descriptors for a run. |
| `result.query` | One band from a dataset, bounded page, with query ID and generation. |

Errors have code, message, locatable issues and retryable flag. Codes include
invalid, stale_context, stale_selection, conflict, unavailable, missing_asset,
not_found, io and internal. Field/entity issues allow the UI to focus the relevant
control. An error reply contains no success result. Requests never contain shell
commands, executable paths, project XML mutations or arbitrary Python.

`requestId` is the idempotency key within a session. The service must durably retain
write/launch receipts: duplicate ID plus identical payload returns the original
outcome; different payload is a conflict. Pending repeats attach to the same
operation. Network retry must never launch a second native job. This is a required
service behavior, not a guarantee of the current in-memory prototype or validator.

## Capabilities and one shared frequency selection

The existing Python method IDs are `spps` and `ctr`; frontend labels such as
SPPS room-energy transport do not invent new backend algorithms. Existing coarse
capability dataclasses are a foundation, not a complete manifest. Do not advertise
an available method until its executable/runtime, preparation, output reader and
applicability have been checked. File presence alone does not qualify execution.

Each manifest pins capability identity/version, its stable `methodEntity` ref, executable hash, runtime identity,
room/mesh requirements, output representations/domains, method setting specs,
frequency support and provenance. An unavailable method/output explains why.
The first slice uses the actual `receiver_echograms` output. Direct/total splitting,
RT/C50 derivation and mappings are available only after their native estimator and
reader contracts are established; their presence in the demo UI is not evidence.

One requested band-ID set is shared across methods, as clarified in Decision 0024.
Enable the union of supported bands. For each configuration, record supported
selected bands and explicitly excluded bands; require at least one effective band
per active method. Reject bands supported by none. Output settings and source /
receiver identities are not silently changed. Reject obsolete capability versions
and colliding band IDs with incompatible definitions. Domains/existence, missing
materials/sources and geometry/mesh prerequisites remain native preflight checks.
If one configuration serves multiple output domains, the capture retains explicit `outputScopes` with domain and effective receiver
identities, plus their native configuration/artifact correspondence;
a mapping receiver cannot become a point echogram by array position.

Band identity includes its captured definition and convention; a rounded `1k` label
is insufficient. Record nominal/exact centres, edges, bandwidth, standard edition,
base10/base2/native-nominal/unknown basis and evidence. Prefer applicable European
EN conventions per Decision 0024. Do not relabel old nominal engine values as
qualified exact EN bands. Missing definitions stay null. Narrowband/wave capability
is explicitly unavailable in this minimum band-based protocol until its extension
and adapter are qualified. No engine is assigned an invented 20 Hz lower limit.

## Captures and jobs

Capture durable project/scenario/revision, native input artifacts, geometry,
materials and sources hashes, exact request, effective method selections, band
axis, executable/runtime and provenance **before queueing**. Hashes refer to actual
prepared bytes/definitions, not live labels. Retain the frozen manifest/version
and per-output correspondence in the artifact store.

`inputHash` is computed by Python over a sorted manifest of actual input artifact
hashes/sizes, effective recipe, axes, source/material/geometry definitions and runtime
identity. Its JSON serialization uses sorted keys, compact UTF-8 and finite numeric
values. Exclude ephemeral session/document/request/job/run/query IDs, timestamps,
selection and camera state. The browser never independently reconstructs this hash.
Captured retries retain that manifest/hash; current retries explicitly revalidate
and capture current input. Input changes during preparation fail context checks
or finish against the already frozen revision; never mix revisions.

Normal flow is queued → validating → preparing → optional meshing → running →
postprocessing → succeeded. Active phases can fail, be interrupted or enter
cancelling; cancelling ends cancelled/failed/interrupted. Terminal jobs do not
resume in place. Retrying creates a new identity linked through parentJobId.
Progress may be null; do not fabricate percentages. Log events identify job/run.

Exit zero alone is insufficient. Verify required output files, hashes, reader
validity and provenance before atomic dataset adoption and success. No dataset IDs
are exposed by a failed/running/cancelled job. Retain logs and frozen context even
without usable output. Restart marks orphaned active work interrupted; no invented
checkpoint/resumption. Existing JobSupervisor behavior needs an explicit adapter
mapping/conformance check before it is exposed through these events.

## Typed results, units and bulk data

Dataset variants are scalar_band, energy_time, pressure_time, complex_transfer,
saved_paths, or unavailable. The first native slice binds energy_time and only
qualified scalar readers; the other variants reserve distinct shapes and semantics,
not implemented scientific backends. In particular:

- Energy is nonnegative, with declared/unknown energy units. It is not signed
  pressure and cannot be convolved to create room audio.
- Pressure declares Pa with no normalization, or dimensionless own-peak amplitude.
  Complex response retains real and imaginary channels; phase is not invented.
- Saved paths retain individual events and an original asset, direct-reference
  identity or explicit absence. They are not summed bins or a pressure IR.
- Quantities record reference value/unit, weighting, normalization, calibration,
  source summation and channel basis. Unknown calibration/reference remains unknown.
  Raw unknown-unit data may be inspected as raw values, not presented as calibrated
  SPL or used in an unsupported derived metric. Binaural/directional channels need
  a later explicit channel-axis extension rather than overloading the v1 shape.

Dataset IDs identify immutable content plus run/scope, independently of live model
selection or result display aliases. Every ready descriptor pins input/geometry
hashes, frame, receiver/domain/position, band axis, quantity and origin/artifact
provenance. Modified underlying files invalidate their old descriptor; do not
replace its contents under the same wire identity.

Binary buffers are opaque, immutable, session-authorized handles with SHA-256,
byte length, dtype, little-endian order and shape. Geometry uses metres in an
explicit right-handed Z-up frame; conversion is owned/recorded by the adapter.
Read actual native geometry; unavailable geometry has a reason, never a shoebox
substitute. Geometry buffers and triangle-to-entity spans retain logical ownership;
indices, bounds and finite coordinates are checked before publication.

A scalar value buffer is [sample, band]; time values are [time, band]; complex
channels are [band]. Validity uses matching uint8 shape: 1 valid, 0 missing,
2 invalid. Invalid binary slots are canonical finite placeholders and must never be
rendered/exported without the mask. Numeric decoder validation remains mandatory
in addition to shape/byte/hash verification. Unqualified multi-channel data stays
unavailable in v1 rather than being flattened.

For the first reader, JSON pages are an acceptable fallback: values for exactly
one band in captured sample/time order, with offset/total, and explicit
valid/missing/invalid states. Missing/invalid values are null, never zero or NaN.
The page echoes run/dataset/query/generation/**bandId**. The browser discards a late
page if any differs from its active query. This shared query feeds plot/table/CSV;
exports pin dataset integrity and query identity, not current project settings.
Page limits are 10,000 values; buffers are bounded at 128 MiB by these guards.

## Local web binding and recovery

Proposed first binding: loopback HTTP JSON command/reply, sequenced SSE events,
asset upload/download and immutable binary buffer reads. A desktop host can later
carry the same envelopes. No web framework or desktop host is chosen by the schema.
The proposed route mapping is:

| Route | Contract |
| --- | --- |
| `POST /api/v1/commands` | Command → correlated Reply; asynchronous execution returns the accepted job record. |
| `GET /api/v1/events?after=<sequence>` | SSE Event envelopes; sequence gaps require authoritative resync. |
| `POST /api/v1/assets` | User-selected bytes → immutable AssetRef; bounded upload, no embedded execution. |
| `GET /api/v1/assets/<assetId>` | Authorized original/output bytes with stored integrity metadata. |
| `GET /api/v1/buffers/<bufferId>` | Authorized immutable little-endian bytes described by BufferRef. |

A destination token comes from the host or a managed-download destination registry,
not a client-supplied absolute path. Upload/host/bootstrap/token policy and these
routes are a proposed binding; this pass does not create an HTTP service.

Require an origin/session authorization mechanism. Host file selection issues opaque
asset/destination tokens; HTTP clients do not gain arbitrary filesystem access.
The token registry and durable receipt/event store are next implementation work.

Replay events after a sequence while retained; a gap emits resync.required and the
frontend refetches authoritative project/job/catalog state. Never apply a partial
replay as current truth. Job IDs survive client disconnect; request IDs correlate
replies, and query generations reject stale reads. Client disconnect does not by
itself cancel a native job. Save-copy errors preserve the working document/original;
successful save acknowledges exactly the serialized revision, not later edits.

## First-slice adapter checklist

The bounded implementation/evidence is recorded in Decision 0026. The checklist
continues to apply to every additional output, importer and preparation adapter.

1. Map ProjectDocument to snapshots with stable refs, explicit face-group scope,
   property missing/read-only state, preserved originals and actual geometry.
2. Add document/revision and receipt authority around existing atomic commands;
   map material edits and save-copy without replacing the underlying XML/archive.
3. Resolve a verified SPPS manifest/request, freeze native artifacts, adapt native
   JobSupervisor transitions/logs and recover terminal outcomes.
4. Project a qualified native receiver energy file to typed descriptors/pages;
   prove units/axes/validity and exact CSV from the same data.
5. Wire the existing web frontend to these services, then prove native
   open → edit → run → inspect → save-copy → reopen against legacy fixtures.

Conformance helpers and fixture tests support this work. They do not establish
native numerical equivalence, compatibility qualification, A07 acceptance, or
four-platform packaging.

Calculation-selection extension (Decision 0039): `CalculationScope` contains
`sourceIds` and `receiverIds`. It is optional in snapshots, `method.configure` and
`engine.list`; capability queries may carry document context. Omission retains
saved/default selection. Scope edits and method/band edits form one undoable
configuration command. Submission validates chosen Model-active IDs, computes
selected-source capabilities and prepares exactly the effective output-domain
union. Capture requests retain the user's chosen IDs, while effective output
scopes and the entity map identify what was actually recorded.


## Approved comparison requirements — 2026-12-03

[Decision 0041](decisions/0041-native-comparison-rules.md) governs the forthcoming
comparison boundary. Shared native eligibility/query responses must retain
A/B capture identities, per-quantity/observation/frequency coverage, qualified
correspondence and measurement support, explicit adjustments/derivations and
unsupported/context-only reasons. Identical run/input/geometry/capability hashes
are not a substitute for semantic compatibility. Maps, plots, tables, reports and
exports consume the same policy. This is a contract requirement for the next
implementation; no operation or schema field is added by this planning update.
