# 2026-11-29 — Expanded plan reconciliation

Decision: [0010](decisions/0010-expanded-scope-staging-and-geometry.md).
Frozen input: [original 61 records](gates/reconciliation-input-2026-11-29.json).
The older [2026-11-28 input](gates/reconciliation-input-2026-11-28.json) is unchanged.

## Scope and preserved work

The repository now contains 70 planned packages: 41 application, 24 scientific
(S00–S23) and five upstream. Added S15–S23 as pending. The 61 prior IDs/states,
base references, integrated-prerequisite records and validation evidence were
retained. State totals are 1 complete, 6 in progress and 63 pending.
No task is promoted or reset by this planning update.

S14 now consumes the expanded physical qualification. Q5/QP/QS and QF release
conditions match the plan. Initial Q0/Delivery I has no hidden later-science or
FP-01 dependency; physical QF does not depend on manufacturer S19 unless QS is
claimed. External U04 submission/acceptance still does not block local release.

## Staging and reference boundaries

S16's core prerequisites allow starting statistical S16-A before S05/S08/S10.
S16-B additionally requires S05; S16-C requires S08/S10. Parent completion
consumes every stage. Stages are not extra work packages. S15 definition/oracle
work is explicitly discovery so it can inform design before desktop hosting.

FP-01 is a pending scientific go/no-go prerequisite for production S20–S23.
The independent protocol supplies a tractable first-panel pressure experiment
and separates it from the plan's large exact-footprint geometry fixture.
Unknown pressure tolerances/reference data and unperformed scientific review
keep the gate pending. The geometry-only check is not a pressure benchmark.

The separate [EP-01–32 register](ease-calculation-coverage.md) records all rows
as planned, with product/profile/oracle work pending. It does not replace the
native-I-Simpa legacy inventory. EDtoolbox's external convex Neumann and MATLAB
limits are explicit; backend/provider adoption is not claimed. Bibliography
REF-n identifiers no longer collide with scientific task IDs. Generic workflow/
quality presets are excluded; manufacturer DSP presets remain source data.

## Prototype preflight

The browser's catalog declares closed-room versus coordinate/surface requirements.
Direct-field previews can use open/no enclosure. SPPS, statistical, mixed requests
and room-mode wave requirements remain blocked when closure is required. Open
room/volume/RT estimates remain unavailable. Capture catalog v2 records the
geometry prerequisite while old records remain readable. No native solver or
obstruction implementation is added; these numerical previews remain synthetic.

## Checks and limitations

- Planning/reconciliation audit: `python3 -B scripts/validate_redesign_plan.py --reconciliation-audit --report Docs/redesign/gates/plan-consistency.json`.
- Validator regression: `python3 -B -m unittest discover -s tests/planning -v` (11 tests).
- Exact geometric fixture: `python3 -B scripts/check_finite_reflector_fixture.py --report Docs/redesign/gates/finite-reflector/geometry-check.json` (11 geometry checks; explicitly cannot pass FP-01).
- Method/preflight browser and contract evidence is recorded in the sibling
  prototype's QA files and verification manifest, with standalone build/offline
  scope identified separately.

The planning checker models acceptance stages, gate dependencies, source-optional
release scopes and preserved history. It does not verify scientific truth,
representative-user acceptance, native engines or installed-platform readiness.
All A07/scientific/platform not-run boundaries remain as previously recorded.
