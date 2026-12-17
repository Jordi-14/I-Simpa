# Build the integrated workbench from a clean checkout

The active source is entirely in this repository. Builds prepare the current
geometry with bundled native tools. The bundled demonstration is **Example
Theatre**; the frontend README records its provenance and publication permission.
Current scope and source-pinned evidence are in the
[implementation overview](current-status.md). Routine verification runs locally.

On the qualified Intel macOS lane, install CPython 3.14.4 (python.org framework), Node 20.10.0, CMake 4.4.4, Ninja 1.13.2 and SWIG 4.5.1, with Xcode command-line tools. The desktop host uses Swift 5 language mode and macOS SDK supplied by Xcode. Boost 1.89.0 is fetched from its hash-pinned upstream archive. Other Python >=3.11 hosts can build the service/engines but are not the Intel desktop qualification lane.

```sh
python3 scripts/bootstrap_workbench.py --jobs 2
cd src/workbench-web
npm ci
npm run build
cd ../..
build/workbench-env/bin/python scripts/verify_workbench.py
build/workbench-env/bin/python scripts/fetch_native_examples.py
build/workbench-env/bin/python scripts/check_native_web.py
build/workbench-env/bin/python scripts/run_native_web.py
```

Open the printed loopback address. For an isolated workspace use `--storage build/my-review/session`. Existing `.proj` files and modern `.isimpa` studies use the same Open command; save a separate copy when reviewing a historical project.

Build a committed-source Intel bundle in a fresh output directory:

```sh
build/workbench-env/bin/python scripts/build_desktop_alpha.py \
  --channel beta --build-number 20261217.15 \
  --output 'build/desktop-local-beta/I-Simpa Beta.app'
codesign --verify --deep --strict 'build/desktop-local-beta/I-Simpa Beta.app'
python3 scripts/check_packaged_workbench.py \
  --app 'build/desktop-local-beta/I-Simpa Beta.app' \
  --output build/packaged-native-verification
```

Create a new installer output and exercise its read-only mounted runtime:

```sh
build/workbench-env/bin/python scripts/package_beta.py \
  --app 'build/desktop-local-beta/I-Simpa Beta.app' \
  --output build/beta-installer
```

The installer recipe refuses to overwrite an existing evidence folder.
It audits every bundled file and native dependency, then runs fresh TetGen/SPPS,
exact result save/reopen and a libsimpa utility from the mounted copy. It writes
`package.json` and `SHA256SUMS`. This is a local installed-runtime check, with
clean-machine, Developer-ID/notarization and physical acceptance still separate.

The bundle includes its interpreter, geometry libraries, libsimpa and fresh SPPS/TetGen/classical engines. `bundle-manifest.json` records its source commit, Python dependency versions, requirements hash, frontend hash and native library hashes. The local signature is ad-hoc; no notarization or production qualification is implied. Do not use `--allow-dirty` for a release.

Required verification covers backend authoring/persistence/results/job regressions, byte-pinned defect fixtures, TypeScript compilation, production frontend generation and the maintained UI data/interaction contracts. Historical optional Qt UI tests (`test_ui.py`) belong to the superseded prototype; they are retained and can run separately with the GUI extra. Historical browser walkthroughs may require their explicitly named dated artifacts. The integrated browser/native walkthrough and physical host limitations are recorded with each release gate.

## Optional Windows/Linux host

Install the separately locked desktop runtime into the workbench environment,
then use the portable host or packager. On Windows, use the corresponding
`build/workbench-env/Scripts/python.exe` path.

```sh
build/workbench-env/bin/python -m pip install --require-hashes --only-binary=:all: \
  -r requirements/desktop-qt.txt
build/workbench-env/bin/python scripts/run_portable_desktop.py
build/workbench-env/bin/python scripts/build_portable_desktop.py
```

The host arguments select backend storage and binaries; consult `--help` for
that entry point. The portable and AppKit packages have their own recorded
platform evidence. [Desktop qualification matrix](gates/platform-qualification.md)

Hosted entry workflows are manual-only and disabled under the owner's Actions
budget. [Verification policy](decisions/0064-local-verification-and-actions-budget.md)
