# I-Simpa workbench integration candidate

**Current frontend:** the local React/Three.js/Python workflow now supports new
rooms/initial acoustic DXF intake, native source/listener/mapping creation and
imports, fresh SPPS execution, actual results and `.isimpa` persistence/recovery.
See [native authoring](../../Docs/redesign/native-authoring.md) for launch,
supported inputs and limits. The Qt candidate and older slices below are retained
historical integration evidence; they are not the current interface baseline.

This native Qt 6 candidate opens the existing I-Simpa project format, shares
selection and commands across its views, and invokes the existing scientific
executables. The core and headless runner use Python's standard library.
The release gates in `Docs/redesign/` remain authoritative about qualification.

From the repository root:

```sh
python3 -m venv build/workbench-venv
build/workbench-venv/bin/python -m pip install -e 'src/workbench[gui]'
build/workbench-venv/bin/python scripts/run_workbench.py \
  'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj'
```

The Model workspace selects named surface groups from the real imported mesh;
assign a material in the inspector, then use the standard Undo/Redo shortcuts.
Sources, receivers, fitting zones, volumes and calculation methods have explicit
outliner destinations. Unsupported coupled edits remain read-only.

Simulate queues a frozen copy of supported live inputs and the selected engine.
The activity panel shows observed states; failures and cancellation retain their
logs. Use the existing engine build at `build/legacy/src/ctr/classicalTheory`
or `build/legacy/src/spps/spps`. Output locations are selected independently of
the imported project. This candidate reuses verified archived geometry/mesh;
unsupported geometry or meshing changes fail preflight.

Results reads actual archived and new numerical tables with receiver context,
links the query to the response view, and exports exact CSV plus a semantics
sidecar. Unknown historical provenance remains unknown. Compare checks
compatibility; it refuses differences without the required meaning and spatial
correspondence. Full scenarios, advanced modeling and release qualification are
tracked separately in the execution plan.

Save upgraded copy protects imported originals. Recovery archives retain unsaved
edits and identities. The application checks archive integrity before replacement.
Essential shortcuts and candidate limitations are listed in Help.

For automated study execution without Qt:

```sh
python3 scripts/run_workbench.py --headless \
  'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj' \
  --method ctr --engine build/legacy/src/ctr/classicalTheory \
  --runs build/workbench-runs
```

Validation commands:

```sh
python3 scripts/redesign_baseline.py --verify
python3 -m unittest discover -s tests/redesign_baseline -v
python3 -m unittest discover -s tests/workbench -v
QT_QPA_PLATFORM=offscreen build/workbench-venv/bin/python \
  -m unittest discover -s tests/workbench -p test_ui.py -v
```

Headless parser/command tests do not substitute for keyboard, screen-reader,
high-DPI, supported-platform or human usability qualification.


## Browser frontend with real native execution

The same React/Three.js design bundle now has a bounded native adapter. With the
existing compiled SPPS executable at `build/legacy/src/spps/spps`:

```sh
python3 scripts/fetch_native_examples.py
python3 scripts/run_native_web.py
# Open http://127.0.0.1:4188/?native=1
```

Build the sibling frontend with `npm run build` first if its `dist/index.html` is
absent or stale. No Qt package is needed for this browser path. The
[workflow guide](../../Docs/redesign/native-web-workflow.md) covers the real
open/material-assignment/SPPS/result/save/reopen review and remaining limitations.
The HTTP host is local-only; save a separate copy before stopping the service.


## Fresh native study — 2026-12-01

The bounded native adapter now generates a new TetGen mesh from current geometry
and exports actual edited materials, sources and receivers. Native response/map
readers, declared units and guarded room parameters are connected. The native
view follows the reviewed workbench chrome and shared docking/worksheet/chart
components. See `I-Simpa/Docs/redesign/fresh-native-study.md` (repository-relative
`Docs/redesign/fresh-native-study.md` inside I-Simpa) and Decision 0027 for launch,
validation and remaining coverage. Run `python3 scripts/check_fresh_study_copy.py`
after the fresh browser workflow to verify its downloads in a new service.
Earlier archived-mesh-only browser scripts/evidence are historical and superseded
by `qa/fresh-workflow-browser.mjs` and `qa/native-workbench-layout.mjs`. Broader
scientific, legacy-GUI, lifecycle and four-platform/A07 qualification stay open.
