# I-Simpa workbench authority

The current application shares one React/TypeScript/Three.js frontend and this
Python project/job authority. The workspaces are Model, Calculate and Results.
macOS embeds the frontend in AppKit/WKWebView. Windows and Linux use the Qt
WebEngine bridge. The original C++ engines and their typed adapters supply the
supported calculations.

The committed workflow covers project creation/import, source/receiver/material
editing, fresh TetGen/SPPS preparation, real results, scenarios, comparisons,
reports and `.isimpa` save/reopen/recovery. The
[implementation overview](../../Docs/redesign/current-status.md) records bounded
coverage and remaining acceptance.

## Build and launch

Follow the [clean-checkout recipe](../../Docs/redesign/reproducible-build.md).
From the repository root, after preparing the environment and frontend, run

```sh
build/workbench-env/bin/python scripts/run_native_web.py \
  --storage build/my-review/session
```

Open the printed loopback address. `--engine`, `--mesher`, `--frontend` and
`--port` select explicit resources. Use the process's printed URL, since local
review ports can vary. The default is `http://127.0.0.1:4188/?native=1`.

The shared portable desktop host is available with the optional locked Qt
runtime installed through `requirements/desktop-qt.txt`.

```sh
build/workbench-env/bin/python scripts/run_portable_desktop.py
```

The [desktop guide](../../Docs/redesign/desktop/README.md) describes native files,
menus, detached panels and packaging. Current engine preparation lives in
`isimpa_workbench/fresh_preparation.py`; the archived-input recipe in
`execution.py` retains its compatibility checks.

## Verification

```sh
build/workbench-env/bin/python scripts/verify_workbench.py --backend-only
build/workbench-env/bin/python scripts/verify_workbench.py --frontend-only
ctest --test-dir build/legacy --output-on-failure
python3 scripts/validate_redesign_plan.py
```

Choose checks for the affected code. Qualification records identify exact
revisions and observed outcomes. Routine verification stays local.
[Actions budget](../../Docs/redesign/decisions/0064-local-verification-and-actions-budget.md)

## Retained Qt-widget prototype

`scripts/run_workbench.py` and the optional `test_ui.py` belong to the earlier
Qt-widget integration experiment. Its headless archived-recipe runner remains
available for its supported inputs. The accepted frontend and its clean-checkout
checks are described above. Historical walkthrough scripts retain the dated
artifacts named in their own evidence records.
