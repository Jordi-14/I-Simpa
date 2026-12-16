# Native project authoring and portable studies

Implemented 2026-12-02 (Europe/Madrid). Scope: the bounded local web/Python/SPPS
workflow. Production design, scientific, stock-GUI and four-platform acceptance
remain separate gates.

## Outcome

The reviewed Model / Calculate / Results frontend now connects project creation,
initial geometry import, actor creation/import, real calculations, portable
`.isimpa` persistence and working-input recovery through the existing Python
document authority. This replaces unavailable bindings in those specific paths;
it does not introduce another editable project model or redesign the workspaces.

Use File → New project for an empty document or a simple rectangular room.
File → Import room geometry accepts the initial supported acoustic DXF subset
into an empty document. A units/classification/3D review precedes the single
undoable geometry-and-receiver import. Open and nonmanifold edges appear in red.
This is initial intake, not the revised-geometry reconciliation of Decision 0001.

Create and the matching tree shortcuts share one source/line, point/array and
triangle/quadrilateral receiving-surface creator. Native properties, material
assignment/coefficient editing, duplicate/delete and Undo/Redo use stable IDs.
Source layout CSV, absolute sound-power CSV and native XHN balloon imports retain
their original bytes and become real engine inputs. Unsupported roll, arbitrary
manufacturer formats and unknown source models are rejected rather than ignored.
Only bands supported by all enabled source spectra/balloons reach native SPPS.

Source and material drafts must be applied or discarded before saving/running.
Calculation drafts participate in Save/Discard/Cancel when changing projects;
Save and Run commit supported calculation edits atomically. Working checkpoints
contain committed commands, not half-completed form drafts.

## Persistence contract

Decision 0036 now has a native implementation: `.isimpa` is a ZIP container with
root `manifest.json`, format `org.isimpa.project`, schema version 1, required
feature names, project/scenario IDs and logical-member records pointing to
SHA-256-addressed objects. The native XML remains authoritative. Version/feature,
size/path/hash/identity validation precedes opening. Future schemas or unknown
required features fail safely. Optional unknown manifest/member fields and opaque
container files survive supported edits and saves.

The container retains geometry, groups, CAD and receiving-polygon metadata,
source/directivity assets, native input settings, immutable run captures and raw
outputs. Imported legacy `.proj` bytes are retained separately, unchanged, and
are downloadable through File → Original imports. `.isimpa` does not expose a
legacy `projet_config.xml` at the outer level; changing its suffix is not export.
Atomic staging and verification precede replacement. Saved AssetRefs resolve to
immutable snapshots even when the managed Save slot is updated.

Normal Save and Save As acknowledge a modern study save point. Explicit legacy
export uses `legacy_1_4_core_inputs`: it blocks polygon footprints that cannot be
represented faithfully by native legacy rectangles, and warns about workbench
annotations that an old GUI may drop. An export never clears modified state or
replaces the modern Discard target. Core input readability is tested; the full
COMP-01–12 stock-GUI/platform round trip remains unqualified.

The native opening path offers only `.isimpa` and `.proj`. `.isimpa-study` remains
historical design-lab material, with synthetic origin, outside native production
Open/Save. Retained prototype fixtures have not been relabelled as real studies.

## Recovery

Atomic delta checkpoints reference a verified immutable base and content-addressed
changed XML/assets. This avoids recompressing large archived runs on each edit.
Recent projects and the latest/previous checkpoints have explicit UI destinations.
Restart restores committed working inputs, IDs, captured runs and truthful dirty
state. Discard restores the last successful modern save, including after restart.
Checkpoint failures keep successful in-memory edits and report session-only
storage; they cannot claim durable recovery.

## Verification and limits

Evidence: [native authoring gate](../gates/native-authoring.json) and
[reproduction guide](../native-authoring.md). Actual browser flows cover new room,
DXF/source/spectrum/balloon imports, actor batches, material assignment, real
fresh-mesh SPPS, native maps, download/reopen, protected originals, unsaved forms,
recent projects and recovery. Laboratori migration preserves all input properties,
physical geometry, seven runs, their captured identities and raw report members;
an independent service decodes the saved file's result buffers.

The current polygon estimator is still the declared covering-grid calculation
with parent-cell display clipping. Decision 0037's polygon-aware crossing/actual-
area sampler is separately pending. This change does not modify SPPS physics,
implement arbitrary CAD editing/repair, revised-room reconciliation, full scenarios,
advanced fitting/volume creation, every import format, comparison/report parity,
native desktop packaging, or close A07/A06/scientific/platform gates.
