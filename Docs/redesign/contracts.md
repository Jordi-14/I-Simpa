# A04: application contracts and ownership

Contract version 1 lives in `src/workbench/isimpa_workbench/contracts.py`.
It uses only Python's standard library; the native Qt candidate is an adapter.
No scientific algorithm is being replaced. The legacy engine executables and
their on-disk inputs remain the numerical boundary.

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
are submitted to the coordinator as proposals. Production toolkit selection is
pending A05 evidence; no parallel production frontend is promised.

## Completion boundaries

A04 establishes implementable contracts; it does not certify production bindings.
A05 requires real project/edit/undo/run/result/save/reopen evidence. A06 requires
an evidence-based hosting/toolkit decision. Task and beta gates remain open when
required platform, graphical or human evidence has not been obtained.
