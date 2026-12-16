# A07 browser register — WB-A07-C2

Date: 2026-12-01 (Europe/Madrid). State: browser design candidate ready for review;
**formal A07 remains pending**. Reviewer: agent source/browser/file-I/O review.

This register reconciles the 35 legacy families against actual browser destinations.
“Interactive” describes implemented frontend behavior. “Unavailable state” means
that its native dependency is explicit and original data is retained; it does not
mean a decoder, solver or native writer has been implemented. Shared successful
preview/editor flows and unavailable/error variants are reviewed together. This
is not a 35-family native parity or representative-user acceptance claim.

[Decision 0023](../decisions/0023-browser-a07-completion.md) records the boundaries;
the [walkthrough](../browser-a07-walkthrough.md) gives test steps. Current source
and standalone hashes, fresh checks and carried history are authoritative in
the [verification manifest](../../../../web-prototype-v2/qa/verification.json).

| Family | Browser destination and completed design work | Remaining dependency / qualification |
| --- | --- | --- |
| P01 Simple room | File → New; protected rectangular room or empty/import start; no fabricated actors. | Native binding and ordinary-user session. |
| P02 Project lifecycle | File → Open/Save/Recent; complete portable studies, conflict/recovery and bounded native archive projection. | Full edited native writeback and archive semantics. |
| P03 Undo/Redo | Shared model edits, bindings/holes/groups, variants and reviewed CAD transactions. Captured runs stay immutable. | Every later native command. |
| P04 Geometry import | Reviewed DXF; Geometry tools reads PLY/STL ASCII/binary and static 3DS mesh geometry with units/frame/material/role review. POLY/unsupported content has unavailable/retention states. | Exporter variants, non-geometry metadata and remaining native parsers. |
| P05 Geometry export | Actual PLY/STL/geometry JSON; selected/all surfaces. MAT.PLY/POLY/MESH/NFF/BIN/ASC have explicit unavailable native writers. | Native formats and qualified round trips. |
| P06 Scene replacement | File → Update geometry; retained/new/changed/ambiguous, split/merge parent choices, front/rear conflicts, removal/cancel/Undo and original-byte reports. | External exporter matrix and native semantics. |
| P07 Hierarchy | Tools → Groups and tree drag/drop; empty/nested groups, membership, rename, ungroup and explicit empty-group removal. | Native hierarchy serialization; user review of mixed-family/path conventions. |
| P08 Views | Cube, projection, sections, wire/grid, face-side display; named camera views and fixed-eye interior look. | Collision-aware navigation/native debug displays and physical input. |
| P09 View export | Current Model PNG and custom-width PNG/JPEG via Named views; section stamps and restored camera/renderer. | Other native output formats/host clipboard qualification. |
| P10 Groups/normals | Display normal arrows; protected reviewed winding reversal; geometry diagnostics and reviewed duplicate removal. Native repair is explicitly unavailable. | Native automatic weld/hole repair/remeshing and export qualification. |
| P11 Assignment | Front/rear assignments, bulk edits, update preservation; captured used-material definitions do not follow later catalog edits. | Effective engine binding and native writeback equivalence. |
| P12 Material libraries | Browser editor plus Library management JSON import/export, duplicate/edit, replacement and reviewed in-use removal. Native CATT/Odeon originals retained without forged coefficients. | Native library decoders/database semantics. |
| P13 Spectra | Source/noise editors and Library management save/import/export/duplicate/remove/interpolate, retaining missing values and copied-source ownership. | Native database/export details and source calibration. |
| P14 Source creation | Manual/place/line/import, aim/transforms/activation; common Create inventory and tree shortcuts. | Native coordinate/provider qualification. |
| P15 Source assets | Actual XHN projection; opaque GLL/SPK original bytes; signal buses and ordered additional processing requests. | Qualified decoders, manufacturer processing/calibration and coherent evaluation. |
| P16 Point receivers | Create/array/coordinates/transforms and complete browser direction/target editor. | Native orientation/export validation. |
| P17 Receiver properties | Omni/directivity intent, vector/point/linked orientation, missing-target repair and existing noise inheritance. Unprojected native directions are not misrepresented as recovered. | Qualified directional channels and native adapters. |
| P18 Surface receivers | Authored polygons, scene-face bindings/offsets and independent exclusion loops; actual sampling/geometry/cell clipping, broken-reference rebind/detach. | Native crossing/intensity estimator and binding/holes export. |
| P19 Fitting regions | Cuboid or actual closed scene-bound region, inside point, alpha/lambda/law, activation and guarded conversion/detach. Industrial example is interactive. | Native diffusion/transmission evaluation and industrial-user session. |
| P20 Air volumes | Automatically detected/named Spaces; legacy associations use actual enclosures. Unique CAD lineage carries Space noise/name; ambiguous changes require review without averaging. | Full native volume semantics and user validation. No manual phantom air Spaces. |
| P21 Environment | Supported shared atmosphere/noise plus separately stored wind/gradient/ground request and applicability state. | Native meteorology/ground implementation and science. |
| P22 Engine setup | Output-led methods, scope/bands, SPPS/classical native-option intent with checked source-UI defaults and clear capability states. | Python/C++ parameter mapping and real execution. |
| P23 Bands | 27 native third-octave bands, sparse/selected interpolation and nearest-value ends; CSV reference blanks are not zero. | Complete native exporter/query convention qualification. |
| P24 Meshing | Tools → Meshing; constraints/quality/topology/correction fields, stored request, unavailable mesh and failure/retry design. No fictitious element counts. | TetGen/process integration and mesh inspection data. |
| P25 Jobs | Serial queue, stages/logs, captured/current retries, cancellation/failure/interruption/reload, archive/remove; missing linked capture has its own unavailable state. | Native process/resources/checkpoints and OS recovery. |
| P26 Catalog | Tools → Result catalog; aliases/archives separate from immutable data, reviewed removal, retained native originals and missing-report references. | Native folder refresh/external actions and installed storage cleanup. |
| P27 Readers | RECP/RECPS/GAP/GABE/CSBIN/RPI/PBIN have explicit reader/unavailable/retention/download paths; unsupported values do not become datasets. | Real native reader adapters and versions/units. |
| P28 Tables/charts | Captured curves/tables, range/color, exact visible CSV/SVG/copy, time cursor and separately editable user-derived copies. | Native precision and host clipboard/format variants. |
| P29 Metrics | Captured scalar/energy views, invalid decay/noise-floor requests, STI/strength/directional prerequisites; no unsupported derived number. | Qualified estimators/calibration/standards and reference corpus. |
| P30 Spatial/time | Real clipped Plan/3D scalar maps; energy cursor/playback; optional 3D particle/intensity control examples stamped as bounds-only design fixtures. Native data stays unavailable until decoded. | Native trajectories, physical vector magnitude, pressure fields and convergence. |
| P31 Comparison | Scenarios, conservative scalar and relative-energy comparison; declared CSV references guard project/receiver/position/band and calibration meaning. | Full native physical/derivation compatibility, alignment and resampling policy. |
| P32 Expert tools | Bounded inspection console, explicit refusal of Python execution, retained extension/hook configuration and originals. | Native tools/elements/libsimpa/external-engine migration and execution policy. |
| P33 Panels/windows | Shared existing docking/float/window/resize/recovery, owner-aware modals and guarded drafts. Existing detached-source checks retained. | Physical monitor/window lifecycle, installed host and real devices. |
| P34 Preferences/help | Interface recovery, core readable colors/focus, zoom-equivalent layouts, backups and version-checked inactive-catalog cleanup; missing languages fall back to English. | Complete localization, platform settings/data GC and assistive/human qualification. |
| P35 Archives | Complete portable project metadata, references/derived tables/native intents/variants/material snapshots; original archives/assets/hash verification and recovery. | Native edited serialization, full relocation and installed interruption behavior. |

## Findings resolved by this pass

- Missing scene-bound region/receiver/direction/group/library design routes now
  have concrete editors and validation/recovery actions.
- Exclusions affect actual geometry, area and samples; they are not a visual mask.
- Bound transforms cannot silently be overridden; a broken link retains its last
  geometry and remains reviewable. Native fitting/air-volume meanings stay distinct.
- Catalog aliases, derived edits and unavailable metric requests do not rewrite
  raw captured data. Used material definitions are captured independently.
- CAD material conflicts include rear finishes. Space properties transfer only
  through unique lineage; other topology changes retain prior values for review.
- Native-only operations do not fabricate successful geometry, mesh, numerical
  metrics, trajectories, calibrated pressure or room audio.
- Applied editor changes are distinguished from unapplied drafts; explicit Cancel,
  stale-input protection and close/keep-editing behavior are exercised.
- Long action rows wrap, sticky headers reserve scroll space, and the viewport bar
  cannot shrink behind the canvas. Core small-text tokens meet 4.5:1 on pale UI
  surfaces; this is not a full graphics/WCAG certification.

## Evidence still required outside this agent browser pass

1. Measured stock-UI baseline and representative ordinary/industrial sessions.
   No participant, assistance, improvement target or completion score is invented.
2. User acceptance of WB-A07-C2, with conditions tied to the exact manifest hashes.
3. Technical review of minimum OS/package/host/transport targets, scope and effort;
   browser intent types are not the qualified S01/Python engine contract.
4. Native parser/writer/engine/extension binding and scientific validity through
   the separate task gates; unavailable UI is not native feature parity.
5. Physical trackpads/mice, monitor changes, installed focus/accessibility and
   performance. Headless measurements are observations, not a threshold pass.

A07 remains pending. Earlier WB-A07-C1 hashes/counts stay historical; they are not
silently relabelled as fresh C2 results. The latest manifest records exactly which
suites were run and which evidence is carried.

## Pinned C2 evidence before local fitting-demo correction

- Production single-file build and TypeScript passed: 1,699 modules.
- Fresh checks: **317 across 15 suites**; 1,004 separate planning-consistency
  checks passed. The manifest distinguishes fresh checks from carried history.
- Standalone: 2,048,997 bytes, SHA-256
  `e757ffead08cc105c79ded2fa5eb28f5f05df8cd1bf9d5ec759f2f7632d2b433`.
- Source inputs: 97 files, manifest SHA-256
  `235d7a09945c48abf95117d291413a71c46c67579375878ad287d6d792230202`.
- The complete 23-check lifecycle rerun passed. An earlier pointer attempt left
  the demo guide covering Inspect results; the issue was not reproduced in the
  complete rerun. This supports a candidate, not an installed stability claim.
- Offline checks exercise actual downloads, reports and portable reopen without
  development hooks. No native/scientific/user/platform gate is promoted.

## Local fitting-demo correction

The current industrial example uses a local 8 × 4 × 3 m independent fitting
region, with schematic renderer-only equipment. Existing saved studies stay
unchanged. 37 model contracts and the production build passed for this correction;
previous browser suites are carried, not freshly rerun. Current build hashes are
in the verification manifest; the preceding pinned hashes identify the earlier
whole-hall example.

## Fitting spectra / echogram discoverability feedback

Selected-band numeric interpolation is now available in the fitting editor. A
captured Echogram is reachable beside mapping SPL quantities and switches to
point receivers automatically. Six focused browser checks and the production
build passed; prior wider suites remain carried evidence. Exact current hashes
are recorded in the verification manifest.

## Broader result discovery review

The secondary chart inspector now follows captured output/band availability.
104 rendered-component, routing and capability contracts cover 31 supported
output combinations over three receiver domains, five unsupported-output states
and six advanced design views. Build passed; earlier pointer/offline evidence is
carried. Decision 0023 records findings and boundaries; the manifest pins this
revision.

## Shared frequency capability implementation

Decision 0024 is implemented with one shared band selector and method-specific
effective coverage. The latest manifest pins the build and six fresh suites;
previous offline and broader UI checks remain carried. Standard frequency
definitions do not qualify native engine physics or extend the legacy grid.

## Linked echogram inspection — Decision 0025

The saved EASE-path example links peaks, routes and surfaces, with optional Haas
and one complete-path face/group exclusion control. Energy-only plots retain
their separate semantics. 176 fresh checks across six suites and the production
build passed, including real portable I/O and local-only standalone behavior with
HTTP/HTTPS blocked. The exact build/source/evidence hashes are in the manifest.
Accumulated development/network-emulation profiles stalled around reload; final
checks passed in clean profiles. No installed stability, native tracing, scientific
or formal A07 acceptance is claimed.

## Continuous workflow review and screenshots

The 13-screen agent review covers the theatre's continuous browser workflow and a
separate imported EASE-path reference. 34 interaction checks and 39 contracts pass.
Original captures and two CAD revisions survive scenario edits and complete file
reopening; the saved report definition is retained. The review found and fixed
incorrect data-source badges, an unsuitable path-only inspection destination and
responsive hiding of menu commands. `qa/workflow-review-summary.json` records
exact scope and evidence; the workspace gallery includes the reviewed demo file.
Native run/writeback and S01/Python authority are not established by this pass.

## User selection finding WR-04

The user reported unintended plane-selection accumulation during this review.
It is corrected consistently across viewport clicks, Project structure, named
sets and Choose behind: plain replaces, Command/Ctrl explicitly toggles/adds,
Shift removes, and plain versus modified frames replace versus add. A partial
group extends as a whole; a fully selected group toggles off. Twenty-one targeted
pointer/gesture checks passed without modifying project inputs. New screenshots
14–15 document the fix and supersede the older click-adds hint in earlier review
captures. The combined review now records 55 browser and 39 contract checks, with
15 screenshots. No native/scientific/platform/A07 task state is promoted.
