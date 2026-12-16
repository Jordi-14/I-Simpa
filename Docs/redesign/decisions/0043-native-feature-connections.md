# Native feature connections after the preservation review

Date: 2026-12-03 (Europe/Madrid). Status: implemented subsets with scoped evidence;
**full native parity and A07 acceptance remain open**.

The user requested correction of the whole feature-preservation checklist.
Implementation now addresses missing native functionality as well as interface
regressions. No feature removal, desktop package or numerical-equivalence pass
is inferred. Decisions 0001, 0036–0037 and 0041 remain authoritative.

## Shared application boundary

The Python authority now provides strict `workspace.query`, `workspace.apply`
and `workspace.run` commands. Reports carry typed columns/rows, original asset
references and optional actual geometry. Mutations use existing document/scenario
history, revision checks and checkpoints. Inspector fields remain explicitly
read-only when their operation is unsupported or their value is computed.
Optional undefined object arguments are omitted before wire validation; array
holes and invalid numerical values are still rejected.

Native input editing now includes source band power, point receiver noise and
direction, project/environment values, material transmission/loss/physical/reference
and display fields, fitting spectra/bounds, volume properties and supported
advanced SPPS flags. Editing a source band creates an owned native spectrum and
retains attenuation. Material library import supports JSON and bounded native
CATT/ODEON layouts, with retained original bytes and one Undo.

## Geometry and acoustic objects

Geometry intake now decodes static 3DS mesh geometry, ASCII/binary PLY/STL,
supported POLY/MESH/NFF/ASC and native BIN scenes. Export writes PLY/MAT.PLY,
STL, POLY, MESH, NFF, BIN, ASC and geometry JSON. Units are explicit. Unsupported
POLY holes/external node dependencies and non-mesh 3DS data are not invented.
Original geometry bytes are retained under their own names.

Revised geometry has a staged preview, source hash/current-revision guard,
source identities, candidate parents and explicit material choices for merges.
Non-DXF row numbers are not persistent identity. Unique matched surfaces retain
UUIDs and material properties; split lineage and removed definitions are recorded.
Scene-bound references that cover full matched groups are remapped; ambiguous or
partial unmatched references block Apply rather than silently moving a receiver.
The update is undoable and historical captures remain unchanged.

Commands also connect native group paths, scene receiver creation/rebinding,
receiving-polygon edits with shared planarity completion, normal reversal,
duplicate-triangle removal and protected geometry transforms. Native views regain
selected normal arrows, aiming guides, face/line/grid controls, split views,
selection fitting, saved camera poses, interior inspection and image export.

Active fitting regions now export native alpha/lambda/law tables and transparent
mesh partitions. Cuboids add virtual boundaries to the calculation mesh; scene
regions retain their bound faces. Tetrahedral region ownership uses actual
geometric containment. Overlapping incompatible regions fail preparation.
Sources can be inside or outside; a real run demonstrates this path. This is the
existing SPPS fitting formulation, not a new propagation or polygon sampler.

## Engines, results and expert tools

SPPS exposes its existing advanced options. Direct-only captures retain distinct
quantity IDs/labels and cannot produce reverberant parameter estimates. D50 and
centre time join the existing energy-response derivations; unsupported stage,
strength, STI or directional prerequisites do not produce fabricated values.

The compiled classicalTheory engine now runs through the frozen native job
supervisor with fresh geometry preparation. Original classical tables and
Direct/Sabine/Eyring maps are accessible in Result catalog; integration into every
single-run/comparison/report presentation remains incomplete.

The new catalog exposes archived and current native files, original hashes and
downloads. GABE/RECP/RECPS/GAP tables, CSBIN geometry/time records, RPI vectors and
supported PBIN ABI layouts are decoded as actual data. Recorded vector/particle
views have time/playback controls and explicit display scale; no trajectories,
pressure phase or physical vector magnitudes are synthesized. UI previews have
budgets while original downloads retain full data.

Python utilities run separately and stage model edits through validated commands.
The existing `libsimpa` extension builds/imports on the current Intel Mac and is
available to utility execution. This does not qualify every legacy UI hook,
custom element or toolkit-dependent extension.

## Evidence and limits

See [the connection report](../native-feature-connections.md) and its gate record.
The existing preservation ledger is still the requirement list. Its 246 checks
must not all be relabelled passed from a handful of workflows. Remaining gaps
include non-mesh/texture/exporter variants, partial CAD bindings and repair,
complete reusable spectrum/directivity/library operations, complete legacy
post-processing/plot/catalog operations, GUI-dependent extensions/localization,
physical devices/platforms and representative old/new UI sessions.

This decision records meaningful working native increments. It deliberately
**does not declare that every checklist item or step 1 is complete**.
