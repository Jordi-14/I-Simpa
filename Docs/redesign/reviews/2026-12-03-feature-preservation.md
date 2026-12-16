# Feature-preservation review of the current workbench

Date: 2026-12-03 (Europe/Madrid). Scope: the user's **step 1 only**—review the
current build, preserve legacy/agreed features, correct blocking interface
regressions and record remaining work. Desktop packaging, additional solvers,
CAD-update implementation and polygon-sampler work are outside this change.

## Current implementation update

The later authorized connection work is documented in [native feature connections](../native-feature-connections.md) and [Decision 0044](../decisions/0044-native-completion-connections.md). The JSON ledger now reflects those implemented subsets. The original review below records the starting gaps; it must not be read as a claim that every one is still unbound. Full acceptance remains open and no required cases were removed.

## Finding

The native integration is a useful, working subset of the reviewed HTML design.
It is **not yet feature-complete against I-Simpa 1.4 or that design**. Existing
features are requirements even when their native controls are disabled or absent.
No capability has been approved for removal. A preserved XML field or archive
member is not the same as a usable editor or a readable result.

The [35-family ledger](2026-12-03-feature-preservation.json) records current
native destinations, the corresponding HTML destination, outstanding operations,
246 required child checks, legacy sources and task owners. These are requirements,
not 246 executed tests. The [source inventory](2026-12-03-legacy-ui-inventory.json)
records 273 de-duplicated menu/context/property registrations in 125 inspected
files, plus 10 known dynamic/multiline registrations needing runtime review.
Runtime Python/plugin registrations and full stock-GUI behavior remain separate
work; the source scan is not an exhaustive runtime command inventory.

## Features that must remain in the native implementation backlog

| Area | Concrete remaining work | Preservation boundary |
| --- | --- | --- |
| Geometry and model tools | Legacy 3DS/PLY/POLY/STL intake, scene export variants, safe revised-CAD reconciliation, groups/membership, normal correction, focused editing, snapping/measurement and richer views. | Initial DXF/CAD-layout intake is not Update geometry. Preserve material/actor/reference lineage and historical geometry. |
| Acoustic inputs | Full material metadata/transmission/user libraries, direct per-band source/noise editing, receiver aiming/directivity/noise, scene-bound receiver authoring, fitting zones, volumes and atmosphere/environment editing. | Existing imported values and unsupported objects stay visible/inspectable and retained. An unsupported industrial calculation must remain blocked. |
| Methods and preparation | TCR/classical, advanced SPPS flags/outputs, editable meshing constraints/topology/quality and actual mesh inspection. | Eight editable SPPS settings do not cover the old method editor. Stored advanced options must be inspectable. |
| Results and analysis | Historical report catalog/refresh/aliases, remaining RECP/RECPS/GAP/GABE/CSBIN/RPI/PBIN operations, selected-cell charts, configurable derivations and remaining metrics, surface/time/particle/ray/intensity playback. | Integrated SPL and point-response metrics do not replace all old result types. Keep original files and explicit unavailable readers. |
| Study and application tools | Imported reference comparisons, parameter studies, supported Python/tools/extensions, preferences/localization/help, side docking/split views and installed window/device behavior. | Real scenarios/comparison/reporting do not close these separate requirements. |

The ledger names individual format/property/metric variants rather than treating
one successful example as an entire family's completion. Existing backend
contracts and prior qualification evidence are retained; none is silently reset.

## Interface regressions corrected during this review

- **FPV-01 — Invisible imported objects.** Native Project structure omitted fitting
  zones, acoustic volumes and project settings while preserving their XML. They
  now have visible categories and a read-only stored-property inspector. This
  does not add fitting/subdomain execution support or fabricate 3D geometry.
- **FPV-02 — Hidden imported properties.** Receiver direction/noise/directivity,
  material transmission/reference/physical fields and other retained properties
  were absent from their narrow editors. A collapsed stored-value table exposes
  the fields supplied by the existing snapshot, without claiming they are editable.
- **FPV-03 — Hidden inherited method options.** Native Calculate exposes eight
  editable SPPS settings. Other retained options now have a collapsed read-only
  table under Method settings. Their values are not defaulted or changed by review.
- **FPV-04 — Context actions lagged behind the toolbar.** Copy/Delete remained
  disabled in the native context menu despite existing actor commands. They now
  use those same guarded bindings; protected surfaces remain excluded.
- **FPV-05 — Unapplied-input loss.** Global project Undo intercepted text-field
  Undo and could replace editor state. Text-field Undo stays local; project Undo
  and material assignments now require pending native input changes to be applied
  or discarded first. Closing a panel reviews its owned draft; resetting layout
  keeps panels with pending edits open. Unsupported object coordinates remain
  read-only in the selection worksheet. The review does not change the command
  history model.
- **FPV-06 — Report drafts could be replaced.** Choosing another saved report or
  New report could replace unsaved notes/settings. Switching now offers Save,
  Discard or Keep editing. Merely opening an untouched new report is no longer
  treated as an edited draft.
- **FPV-07 — Misleading destinations.** Empty-project Save/Save as are disabled;
  Compare's View menu excludes panel destinations that are not mounted there.
  The existing comparison ribbon keeps its actual run-history route.
- **FPV-08 — Historical result ambiguity.** An empty native result catalog now
  explains that legacy report-file browsing is unconnected and identifies
  File → Original imports. It does not imply the old results were discarded.

Unsupported actions remain in the inventory. No silent replacement with dummy
calculations, removal of formats or accepted feature retirement accompanies these
fixes. The original HTML design remains available as the reference at `?design=1`.

## Fresh evidence and remaining acceptance

The [corpus check](../gates/feature-preservation-corpus.json) opens all 10 original
projects without launching a solver. Tutorial 1 and Industrial survive `.isimpa`
save/reopen with exact entity properties and unchanged historical report members.
Every original file retains its recorded SHA-256. Industrial retains two fitting
zones and three volumes; its unsupported active-zone calculation is blocked with
a reason. Tutorial 1 contains archived report data but produces no native-web run
catalog entries: this is direct evidence of the historical-reader/catalog gap.

The isolated browser walkthrough and screenshots are recorded in
[the review gate](../gates/feature-preservation.json). Review uses copies rather
than editing the user's active theatre. Remaining requirements include the
representative stock-UI engineering sessions, measured usability comparison,
physical devices/monitors, technical platform/scope review and the user's explicit
acceptance of the exact candidate. None is inferred from this agent review.

**Step 1 is a completed review deliverable; A07 and full native feature parity
remain open.** Native binding/qualification work belongs to its existing task;
not every missing decoder must be implemented merely to record the design.
No desktop package or additional calculation engine is started by this phase.

Final evidence: TypeScript and the 1,746-module production build passed;
27 browser checks and 51 existing wire/lifecycle contracts passed. The native
backend and schema match the prior phase manifest and were not changed/restarted.
No new solver run was submitted. The primary session retains identical input
properties, scope, scenario, dirty state and all 11 run IDs.

## Follow-on native implementation

The user requested correction of all remaining entries after this review.
[Decision 0043](../decisions/0043-native-feature-connections.md) and
[the current implementation report](../native-feature-connections.md) supersede
the earlier unbound/read-only descriptions for the specifically connected
subsets. Full checklist correction and acceptance remain open; the source
inventory and every unimplemented requirement are retained.
