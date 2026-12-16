# A04: application contracts and ownership

Internal application dataclasses live in `src/workbench/isimpa_workbench/contracts.py`.
The minimum frontend–Python wire boundary is now specified and validated in
[native-wire-v1.md](native-wire-v1.md), with one JSON schema, generated TypeScript
DTOs/decoder and Python guards. They bind the accepted browser/desktop frontend
to Python application services and frozen native engine jobs. The wire guards use
Python's standard library; geometry operations use the declared bundled geometry
dependency. The existing propagation engines and their captured inputs remain
the numerical boundary. Polygon-aware SPPS receiver measurement is an explicit
versioned extension (Decision 0056), separate from legacy estimator behaviour.

## Authorities

- `ProjectDocument` in `model.py` owns the preserved project XML and archive
  members. Entity lists and properties are projections of that document, not
  another editable model. `EntityRef` qualifies persistent UUIDs by project and
  scenario. Runtime `wxid` values remain legacy data, never application identity.
- One `SelectionModel` per editable document connects every view. Run-context
  receiver selection belongs to the one `ResultQueryController`, not the live
  project's selection. Cross-context selection is rejected.
- `CommandStack` owns atomic, prevalidated deltas and user-intention labels.
  Views and extension actions invoke the same document commands. Units, bounds,
  choices, read-only flags and provenance use `PropertySpec`/`PropertyValue`.
- `GeometryCorrespondence` records match evidence and split/merge lineage.
  Ambiguity never grants material inheritance. Visibility is not acoustic inclusion.
- `execution.py` exports only supported, validated live inputs. It freezes
  inputs, assets, executable and runtime identities under a unique run directory.
  A legacy archived recipe is usable only with verified correspondence; unsupported
  changes fail preflight rather than silently reusing historical inputs.
- `JobSupervisor` executes stages asynchronously with one active process. Every
  stage has observed status and required outputs. No dependent stage starts after
  failure. Exit zero alone is insufficient. Cancellation and restart preserve logs.
- `results.py` reads archived and new outputs into `ResultDataset`. Every numeric
  column has explicit or unknown `Quantity` semantics; unavailable values remain
  unavailable. Maps, curves, tables and exact CSV consume the same dataset/query.
- Query generations prevent old loads from replacing new selections. Frozen
  assets and outputs have integrity hashes; changed data must be identified.
- `ExportRequest` captures selected historical evidence. `ExtensionAction`
  exposes API v1 commands, never direct widget or XML mutation.

## Project adapter API (v1)

`ProjectDocument.open(path)`; properties `project_id`, `scenario_id`,
`source_path`, `root`, `selection`, `commands`, `dirty`, `read_only`,
`project_xml_member`, `base_prefix`; methods `entities(kind=None)`,
`entity(entity_id)`, `materials()`, `assign_material(entity_ids, material_id)`,
`set_property(entity_ids, property_key, value)`, `save_copy(path)`,
`write_recovery(path)`, `member(name)`, `archive_members()`, `project_xml()`.

`entities()` returns `Entity` instances. Surface entities initially represent
named face groups, with explicit group semantics. `materials()` returns entities
of kind MATERIAL whose `native_key` is the engine material ID. Property keys
use stable XML names and qualified position keys (`position.x`, etc.). A missing
property stays missing. `archive_members()` returns current serialization as a
new dictionary; consumers cannot mutate document state through it. Read-only
future schemas cannot edit/save upgraded copies. All imported originals are
protected against overwrite. Recovery writes do not change the save/dirty state.

## Module ownership for the prototype

| Module | Owner |
|---|---|
| Contracts, global build/bootstrap, status/gates, result adapter | Integration |
| Project document/persistence/commands and focused adapter tests | Core worker |
| Native Qt shell, viewport and UI interactions | UX worker |
| Frozen-input exporter, asynchronous supervisor and execution tests | Execution worker |
| Baseline corpus and scientific fingerprints | Fixtures worker (execution worker next) |

The coordinator integrates serially. Workers do not change shared contracts,
global build registration, source checkout or branch state. Shared-file changes
are submitted to the coordinator as proposals. The production TypeScript/React, Python and C++ direction is accepted in
Decision 0002. A05/A06 still qualify hosting and integration; no parallel
production frontend is promised.

## Completion boundaries

The planned B2-05 update contract is specified in
[Decision 0001](decisions/0001-cad-roundtrip-and-geometry-updates.md).
It must represent qualified source identities/revisions, logical acoustic surface
identity independent of tessellation, match evidence, split/merge lineage,
unresolved references and an atomic update transaction. Distance or display names
alone cannot authorize inheritance. The current Python contract is a foundation;
the additional persistence, exporter and production update bindings remain
pending and must not be represented as implemented API guarantees.

A04 establishes implementable contracts; it does not certify production bindings.
A05 requires real project/edit/undo/run/result/save/reopen evidence. A06 requires
evidence-based hosting and stack-integration qualification under Decision 0002. Task and beta gates remain open when
required platform, graphical or human evidence has not been obtained.

## Accepted production boundary

[Decision 0002](decisions/0002-production-language-and-application-boundaries.md)
requires TypeScript/React/Three.js presentation, Python application authority and
existing C++ engines. The native Qt widget shell is provisional. A04 must add the
versioned TypeScript/Python command/event contract, context/revision checks,
query-generation handling and bulk data transfer before A05 production bindings.
Frontend caches are projections; application command history, selection and
result-query authority remain in Python. Camera/layout state and form drafts may
remain local to React. Existing Python APIs are foundations, not evidence that
this transport or final desktop packaging already exists.

## S01 scientific contract reconciliation — 2026-11-28

A04 closure now requires S01 as well as A01/A02/A03. Existing contract/adapter
work is retained; the following is planned schema work, not implemented API:

- Separate complex transfer functions, signed pressure responses, nonnegative
  band-energy/time responses, native area/crossing estimators and derived metrics.
  Missing phase or calibration stays unknown rather than becoming zero.
- Source assets retain identity, hashes, input/calibration basis, RMS/peak,
  reference distance/origin/orientation, frequency/angular validity and provenance.
  Signals/buses/DSP/coherence are independent of the acoustic radiator object.
- Mapping surfaces own geometry and versioned sampling definitions. Generated
  samples keep domain identity and validity, independently of display triangles;
  native area discretizations and explicit pressure samples retain different
  estimator semantics. Point listeners remain separately authored objects.
- Engine capability manifests own supported quantities/components, geometry and
  receiver prerequisites, bands/time axes, calibration and runtime identity.
  Open geometry can be valid for a qualified free-field method while remaining
  invalid for a room-dependent method. No method inherits another's waiver.
- Frozen inputs and typed result/derivation identities retain engine/algorithm
  version, original data, assumptions, validity and legacy/corrected provenance.
  React maps/tables/plots/exports use one query projection from Python.

Define the minimum extensible contracts before the real integration loop; future
backend-specific algorithms and full wave/array qualification are not A04 work.
S02 remains independent reference evidence rather than an A03 prerequisite.

## Legacy compatibility and the browser-first loop

[COMP-01–12](gates/legacy-compatibility.md) require old-project reads, safe upgraded
copies, unknown extension/assets preservation, reopen/recovery, original run
context and effective native-input meaning. Old archives remain protected.
A new file extension/schema or prototype JSON success is insufficient proof.
Retain historical result semantics, and give validated scientific corrections
separate versions rather than rewriting old evidence.

Decision 0003 permits broad browser interaction work with clearly scoped fixture
adapters. A05's real `.proj` loop follows A07 and A04/S01, without requiring a
packaged frontend for every iteration. Native hosting and all four platforms
remain A06/release requirements. No new runtime guarantee is claimed here.

## Clipped mapping-cell browser contract (Decision 0008)

New prototype runs set `mappingSamplingVersion: 2`. Each mapping `ResultSample`
retains its persistent sample ID, representative world XYZ and bands/values, plus
optional `cell: Vec3[][]` convex clipped world fragments, `cellArea` in m² and
`boundaryCell`. Values remain point estimates held across the cell, not cell-area
averages. Native backend qualification must define any different estimator.
Entity `samplingGrid` optionally identifies `xy` (original EASE convention) or
`plane` (authored planar grid). Schema-2 studies remain readable; original native
sample data is preserved. Unknown conventions are rejected. Original point IDs
remain `surface-pN`; added cells use deterministic surface/grid keys. Native
sampling identities and export compatibility still require the planned adapters.

The view consumes captured fragments and never edits Model or fabricates missing
archive values. Plan and 3D share one selected quantity/band/scope/sample controller.
Per-surface clipping prevents leakage between overlapping projected receivers.
See [Decision 0008](decisions/0008-clipped-mapping-cells-and-3d.md) for representative
point rules, complete coverage, budgets, visual antialiasing and scientific limits.

## Output approach and shared configuration prototype contract (Decision 0009)

Schema-2 `settings.request` optionally sets `planVersion: 1`, `approaches` mapping
output IDs to configuration IDs/origins, `configurations` containing method IDs,
labels and parameter records, and metric-specific derivation settings. A shared
configuration is the unit of work; engine identity alone is not its equivalence
key. Active groups use the request's common scope/bands with applicable receiver
domains. Defaults and availability come from the pure versioned method catalog.

Captured `Run.calculationPlan` records configuration identity, method/label,
outputs, requested settings, effective sources/receivers, bands, catalog version
and synthetic execution identity. Historical display/export consumes that captured
record. No live editable defaults may replace it. Legacy global-method requests
are normalized without silently replacing the physical approach. Existing native
project import/export and adapter contracts remain independently qualified.

## Expanded coverage and method-specific geometry (Decision 0010)

S01 defines pinned EP profile/estimator IDs, physical patch/support-plane/edge/
aperture lineage, directional response types and captured candidate/evaluator /
contribution-ownership records. These are optional seams in the same Python-owned
project/query services, not a second frontend solver or a requirement to build
all future physics before the native application workflow.

Method capabilities declare closed-room versus coordinate/surface requirements.
A mixed request takes the union of actual prerequisites; direct-field freedom
does not waive SPPS/statistical/room-mode requirements. Native obstruction and
mesh validity must still be qualified by their adapters. The browser's captured
catalog version 2 records its geometry requirement; old records keep their
original version/meaning. Current direct previews remain synthetic.

S16 acceptance stages, physical-only and exchange-inclusive release scopes and
FP-01 are defined in the ledger and Decision 0010. Geometry-fixture validation is
not pressure evidence and cannot close FP-01 or claim Q5.

## C2 browser-adapter intent and provenance (2026-12-01)

Decision 0023 adds optional prototype project fields for receiver orientation, scene bindings, retained region hulls, mapping exclusions, group definitions, native design intent, named cameras, geometry import provenance and legacy associations. Study metadata separately holds aliases/archives, declared references, opaque native records, derived tables, unavailable metric requests, variants and retained extensions. Captures include the used material definitions. These typed browser-adapter fields are reviewable input/result seams, not a qualified S01/Python/native contract. Native-only readers/execution remain unavailable; old optional-field-absent projects remain accepted. Preserve original bytes and historical context rather than silently rebinding or applying defaults to unknown native data.

## Engine-specific spectral capabilities (Decision 0024)

[Decision 0024](decisions/0024-engine-frequency-capabilities.md) uses one shared
requested band selection. Its enabled bands are the union of active method
capabilities; each configuration captures its effective supported subset. New
requests declare frequencySelection: shared. Captured frequencyAxis retains
requested nominal bands, effective exact definitions/edges, convention and
capability identity; original captures without metadata retain legacy semantics.
Band availability in queries, charts, comparison guards and reports follows the
output's captured method, not the live settings or another output's coverage.
The current browser adapter is implemented for verified legacy third-octave grids;
unknown narrowband/wave capability stays unavailable. EN base-10 display conventions
do not certify native physics. Wider native axes and source/material validity
remain backend qualification work.

## Saved reflection-path browser adapter (Decision 0025)

[Decision 0025](decisions/0025-linked-echogram-inspection.md) adds optional immutable
Run.reflections: validated pairs, face/group context, individual arrival times,
route vertices/face IDs, saved per-band levels, bandwidth meaning and provenance.
It is separate from energy-bin/pressure data. No synthetic scalar or response
values are exposed from a saved-path capture. Imports parse JSON only and retain
original assets. Query/export/report semantics use the captured representation;
face/group exclusions are display-only unions over complete touching paths.

## Browser review handoff to A04/S01

The continuous review exercised stable CAD/object identity, frozen material/source
inputs, requested versus captured bands, distinct saved-path/energy views, captured
run comparison and complete portable I/O. It does not close the native contracts.
The next real integration slice must give Python authority over: versioned capability
manifests and effective input support; distinct scalar/band-energy/pressure/complex/
saved-path result types with validity and units; geometry/material/source lineage;
and captured job identity, process completion and atomic result adoption. The native
open/edit/run/read/save-copy/reopen loop must be checked against legacy fixtures.
Browser placeholder arrays and inferred UI source flags are not production result
contracts. Saved-path bandwidth/calibration/material uncertainty must survive the
bridge rather than acquiring guessed defaults. Existing native experiments remain
provisional evidence; no API or qualification is claimed here.

## Minimum native workflow wire v1 — 2026-12-01

The [implementation-facing contract](native-wire-v1.md) defines 16 commands,
operation-correlated replies, sequenced events, live document/revision guards,
independent selection revision, actual capability manifests, shared requested bands
and effective per-output receiver scopes, immutable captures/jobs, typed dataset
representations, explicit missing values and verified binary handles. One schema
supplies both languages; shared fixtures test structural conformance. Python owns
cross-field/capability semantics. Existing internal dataclasses and native services
remain intact. First slice targets SPPS receiver energy, not an assumed direct/
total split, pressure IR or saved paths reconstructed from energy. The bounded
loopback transport, revision/receipt owner and first native adapters are connected
in [Decision 0026](decisions/0026-real-native-web-workflow.md). Full preparation,
recovery, additional output adapters and scientific/platform qualification remain
open. `method.configure` commits one validated bands/settings transaction; the
manifest supplies its stable native method reference.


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

## Format and polygon estimator direction — 2026-12-02

Decisions [0036](decisions/0036-isimpa-project-format.md) and
[0037](decisions/0037-spps-polygon-aware-receiver-sampling.md) are required S01/A04
contract work. Decision 0038 now implements the bounded schema-1 `.isimpa` and native authoring boundary; the polygon-aware estimator remains pending. `.isimpa` persistence must
use one Python document authority, version/required-feature negotiation,
loss-preserving legacy migration and faithful-or-refused `.proj` export.
`.isimpa-study` stays historical prototype data with one-time conversion only.

Separate native measurement estimator identity from display clipping or render
triangulation versions. Polygon-aware sampling must retain actual domain/cell
geometry and area, contribution ownership, normalization, units, bands/time axes
and algorithm/engine/runtime identities in frozen requests/results/exports.
Existing legacy estimators and historical captures keep their original meaning.
Missing sampler capability fails preflight; a legacy approximation cannot satisfy
a polygon-aware request silently. Specifying these fields does not qualify the
estimator; S02/S04/S17 and applicable COMP/platform evidence are still required.


The implemented native-authoring wire and persistence subset is specified in
[Decision 0038](decisions/0038-native-project-authoring.md),
[native-wire-v1.md](native-wire-v1.md) and [native-authoring.md](native-authoring.md).
Python retains the native document authority; schema/required-feature validation
precedes `.isimpa` opening. Versioned native templates and strict command DTOs
cover initial geometry and actors. Save acknowledges the modern revision; legacy
export is a separate copy. Immutable saved AssetRefs and delta recovery reference
verified bytes, preserving unknown optional data and original imported assets.
No polygon-aware SPPS capability is advertised by this implementation.

## Approved native comparison semantics — 2026-12-03

[Decision 0041](decisions/0041-native-comparison-rules.md) is the comparison
contract for A04/S01, B4 and B5. Python must evaluate eligibility per quantity,
matched observation and actual frequency selection, distinguishing supported
differences, contextual comparisons and unsupported operations with reasons.
Expected input changes must not be blocked by equality checks on complete input,
source-asset or geometry hashes. Establish compatible measurement supports,
calibration, weighting, summation, time/window/bin conventions and derivations.

Shared queries and report/export definitions retain A/B run identities, common
coverage and correspondence, exclusions, transformations/normalization, quality
and provenance. Missing values remain unavailable. This approval specifies the
planned native boundary; it changes no current wire schema or runtime capability.

The bounded native implementation now adds scenario, captured-inspection, comparison
and report DTOs/commands to the generated wire schema. The `native-study-v1`
required feature preserves all cases, run evidence, definitions and checksummed
report HTML in `.isimpa`; see [Decision 0042](decisions/0042-native-scenarios-inspection-comparisons-reports.md).
Historical approval-only paragraphs above retain their original scope.

## Polygon measurement contract — 15 December 2026

`SurfaceSampling` carries `estimatorId`, algorithm version, physical domain and
cell areas, and parent raw-face indices. A scalar dataset has one value row and
`sampleId` per measurement cell. Optional `sampleGeometry.sampleIndices` maps
each display triangle to that row; drawing pieces are not additional samples.
Cell centroids are area-weighted over the retained pieces. Tables, CSV, spatial
comparisons and reports use the physical rows; rendering expands them only at
the final drawing boundary.

`MethodCapability.receiverEstimators` declares native support. Requested v1
SPPS sampling is rejected before meshing if the executable lacks it. Captured
XML/raw outputs and `.isimpa` required-feature negotiation retain the definition.
Explicit upgrades are undoable and require a new run. Classical theory retains
its own declared sampling contract. Details and qualification limits are in
[Decision 0056](decisions/0056-polygon-receiver-sampling-v1.md).

## Calibrated direct point fields

[Decision 0057](decisions/0057-coherent-direct-point-field.md) adds scenario-owned
`SourceProcessing`, `DirectSettings` and `DirectView`. Processing declares model,
RMS reference distance/level or exact complex response, reference travel,
gain/delay/polarity and named stable signal identity. Complex CSV text/name/hash
remain retained. An ideal model requires explicit consent.

`BandAxis.bandwidth = discrete` with `basis = discrete_frequency` means exact
tones: centre equals nominal frequency; edges and standard/edition are null.
It does not mean an EN octave band or authorize broadband integration. The
shared decoder validates shapes; the Python authority validates semantics.

The complex point-transfer channels are float arrays `[frequency]`, in RMS
Pa per unit RMS input. Their pressure validity and optional `phaseValidity`
mask are separate: zero complex pressure is known while its phase is undefined.
Map scalar arrays remain `[physical sample, frequency]`; `samplePositions`
records actual point coordinates independently of polygon drawing geometry and
cell areas. Total direct mean-square pressure is Pa² with reference 4e-10 Pa².
Phase is degrees per named input; independent inputs have no combined phase.

All jobs use the shared frozen capture, serial supervisor, cancellation,
progress, checksum adoption, trusted replay and recovery path. Direct jobs use
the installed hashed Python/NumPy kernel; study-provided scripts are not replayed
on trust alone. Source/medium/coherence changes participate in input summaries.
Inspection definitions retain compatible dataset identities, unwrap choice,
frequency marker and auto/manual magnitude mode. `.isimpa` negotiates the new
required features; legacy export blocks source-processing loss.
