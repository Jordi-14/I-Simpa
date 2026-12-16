# Full workbench review against the expanded plan

Date: 2026-11-29 (Europe/Madrid). Reviewer: agent, local isolated Chrome,
source inspection and contract checks. This follows the narrower
[existing-study review](2026-11-29-workbench-review.md).

## Assessment

Keep **Model | Calculate | Results**, with Compare inside Results. The primary
navigation has suitable destinations for the complete plan. The current
prototype is **not a finished frontend for the 70-package scope**. Its strongest
areas are existing-room selection/editing, source authoring, materials/noise,
output/approach configuration, and scalar mapping. Several planned workflows
have no usable design yet, and the current data/view types cannot represent
much of the scientific expansion.

In particular, Results currently assumes four scalar quantities on fixed
third-octave arrays. The plan also needs continuous-frequency complex data,
signed pressure, directional channels, time axes, validity masks and versioned
derivations. Those require typed datasets and contextual controls through the
shared Python-owned query service. The hardcoded fixture catalog and editable
React store are useful prototypes, not the production integration contract.

The review covers the plan's application, scientific and contribution streams,
all 35 legacy inventory families, and EP-01–32. The companion
[readiness matrix](full-ui-readiness.json) maps every package and coverage row to
a UI destination or a qualification responsibility. A matrix entry describes
readiness and required work; it does not change task states or qualify physics.

## Reproduced defects and corrections

| ID | Severity | Reproduction / consequence | Correction |
|---|---|---|---|
| UI-01 | High | Open the two-shoebox study, see Saved locally, reload: the theatre returns. Startup only restored a save whose name matched the theatre. | Restore any valid supported input study, including its named Spaces. |
| UI-02 | High | Open inputs without `origin` after the theatre. The prior negative-X origin remains because opening merges objects. | Replace the complete project record; omitted fields no longer inherit the previous study. Preserve incoming extension data and atomic undo. |
| UI-03 | High | Change temperature, band selection, a custom coefficient under the same material ID, or surface shape/rotation. Compare can say inputs are identical. | Compare environment, outputs/scope/configurations, bands, geometry, sampling, noise, source assets/spectra and material definitions as well as assignments/positions. Ignore display colours, visibility and protection. Cache the summary across display-only query changes. |
| UI-04 | High | Lock a surface, then disable it through Properties or the shared activation command. It still changes. Shared-corner editing also lacked a neighbouring-object lock check. | Enforce locks in the shared commands, reject mixed batches atomically, and disable corresponding UI controls. |
| UI-05 | High | Mapping differences/CSV rely only on a sample position and may subtract changed cell footprints or unverified approach definitions. | Share conservative definition/correspondence guards between table, map, summary, overlay and CSV. Explain unavailable differences; retain absolute inspection. No silent remapping or resampling. |
| UI-06 | Medium | Receiver overlay silently chooses the first matching result from another run and labels it Other run. | Explicit captured-run selector and actual run/scenario legend. Restrict candidates to compatible captured data. |
| UI-07 | Medium | Shrink a 1512×982 window to 900×650 with Materials floating. The panel still ends at x=1015/y=804. Re-appending the mounted panel also blurs its focused input. | Reflow bounds while retaining preferred geometry; keep the mounted DOM so draft focus and caret survive resizing. |
| UI-08 | Medium | Open a menu with a receiver selected and press Escape. The selection is cleared; menu focus/arrow handling is absent. | Focus the first enabled action; support arrows/Home/End; Escape closes the menu and returns focus without issuing Model commands. |
| UI-09 | Medium | Inspect echogram from a point in a T20-only run. Latent demo response data can route to a scalar result instead. | Require an explicitly available captured echogram; otherwise explain which output to request. |
| UI-10 | High | Unreadable/future local saved inputs are silently ignored; the next edit can overwrite them. | Show a recovery issue, preserve/export the original bytes and keep current edits session-only. Full native recovery remains separate work. |
| UI-11 | Medium | Imported repeated frequency IDs can produce duplicate selector entries and ambiguous axes. | Reject duplicate imported bands before committing the study. |
| UI-12 | Medium | Hover the model while typing Shift-Space in Source name: the viewport consumes the keystroke. Space on focused buttons can also be intercepted. | Navigation ignores editable/interactive controls and hidden canvases, including forwarded detached-window targets. |

CSV now includes stable sample/domain identities and comparison status. The
comparison summary explicitly describes an **unweighted mean of pointwise
differences**; it is not an area-averaged SPL change. Response spectra exclude
uncaptured alternate bands from axis limits. Room Properties uses the accepted
Calculate workspace name.

Before evidence is in `web-prototype-v2/qa/full-ui-review-before.json`,
`full-review-model-before.png` and `full-review-floating-before.png` (workspace
relative paths). New checks and after screenshots are recorded in the sibling
prototype's `qa/verification.json`.

## Design gaps that need attention before A07

| Area | Existing foundation | Missing design and proposed destination | Priority / owners |
|---|---|---|---|
| Project lifecycle and CAD revision | Prototype input exchange, undo and local recovery | **File**: New/room primitive, Open/Recent, migration review, Save/Save As/Copy, missing assets, recovery. **Model**: Import geometry / Update geometry, units/axes/unsupported-content preview, match/split/merge/ambiguity review and rollback. Include dirty drafts, loading/cancel/stale-read/error states and original-run preservation. | First: B1-03, B2-02/05, B6-03 |
| Geometry preparation | Picking behind, protection/corners, enclosure checks, orthographic/perspective cube | **Model viewport/tools**: clipping/sections, named cameras, first-person/interior and inside/outside-face modes, normals, regions, primitives/treatment surfaces, topology repairs, inside-point/manual-volume workflows. Diagnose according to the selected method and retain source/derived lineage. | B2-01/02/05, S04 |
| Materials | Custom sparse spectra, interpolation, assignment, rear panels, colours | **Materials**: explicit shared-edit/duplicate/replace-all/library actions; native material imports and property completeness; separate optional complex reflection/impedance models with phase/provenance. A colour or absorption coefficient cannot imply impedance. | B2-03, S03/08/13/21 |
| Acoustic objects | Source drafts/imports, point arrays, mapping polygons | **Model**: complete fitting-zone editor and creation; receiver orientation/directivity/linked aim; scene-bound receivers; mappings with holes and offsets. Keep detected Spaces distinct from zones. | B2-04, S04 |
| Sources, signals and arrays | Sound power, trim/delay, balloons, line generation, preserved opaque files | **Sources**: source asset versus signal input/channel, buses/coherent groups, polarity, complex DSP/filters, array configuration/splay, calibration and provider-supported processing. Import/update review must expose retained, applied and unsupported fields. A line of points is not a qualified commercial array. | S03/07/11/19 |
| Output catalog and method setup | Outputs own approach selectors; settings shared by configuration; planned choices block | **Calculate**: searchable quantity families driven by capability metadata, full EP output coverage, estimator/component definitions, frequency/time grids, calibration/directional prerequisites and resource estimates. Current ten catalog entries and four scalar result types are insufficient. Do not add dozens of inert checkboxes. | B3-01, S01/15/16/17/20–23 |
| Job lifecycle | One frozen synthetic request, progress/cancel | **Global Calculations activity + Calculate**: queued/preparation/meshing/postprocess/failure/interruption states, logs/locate/repair, retry from original versus current inputs, changed-engine disclosure, storage/archive/delete. Scripted success is not a design for failure. | B3-02/03/04 |
| Typed results and analysis | Linked Plan/3D scalar maps, spectra/tables, primary energy echogram | **Results**: dataset/output selection followed by appropriate Map, Spectrum/phase, Time/decay, Paths, directional/binaural or wave inspection. Explicit units/reference, validity masks, fit diagnostics, time origin, component and source/input/coherent-group context. Keep one query authority. | B4-01/02/03, S06/09/13/17/18 |
| Maps and statistics | Complete clipped cells and retained 3D camera | **Results**: inclined/vertical/overlapping domains, hole masks, native estimator distinctions, distributions/thresholds, area/power versus dB statistics, time animation and reference correspondence. Plan/XY alone can collapse vertical surfaces. | B4-03, S04/06/16/17 |
| Scenarios and comparison | Run selection, scalar side/overlay/difference and corrected summaries | **Scenario control + Results Compare**: real editable alternatives rather than one renamed string; measured/reference import; compatibility review for estimator/calibration/coherence/weighting/metric version and spatial correspondence. Add response comparison. Current conservative guards are a preview boundary. | B5-01/02, S06/07/09/10 |
| Reports and portable studies | CSV and figure export | **Results Export/report**: captured run/derivation selection, complete legend/context, reproducible report layout, saved views, bundles/assets, relocation and missing-data review. PNG/SVG is not the report workflow. | B5-03 |
| Parameter and alignment studies | Source inputs and existing result query | **Calculate study controls + Results comparison**: parameter ranges/combinations, job/storage estimate, frozen variants, cache validity, eligible recombination versus propagation rerun, explicit delay proposals with Undo. Avoid a mandatory study-objective wizard. | B5-04, S07/09/16/17 |
| Expert actions/extensions | Typed-looking fixture commands only | **Tools/console/action search**: supported Python actions, extension destinations and three compatibility lanes. Route production edits through Python commands; do not ship this React store as a parallel authority. | B5-05, A04/06, B6-03 |
| Accessibility/preferences/performance | Several responsive layouts, keyboard menu fix, floating/window panels | **Shared controls and preferences**: keyboard tree/table/3D alternatives, complete mixed boolean/volume controls, resizer operation, detachable analysis canvases, inline validation/focus recovery, scalable text/density/theme/locale, reduced motion, large-data loading/virtualization and popup-blocked states. Measure devices and monitor changes physically. | B1-04, B6-01/02/04 |
| Finite paths and directional/wave scope | Captured scalar/energy fixture labels; offline 3D renderer | **Calculate approach settings + Results diagnostics**: physical patch/edge/aperture IDs, virtual references versus actual interactions, candidate/owned-contribution filters, frequency footprints, error/convergence and validity, directional channels/HRTF/playback. Diagnostic footprints must not acquire SPL semantics. | S10/13/18/20/21/22/23 |
| Coverage and release evidence | Plan/EP/legacy registers | **Help/About capability information**: actual available methods/metrics/readers, versions and limits. Profile selection is a compatibility definition, not a UI preset. Native/platform, scientific and upstream qualification are evidence responsibilities, not extra workspaces. | A01–07, S00/01/02/12/14/15, B6/R/U |

## Recommended browser work order

One structural issue must be resolved in that lifecycle design: the prototype
has no persistent project/scenario identity, its scenario is one name string,
and run history is a session-wide fixture catalog. Opening another study can
leave theatre runs available while the live header names the new project.
Design explicit captured-project/run context and context-qualified identities;
never use a project/scenario name or row index as correspondence. This remains
unfinished project-lifecycle design, beyond the corrected input replacement and
conservative scalar comparison guards.

1. Complete the project lifecycle/CAD round-trip design already agreed in
   Decision 0003, including old-project/unknown-data preservation and input drafts.
2. Fill the existing-study parity gaps: fitting zones and scene-bound receivers,
   geometry sections/normals/repairs, material-library operations, and real scenario
   management. Use an industrial and a coupled/disconnected-space fixture.
3. Define a few representative scientific workflows before freezing frontend
   contracts: two sources with signal/DSP, a phase/null map, a failed decay fit,
   STI with missing/noise inputs, a selected finite reflector/edge, a directional
   response and a resource-limited wave request. Backends can remain unavailable;
   their input/inspection/error design must be concrete.
4. Finish job failure/rerun/storage, response/reference comparison, parameter
   variants and one reproducible report/bundle design using the same shell.
5. Review keyboard/text-size/layout and realistic large datasets, then gather
   representative-user and physical-device evidence required by A07. Keep the
   compatibility corpus and S01 contracts active in parallel.

This order does not require desktop recompilation for ordinary design work or
completion of every scientific backend before the native application loop.

## Verification boundary

New suites: `qa/full-ui-review-contracts.mjs`,
`qa/full-ui-review-workflows.mjs` and the production-file review. Relevant
existing source, receiver, room/material, calculation, result/3D and detached-
window checks accompany them. The verification manifest records exact current
counts, carried checks and the final standalone SHA-256.

Final evidence for this review: **428 checks passed across 23 suites**:
387 browser/workflow checks (including 17 production-offline checks), 34 input
contract checks and seven coverage-consistency checks. TypeScript and the
single-file production build pass. Planning verification separately passes
988 consistency checks and 11 planning regressions. These totals are separate
from explicitly carried historical checks in the manifest.

The local-save guard does not implement native recovery or an archive manager.
Comparison guards deliberately reject unverifiable mixed definitions and changed
cell fragments; production correspondence needs persistent sampling identities,
typed estimator/calibration/coherence metadata and explicit review. No native
engine, physical input device, representative user, platform package, licence or
scientific gate is qualified by this review. All task states remain unchanged.
