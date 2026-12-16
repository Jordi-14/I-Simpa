# A07 — Design readiness before beta implementation

State: pending. Updated 2026-12-01 (Europe/Madrid).
Owner: UX/integration. Prerequisites: A02 and A03.

This gate records evidence for a strong design before implementation of betas
in the fork. A written checklist alone is not a passing design review. Existing
web and native candidates remain exploratory. No user review is inferred from
the instruction to prepare the design.

The table distinguishes supporting browser-design progress from a gate pass.
“Partial” credits implemented/source-reviewed work and recorded agent checks;
“review required” identifies missing acceptance. None is a passing qualification.
See the [candidate baseline review](../reviews/2026-11-30-a07-baseline-review.md)
for exact scope, the 35-family reconciliation, findings and review script.
The [versioned component and interaction baseline](../design-baseline.md)
publishes candidate WB-A07-C1 for review; it does not freeze or pass the design.

| ID | Required evidence | Current supporting evidence / outstanding condition | State |
|---|---|---|---|
| DES-01 | One versioned component/interaction/layout baseline tied to exact source and standalone identity. | WB-A07-C2 is published with Decisions 0022/0023 and the current verification manifest; final user review remains. | review required |
| DES-02 | Ordinary and industrial end-to-end browser walkthrough, including model, fitting regions, runs, comparison, report and persistence. | Interactive industrial/theatre workflows and representative unavailable/error states are implemented and agent-tested. Representative-user completion is not inferred. | browser evidence; user review required |
| DES-03 | Reviewed DXF import/update, correspondence conflicts, split/merge/removal/ambiguity, cancel/Undo and provenance. | Dedicated browser cases and pure correspondence tests exist, including rear-finish conflicts and Space/binding retention. Exporter/native qualification is separate. | browser evidence; technical review required |
| DES-04 | Concrete empty/loading/missing/validation/job/unavailable/comparison/stale/save/recovery states and actions. | C2 covers model references, invalid holes/inside points, original-byte failures, guarded/stale drafts, jobs, missing captures/reports and native unavailable capabilities. | browser evidence; user review required |
| DES-05 | Keyboard/focus, readable units, contrast/scaling and minimum/ordinary layouts; prototype limits explicit. | Native HTML-dialog/menu and zoom-equivalent checks, wrapped controls and core-text contrast support recorded. Full graphics/accessibility, physical inputs/monitors and representative tasks remain unqualified. | partial; qualification open |
| DES-06 | Measured old-UI baseline followed by representative ordinary/industrial comparative sessions; criteria set from baseline. | Agent evidence is supporting only. No participants, baseline measurements, numerical improvement claims or comparative acceptance invented. | not run |
| DES-07 | Findings register with no unresolved essential design blocker/data-loss/false-meaning/false-success issue. | Enumerated browser design routes and reproduced issues are reconciled in the C2 register. Native feature parity and human findings remain separate; no claim that no usability issue can remain. | browser review complete; acceptance open |
| DES-08 | Technical review against accepted stack/contracts, real native capabilities, platform/scope/effort/risk decisions. | C2 has typed browser intent and explicit native capability seams. Minimum OS/package/host/transport and qualified S01/native/scientific integration are still required. | partial; technical review open |
| DES-09 | Present concrete revision/findings and record explicit whole-candidate user acceptance and conditions. | WB-A07-C2 is reviewable through the pinned manifest and walkthrough. Prior positive Model feedback does not accept all new workflows. | review required |

Record sessions and findings in this directory with dates, revision identifiers,
observations and artifacts. Automated checks and team walkthroughs support the
evidence but do not replace representative-user sessions. User design acceptance
does not replace technical acceptance of DXF import or scientific behavior.

After A07 passes, A05 proves the real open/edit/run/read/save/reopen loop and A06
qualifies desktop hosting and integration of the accepted Decision 0002 stack. Beta
implementation requires both A07 and A06. Existing technical code is provisional
and must be reconciled with the reviewed design rather than dictating it.

## Browser-first review order

[Decision 0003](../decisions/0003-web-first-design-and-legacy-compatibility.md)
orders the design work: finish the existing-study browser workbench first, then
prioritize New/Open/import/update/migration/recovery walkthroughs in the web
prototype. DES-02/03/04 still require those later project-lifecycle flows before
A07 closes. Ordinary frontend review requires no desktop rebuild; fixture-backed
or mocked integrations disclose their limits. Maintain legacy fixtures and
COMP-01–12 contracts during this work, independently of screen priority.

S01/A04 establish the minimum energy/pressure, calibration/coherence, receiver
and engine-capability seams. DES-08 reviews essential future concepts and
unavailable states without requiring every later wave/array backend to be
selected or built. Algorithm, engine-binding and packaged-platform checks retain
separate task gates.

Use the sibling prototype's `qa/verification.json` as the revision-specific
record. WB-A07-C1 has **132 fresh checks across seven suites**, the passing
TypeScript/single-file build and 1191 historical suite assertions with carried
evidence explicit. The [baseline review](../reviews/2026-11-30-a07-baseline-review.md)
pins the source and standalone hashes. Earlier 45-check trackpad evidence remains
historical, not a substitute for current validation.

Browser checks support interaction design; they are not measured representative-
user sessions, real native-engine runs or installed-platform qualification. The
2026-11-30 reconciliation credits actual browser progress without promoting A07.

## Expanded scope and feasibility (2026-11-29)

DES-08 additionally reviews EP-01–32 output/approach availability and distinct
physical estimators, authorized source-provider missing-data states, physical
patch/edge/aperture diagnostics and captured finite-path settings. Use one UI
without workflow/quality presets; manufacturer's DSP presets remain source data.
Direct/free-field and enclosed-room preflight have different requirements.

S15 reference inventory and bounded S02 first-reflector experiments can inform
design before desktop hosting is qualified. FP-01 stays a separate scientific
go/no-go prerequisite for production S20–S23. DES-08 can review honest unavailable
states and reference contracts without claiming the pressure experiment passed.
None of DES-01–09 is promoted by this scope reconciliation.

## Candidate baseline review — 2026-11-30

Candidate WB-A07-C1 is published in [the design baseline](../design-baseline.md);
the current 35-family source/evidence reconciliation is recorded in
[the baseline review](../reviews/2026-11-30-a07-baseline-review.md).
Sections/clipping and the complete browser lifecycle are implemented; older
“missing” descriptions for those specific features are historical. Native edited
writeback, legacy geometry/result formats, full normal/repair/material-library
operations, receiver links/scene bindings, fitting zones, meshing and extensions
still have concrete gaps. A07 needs their reachable designs and preservation/error
states; labelled fixtures/mocks may support that review. It does not require every
native reader/writer/backend to be implemented before the design gate. The broader calculation sources are now integrated;
final browser/offline verification and artifact hashes are pending. Source coverage is credited in the
baseline review without implying a pass.

Next review uses one frozen candidate for ordinary study, failure/retry, response
comparison/report, industrial fitting-zone, scientific edge-state, keyboard/device
and save/recovery tasks. Complete the missing workflows or record an explicit
scoped product decision; do not skip them and call the full gate passed. No new
project-objective wizard, quality preset or primary workspace is introduced.

## C2 browser pass — 2026-12-01

The [browser register](../reviews/2026-12-01-a07-browser-register.md) now owns the current 35-family reconciliation. Earlier browser counts/hashes in this document are historical. The prototype verification manifest records fresh versus carried evidence and the exact C2 build. A07 remains pending DES-06/08/09 and the stated qualification/user-review conditions; no production task is promoted by browser design completion.

## Current native/HTML feature-preservation review — 2026-12-03

[The step-1 review](../reviews/2026-12-03-feature-preservation.md) reconciles all
35 legacy families against the current native build and agreed HTML destinations.
Its ledger retains 246 required child checks; a source scan inventories 273
menu/context/property declarations plus explicit dynamic gaps. These are scope
and source-discovery records, not executed feature-parity checks. Fresh corpus
and browser results are linked from [the gate record](feature-preservation.json).
Hidden imported objects/fields and bounded draft/context-action regressions are
corrected. No feature removal, desktop packaging or new solver is authorized by
this review; native gaps remain assigned to existing tasks. A07 still requires
representative stock-UI sessions, measured observations, platform/scope review
and explicit acceptance of the exact candidate.
