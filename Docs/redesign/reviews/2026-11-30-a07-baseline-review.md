> Historical C1 review. Current browser coverage is [WB-A07-C2](2026-12-01-a07-browser-register.md), dated 2026-12-01. The gaps/counts below describe earlier revisions unless explicitly followed up. Formal A07 remains pending.

# A07 candidate baseline and legacy-workflow review

Date: 2026-11-30 (Europe/Madrid).
State: **candidate baseline; A07 remains pending**.
Reviewer: agent source/document/evidence audit. This record is not a measured
representative-user session, a native-engine run or a platform qualification.

## Baseline identity and evidence boundary

Candidate **WB-A07-C1** retains Model | Calculate | Results, comparison inside
Results, global Calculations activity, protected geometry, user-controlled panels,
complete portable Workbench studies and the compact information hierarchy.
Ordinary design review continues in the web prototype. Production authority stays
React/Three.js → Python services → existing C++ engines under Decision 0002.
The candidate [component and interaction baseline](../design-baseline.md)
records exact current tokens, density, controls, workspace/panel responsibilities
and navigation from CSS/source. It is published for review, not accepted/frozen.

At the beginning of this review, `web-prototype-v2/qa/verification.json` identified
the 2026-11-30 trackpad-demo revision:

- Standalone SHA-256: `6ca8b04cb1eca86c6e902527497a4b84023a7749053ea440fc18e9b233fa8521`.
- Source-tree SHA-256: `6392c67674a8171cc06659cb17242c15e3179e3a3242a143cf38be9d62ccf53d`.
- **45 checks run on that revision**, covering trackpad paths, right-click/orbit
  and offline operation. **1,082 historical suite assertions** are retained;
  they are not 1,082 fresh passes against this candidate.

The integrated **WB-A07-C1** candidate is now pinned to:

- Standalone SHA-256: `2855aeef48063059ce9a9a1237a55a8cfd49e206471fde0bc582de9fb109c97c`.
- Source-tree SHA-256: `6875006e288df6cafd63e4c50a3db9d9cdde4614318f62997e908b9abf7da3cd` (73 source/build inputs).
- **132 fresh checks across seven suites**: jobs 12; responses/reports 19;
  portable-study contracts 30; broader calculation interactions 28; recovery and
  report drafts 8; production offline/file I/O 12; existing lifecycle regression 23.
- **1191 historical suite assertions** in the manifest, including carried
  evidence. This is not 1191 fresh checks against the candidate.

TypeScript and the production single-file build pass (1,672 modules). The
verification manifest separates fresh and carried evidence and identifies the
exact build. Tests use synthetic/design-fixture outputs, not native engines.

The full-UI matrix and 35-family inventory remain useful discovery records, not
proof that every command has been audited. P08's older text saying sections are
missing is superseded by Decisions 0016–0019. Decisions 0013–0020 document completed
browser lifecycle, compact information, guide usability, section controls and
trackpad-demo work. That progress must not be redone merely because an older
checklist said “not run”.

## Design-readiness reconciliation

| Item | Browser evidence available | Remaining condition | Gate state |
| --- | --- | --- | --- |
| DES-01 | Published WB-A07-C1 component/interaction baseline from current CSS/source; one three-workspace shell, compact controls/help and shared docking/selection. | Bind final manifest revision; user, contrast/text-size and remaining editor-state review. | partial |
| DES-02 | Real browser room creation/import/material edits/source and receiver creation, synthetic run/results, scenarios, CAD update, complete save/reopen and recovery. | Industrial fitting-zone workflow remains missing. Report/job-recovery and six advanced cases have current browser evidence; remaining full workflows still need review. | partial |
| DES-03 | DXF units/frame/omission controls, retained/new/changed/ambiguous correspondence, explicit parent lineage, cancel/stale/lock/Undo; real theatre revision browser record. | Dedicated acceptance for conflicting merge/split/removal/ambiguity cases and supported exporter matrix; production/native semantics separate. | partial |
| DES-04 | Empty project/results, missing values, invalid geometry/material/source input, unavailable method, incompatible comparison, stale room preview, storage failure/conflict and protected native projection. | Queue/failure/interruption/log/retry and reload have current checks; full legacy-state and human review remain. | partial |
| DES-05 | Keyboard menu/focus checks, source/worksheet/analysis detached windows, section keyboard editing, responsive controls and synthetic trackpad paths. | Complete keyboard task script, text scaling/contrast, minimum layouts, physical Mac/Windows trackpads, mice and monitor changes. | partial |
| DES-06 | Scoped owner feedback exists: Model/source creator/demo accepted as working directions; concrete clutter, guide and trackpad findings recorded. | Legacy baseline measurements, representative ordinary/industrial users and agreed comparative criteria have not been collected. | not run |
| DES-07 | Reproduced full-UI defects and scoped fixes recorded in prior reviews; data-loss/false-meaning guards have supporting checks. | Reconcile all outstanding findings, owners and severity against final candidate; required workflow gaps remain open. | partial |
| DES-08 | Accepted language/authority boundaries, native compatibility cases, platform lanes and planned EP/scientific scope documented. | Minimum OS/architecture/distribution/package targets, effort/risk review, essential typed future input/result/error seams and real capability mapping. | partial |
| DES-09 | The user has reviewed concrete Model, source and lifecycle behavior and requested refinements. | Explicit acceptance of the final integrated baseline and remaining conditions; scoped positive feedback does not accept all DES items. | review required |

“Partial” means supporting design work exists. It is not a qualification pass.
Automated browser checks cannot supply missing human or native evidence.

## 35-family legacy coverage reconciliation

These are browser-design findings from the checked source and recorded evidence.
Every family retains production/native qualification work. For A07, the requirement
is a reachable design and clear input/result/error meaning; read-only fixtures or
labelled mocks can supply that design review. Implementing every native parser,
exporter, writer or scientific backend is not a prerequisite for A07. Native
bindings and qualification retain their later gates. See `legacy-parity.md`
for original entry points and required proof; expand format/property variants into
individual acceptance cases before claiming complete parity.

| Family | Present browser foundation | Remaining legacy work / review condition |
| --- | --- | --- |
| P01 Empty/simple room | New empty or protected rectangular room; example projects. | Native binding and full ordinary-study review. |
| P02 Open/save/recent | Workbench portable studies and local projects; bounded native projection with original bytes. | Edited native `.proj` writeback, all archive semantics and native historical datasets. |
| P03 Undo/Redo | Shared edits, arrays, assignment, paste, geometry update and lock guards. | Full future command/property coverage and native semantics. |
| P04 Geometry import | Actual reviewed ASCII DXF route. | Legacy 3DS, ASCII/binary PLY, POLY, STL and their import/repair/approximation options. |
| P05 Geometry export | Model image export only. | PLY/MAT.PLY/POLY/MESH/NFF/BIN/ASC scene export and round trips. |
| P06 Scene replacement | Reviewed DXF revision, retained assignments/actors, explicit correspondence and recovery. | Exporter-specific qualification and dedicated split/merge/removed/ambiguous cases. |
| P07 Hierarchy/selection | Tree/search/saved selections, picking behind, worksheet and group labels. | Full hierarchy membership, reorganization, drag/drop and complete context-action inventory. |
| P08 Views/navigation | Orbit/pan/zoom, cube, true projection modes, split/window views and sections including diagonal planes. | Named cameras, first-person/interior modes, inside/outside-face handling and full mesh/grid display variants. |
| P09 View export | Live Model PNG, section stamp and result figures. | Custom resolution, required formats and complete captured context. |
| P10 Groups/normals | Layer/group edits and geometry protection. | Normal inspection/inversion, complete membership and topology repair. |
| P11 Materials assignment | Group/face/rear-panel assignment and Undo. | Effective engine binding and native save/reopen/update equivalence. |
| P12 Material libraries | Custom 27-band absorption/scattering/transmission/law/reference data and project colors. | Native CATT/Odeon imports, full database/shared-edit/replace/library semantics and all native fields. |
| P13 Spectra libraries | Source power/custom shapes/import/interpolation and room/Space/receiver noise. | Complete native database operations and effective export semantics. |
| P14 Source creation | Draft/manual/line/import/aim/transform/activation. | Full hierarchy/generation and native coordinate qualification. |
| P15 Source models | XHN data; opaque GLL/SPK bytes explicitly retained unresolved. | Qualified decoders, calibration/directional/time meaning and native evaluation. |
| P16 Point receivers | Creation/arrays/transforms/coordinates. | Full orientation and group-generation properties. |
| P17 Receiver properties | Noise inheritance/override. | Directivity and dynamic linked orientation, including broken-reference review. |
| P18 Surface receivers | Three/four-corner planes, inclined polygons, sampling and imported EASE domains. | Full scene-face binding, holes/offset/native resolution/mesh/export operations. |
| P19 Fitting zones | Loaded-zone position/dimensions/activation only. | Creation, scene-bound type, alpha/lambda/diffusion laws and band properties. Essential industrial workflow remains incomplete. |
| P20 Air volumes | Closed-boundary detection, named separate Spaces and statistical room properties. | Native/manual inside-point/face-set volumes, fitting conversion and full semantics. |
| P21 Environment | Shared temperature/humidity/pressure and noise. | Full atmospheric/meteorological/ground applicability and export. |
| P22 Engine configuration | Output-led approach selection, scope/bands/shared settings and preflight. | Complete TCR/SPPS parameter families, meshing controls and exact engine mapping. |
| P23 Bands | All 27 third-octave bands and sparse interpolation. | Native export/query semantics and complete variant inventory. |
| P24 Meshing | Geometry/open-edge diagnostics and CAD staging. | TetGen controls, quality/constraints/debug mesh, correction and failed-mesh recovery. |
| P25 Jobs | Existing frozen synthetic request/progress/cancel foundation. | Browser-supported journal/queue/stage/log/failure/interruption/restart/storage routes; final browser checks pending and real native process evidence remains separate. |
| P26 Result catalog | Persistent captured runs scoped to each Study. | Native folders/files/actions, rename/refresh/external access and full archived configurations. |
| P27 Result readers | Synthetic browser datasets; originals protected. | RECP/GAP/GABE/CSBIN/RPI/PBIN readers and their native actions. |
| P28 Tables/charts/export | Linked scalar map/spectrum/table and exact displayed preview CSV. | Browser-supported report/response CSV routes have current checks; full chart selection/edit/copy variants and native precision/units remain. |
| P29 Metrics/decay | Statistical Sabine/Eyring; synthetic scalar/energy response and browser-supported invalid decay/STI/advanced design-state examples. | Full supported metric/fit/validity/version/reference semantics and independent science checks. |
| P30 Spatial/time views | Clipped Plan/3D scalar maps and point energy echograms. | Native contour/time/particle/intensity animations, masks and estimator variants. |
| P31 Differences | Captured scalar side/overlay/difference with conservative correspondence guards. | Browser-supported relative synthetic energy-response overlay/CSV; measured/reference import and full physical/calibration/estimator/spatial compatibility remain. |
| P32 Extensions | Typed-looking command UI only. | Python console/hooks/tools/elements/libsimpa/external-code compatibility lanes and supported migration. |
| P33 Panels/windows | Shared detached/floating/resizable browser panels and layout recovery. | Physical monitors, platform focus/lifecycle and installed-host qualification. |
| P34 Preferences/help | Controls help, scoped display/layout and fixed trackpad-demo mapping. | Complete app/project preferences, language, app data, console/export/clear and device-qualified production controls. |
| P35 Archives | Complete Workbench ZIPs, browser-supported calculation journals/report definitions, retained unknown JSON/original native archives. | Native edited archive semantics, relocation/missing data and production interruption recovery. |

## Broader calculation workflow — browser verification

The new routes are integrated and exercised through real entry controls and file
I/O. The current seven-suite evidence above checks captured contexts, failed and
interrupted states, distinct retries, reports and advanced fixture boundaries.
This is supporting browser-design evidence; it does not establish a native,
representative-user, scientific or installed-platform pass.

| User entry point | Browser-supported design | Exact boundary / remaining qualification |
| --- | --- | --- |
| Global Calculations / Calculate Run | `calculation-jobs.ts` and `calculation-manager.tsx`: queue, preparation, demonstration mesh, running, output reading, complete/failed/cancelled/interrupted states, stage logs and log export. | Scripted executor only. Confirm completion/result adoption is atomic, failure accepts no dataset, queued cancellation is safe and navigation stays responsive. |
| File → Examples & lifecycle demo → Open calculation recovery example | Isolated `12×8×4m` room with two sources, one point receiver and one mapping plane, ready for ordinary output/recovery review. | The default theatre is unchanged. Review the compact example through the same Calculate/Results routes; it is not a workflow/quality preset. |
| Calculations → Recovery examples | Explicit preparation-failure, missing-output and interrupted cases from the captured current request. | These are deliberately invoked fixtures, not diagnoses of the user's geometry or actual solver failures. Verify their labels/location links and recovery actions. |
| Calculation record actions | Restart captured inputs versus Run current inputs, changed-input disclosure, archive/restore, reviewed removal and retained Results. | A restart creates a fresh job; no native checkpoint resume or changed-native-engine comparison is claimed. Verify both snapshot choices and deletion scope. |
| Reopen Study / portable file | Optional captured calculation journal and report definitions in Study; active records recover to Interrupted. | Check reload/export/reopen, project isolation and failures. Native process/OS interruption recovery remains later integration work. |
| File → Examples & lifecycle demo → Advanced calculation examples | `advanced-model.ts` and `advanced-calculation.tsx`: shared-signal relative transfer/phase, invalid/valid decay-fit range, STI missing inputs, physical patch/candidate footprint, directional/HRTF missing state, and wave resource-limit state. | These are six separate example projects with explicitly captured design fixtures, not extra primary workspaces or qualified scientific outputs. They do not supply general signal buses/DSP/arrays, full-band STI, path ownership/diffraction, HRTF decoding or wave convergence. |
| Results → Responses | `response-comparison-data.ts` / `response-comparison.tsx`: same-receiver/band response overlays, full captured duration, project/method/identity/position guards and shared CSV. | Independently peak-normalized synthetic energy only. No calibrated pressure/SPL subtraction, measured/reference import, time-alignment estimator or full production compatibility. Verify incompatible and moved/missing receiver cases as well as successful overlays. |
| Results → Report | `study-report-data.ts` / `study-report.tsx`: captured-run selection, scalar or energy-response figures, fixed legend/units, input context, notes, missing-run/unavailable-data review, saved definitions, preview, standalone HTML and browser print/PDF. | One selected quantity/band per definition. Check preview/export agreement, missing runs/bands, escaped content, saved-definition round trip and captured advanced-input completeness (now included in source). This is not all native chart/report operations or calibrated output qualification. |

The new routes strengthen DES-02/04/08 and P22/P25/P28–31. Current checks exercise real entry points, immutable captured contexts,
reload recovery, incompatible comparisons, unavailable results and exported
contents. Human acceptance of the complete candidate remains outstanding. Invalid/unavailable advanced states are records of design examples;
`Run.status='complete'` for a captured fixture must never be presented as physical
solver success or leak unrequested scalar data.

Broader coverage does not remove P04/P05/P10/P17/P19/P24/P27/P32 gaps. Those require
reachable replacement workflows or an explicit scoped product decision. A reference
to a future work package cannot silently substitute for the old user operation.

## Findings requiring resolution or explicit review

| ID | Severity | Finding | Owner / next evidence |
| --- | --- | --- | --- |
| A07-F01 | Blocking for design completion | Cuboid fitting-zone creation and 27-band properties are now implemented in the browser. Scene-bound zones, reference repair and the complete industrial walkthrough remain missing. | A02 / B2-04: concrete editor and industrial fixture walkthrough. |
| A07-F02 | Blocking for parity claim | Legacy import/export and native result-file/action families are not complete. | A01/A02/A03: command/format cases, destinations and fixture/evidence register. |
| A07-F03 | High | Selected-surface normal arrows and reviewed reversal are implemented. Topology repair, group membership, receiver directivity/links and scene-bound workflows remain partial. | A02: ordinary and industrial fixtures; reachable property/diagnostic/error states. |
| A07-F04 | Resolved for browser candidate | Journal/retry/reload, advanced fixture boundaries, response comparison and report contents now have integrated browser/offline and portable-contract evidence. | 132 fresh checks and pinned hashes above. Native capabilities, broader scientific semantics and physical stability remain separate work. |
| A07-F05 | Blocking for A07 | No measured old-UI baseline/comparative representative-user evidence. | A03/A07: sessions below; record actual observations, no invented scores. |
| A07-F06 | Blocking for A07 | Technical target/scope review incomplete, including minimum platforms and important typed scientific states. | A04/S01/A07: DES-08 review; unknown targets remain undecided. |
| A07-F07 | Blocking for A07 | Final candidate has not yet been accepted as a whole by the user. | Present the integrated revision and conditions after required checks. |

No confirmed new critical data-loss or false-success defect is claimed from this
read-only audit. Source follow-up explicitly makes the isolated example reflector editable, adds
captured advanced design inputs to reports and validates advanced-preview/input
equality while rejecting fabricated scalar payloads. Current browser and contract checks confirm those paths. Existing guards and previous fixes remain evidence
to preserve. Open
workflow omissions above prevent claiming the essential full scope complete.

## Review script for the integrated candidate

Use one frozen candidate and archive its verification manifest. Record device,
browser/OS, participant role, assisted steps, completion, critical errors,
accidental edits, recovery, active time and route. First measure equivalent old-UI
tasks; agree improvement/no-regression criteria before scoring the replacement.
Do not add study-objective or acoustic-target screens to the product.

1. **Ordinary theatre study:** import with checked units, find an obstructed face,
   section the model, assign materials in bulk, create a source and receiver array,
   choose outputs/methods/bands, validate, calculate a labelled demo response and
   inspect linked map/plot/table values.
2. **Failure and recovery:** File → Examples & lifecycle demo → Open calculation
   recovery example (12×8×4m, two sources, one point receiver and one mapping
   plane); inspect a queued/preparing job, observe a meshing or
   execution failure with its log/location, cancel or interrupt, preserve the
   captured request, and distinguish retrying original from changed live inputs.
   Reopen after interruption without showing a failed job as completed.
3. **Treatment/comparison/report:** create an alternative, change inputs, capture
   another run, use Results → Compare runs / Responses, explain a deliberately
   incompatible pair and use Results → Report to save a definition/export HTML
   with captured identities/units/context.
   Reopen the portable study and verify retained runs/assets/report provenance.
4. **Industrial legacy study:** open an actual industrial fixture; create/edit both
   fitting-zone types and band properties, inspect receiver links and scene-bound
   mappings, then show the effective saved/native configuration. **Blocked by
   missing browser editors today; do not record success by skipping them.**
5. **Scientific edge states:** open File → Examples & lifecycle demo → Advanced
   calculation examples. Inspect shared signal/relative phase, failed decay
   fit, STI missing-noise, finite reflector/edge, directional response and wave
   resource-limit examples. Inputs/results/errors should have clear references,
   units and validity; unavailable native backends stay unavailable.
6. **Keyboard/layout/device:** repeat essential routes by keyboard, enlarge text,
   change window size, detach/re-dock panels and recover their bounds. Use actual
   Mac/Windows trackpads and ordinary/Magic mice for physical navigation evidence.
7. **Save/recovery/unknown data:** export/reopen complete Workbench studies, review
   a real native projection, cancel stale/corrupt/unsupported input and recover a
   prior revision as a copy. Missing native coefficients remain missing.

The owner may accept a smaller reviewed baseline with recorded conditions, but
that does not by itself close an unresolved required A07 check or remove legacy
scope. The formal plan gate and any explicit scope revision must remain clear.


Final review limits: a reused isolated Chrome profile stalled during test development;
the recovery and standalone offline suites completed in a clean isolated profile.
No metadata/recovery loop reproduced there or in the source audit. Large retained
histories, physical input feel and installed-host stability still need qualification.
Reports reopen saved definitions and guard edited notes on close/switch; that guard
and frozen-input behavior are included in the eight recovery/report checks.

Cuboid fitting-zone follow-up: see [workflow](../fitting-zone-workflow.md). This is a subsequent design revision; original WB-A07-C1 hashes above remain historical. Current preview identity and scoped checks are in the verification manifest.

Surface normals follow-up: [inspection and reviewed reversal](../surface-normal-workflow.md) now supports selected faces/groups, geometry protection, Undo/Redo and portable persistence. Automatic normal correction, mesh repair and native export qualification are not claimed.

Control-placement follow-up: [Decision 0022](../decisions/0022-command-placement-and-context.md) records the source-reviewed hierarchy, resolved placement/label/context findings and test scope. Final current hashes/counts are in the verification manifest. This supersedes older toolbar inventories, not the remaining legacy and human-review conditions.
