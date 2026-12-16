# Plan reconciliation — 2026-11-28

Scope: step-one planning reconciliation and the user's browser-first working
order. This changes planning records and adds a read-only consistency validator;
it does not implement frontend/backend features or qualify a runtime.

## Inspected state

- Branch: `redesign/1.4`.
- Inspected HEAD: `b055ea29d056393d84d2fc8dbf4c1dc864a16655`.
- Recorded preview base: `929a5c8e5f590b189f29155faeff8670f3699479`.
- Existing dirty source/docs and untracked experiments were preserved.
- The plan declared 61 packages; the ledger contained 41 before reconciliation.

## Reconciled records

| Workstream | Packages | State treatment |
| --- | ---: | --- |
| Application | 41 | Preserve all original states and existing evidence: 1 complete, 6 in progress, 34 pending. |
| Scientific | 15 (S00–S14) | Added as pending; planned scope is not implementation or scientific evidence. |
| Upstream | 5 (U00–U04) | Added as pending; no audit, outreach, agreement, submission or acceptance is inferred. |
| Total | 61 | 1 complete, 6 in progress, 54 pending. |

[The input snapshot](gates/reconciliation-input-2026-11-28.json) records original
states, bases and validation-prefix hashes. Existing integrated prerequisite
records and module ownership were preserved. A05/B3-03/B4-01 retain their
in-progress experimental evidence with an explicit provisional work mode; their
missing prerequisites still prevent production completion. No gate was promoted.

Dependencies now agree with the plan's task tables and global requirements:
A04 requires S01; production beta/scientific integration requires A07/A06;
S00/S01/S02 discovery/contracts/references and S12 feasibility retain bounded
early-work scope. A03 does not depend on S02; S01 does not depend on A04.

Release milestones are explicit in the ledger. R02 checks the selected Q
milestones; initial Delivery I selects Q0 rather than later research. U03 consumes
S14 for full QF scope, R03 requires locally prepared U03, and QF finalizes after
R03. U04 submission/acceptance has no return edge into local release gates.
Unselected science does not silently become a native beta acceptance requirement.

## Accepted working order

[Decision 0003](decisions/0003-web-first-design-and-legacy-compatibility.md)
records the user's 2026-11-28 direction:

1. Finish the existing-study browser workbench and shared/error/recovery states.
2. Then prioritize New/Open/import/update/migration/save flows, prototyped on the
   web wherever practical; complete these before A07 closes.
3. After reviewed design/contracts, prove the actual legacy-project/native-engine
   workflow through the accepted stack, then qualify desktop hosting/packages.

Ordinary frontend review does not require repeated desktop builds. Legacy
compatibility fixtures, unknown-data preservation and read-only contracts start
early, independently of when opening screens are prioritized. All four desktop
platforms and installed/offline evidence remain release requirements.

## Updated specifications and validation

- Plan, task ledger and status now distinguish application, scientific and
  upstream scope, provisional experiments and selected-release dependencies.
- Design, platform and architecture records reference the browser-first order.
- A04/S01 contracts distinguish pressure/energy/legacy estimators, calibration,
  receiver sampling and method-specific geometry requirements.
- [COMP-01–12](gates/legacy-compatibility.md) cover old archives, migration/copies,
  reopen/recovery, unknown extensions/assets, historical results, native meaning
  and CAD reference preservation from foundation through release.
- Interaction guidance reflects the agreed receiver hierarchy, geometry-only
  protection, reviewed deactivation, navigation and one interface.

Run:

```sh
python3 scripts/validate_redesign_plan.py --reconciliation-audit \
  --report Docs/redesign/gates/plan-consistency.json
```

The [consistency report](gates/plan-consistency.json) checks plan/ledger IDs and
dependencies, base/Q0/full and individually selected milestone graphs, scope
isolation, retained records, specification paths and compatibility references.
The reconciliation audit flag is specific to the preserved input state; ordinary
future validation allows legitimate task progress without resetting this snapshot.

The existing 151-check web record was inspected as historical prototype evidence.
Browser, native-engine, scientific, human usability and platform checks were not
rerun in this planning step. Their existing records and pending qualifications
remain separate from a planning-consistency pass.
