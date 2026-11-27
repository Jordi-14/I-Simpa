# Redesign execution record

Updated 2026-11-27 (Europe/Madrid). Repository confirmed by the user:
`/Users/jordialbaredafortuny/Desktop/iSimpa/I-Simpa`.

Integration branch: `redesign/1.4`; actual preview base:
`929a5c8e5f590b189f29155faeff8670f3699479`.
The checkout's origin is the user's `Jordi-14/I-Simpa` fork. Nothing is pushed.
The parent `original_plan.md` is preserved. Its supplied text is copied to
`plan.md`; the separately linked ChatGPT Library document was not attached.

## Completed discovery and contracts

- A01: source audit and build configuration evidence in `audit.md`. The initial
  native configure failed in existing macOS signing code (unnamed TEAM_ID cache
  variable and undefined APP_NAME target). Minimal build-only fix applied;
  native configure now passes. CTR/SPPS/TetGen and three existing native test
  targets build successfully. Tutorial 1 CTR rerun matches all three historical
  tables exactly; see `gates/native-ctr-baseline.json`. Legacy GUI build continues.
- A02: concrete native interactions in `interactions.md` and four-workspace SVG
  under `references/`. This is a design specification, not usability evidence.
- A03: immutable baseline inventory in `baselines.md` and
  `tests/redesign_baseline/original-corpus.json`. Ten real projects, 345 archive
  files and six standalone fixtures are verified. Six baseline regressions pass.
  Human usability and other-platform measurements remain **not run**.
- A04: GUI-independent Python contracts in `contracts.py` and `contracts.md`.
  One authoritative XML document, command history, selection and query controller;
  typed identities/properties/results, correspondence and frozen-run contracts.

## Active integration

A05 has three disjoint prototype modules under one coordinator: preserved project
adapter, native Qt shell, and isolated execution/supervisor. The coordinator owns
contracts, result adapters, build/bootstrap and serial integration. A06 remains
open until the real workflow has been evaluated. No beta is qualified yet.

Early B3-03 development is allowed by A04 against fixture processes; production
completion still requires B3-02. B4-01 has working GABE v2 and CSBIN v3 readers,
conservative semantics and seven passing historical-data regressions; its full
supported-format/metric catalog is not complete. Later UI/result work is a
prototype until all listed dependencies and acceptance checks are satisfied.

## Validation so far

```sh
cmake -S . -B build/legacy -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCPM_SOURCE_CACHE="$PWD/build/deps"
python3 scripts/redesign_baseline.py --verify
python3 -m unittest discover -s tests/redesign_baseline -v
python3 -m unittest discover -s tests/workbench -p test_results.py -v
```

Configure: **pass** after the minimal signing-configuration fix. Baseline:
**pass** (6 tests). Result adapter: **pass** (7 tests). Native engine build,
legacy GUI build, real A05 loop and graphical/human/platform checks: **not run
to completion**. Build logs are in ignored `build/`.

## Resumption

Check actual Git status/commits and `tasks.yaml`; do not trust an old pass flag.
Finish the legacy GUI build. Integrate
the three prototype modules, prove edited-input export and identity-preserving
save/reopen, then evaluate toolkit hosting. Continue dependency-ready tasks.
Keep success, limitations, failed checks and checks not run distinct.
