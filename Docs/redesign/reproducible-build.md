# Build the integrated workbench from a clean checkout

The active source is entirely in this repository. No archived mesh, sibling frontend, user site-packages or private review directory is required. The bundled demonstration is **Example Theatre**; see frontend README for provenance and publication permission.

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
  --build-number 20261216.4 \
  --output 'build/desktop-integrated-alpha/I-Simpa Alpha.app'
codesign --verify --deep --strict 'build/desktop-integrated-alpha/I-Simpa Alpha.app'
python3 scripts/check_packaged_workbench.py \
  --app 'build/desktop-integrated-alpha/I-Simpa Alpha.app' \
  --output build/packaged-native-verification
```

The bundle includes its interpreter, geometry libraries, libsimpa and fresh SPPS/TetGen/classical engines. `bundle-manifest.json` records its source commit, Python dependency versions, requirements hash, frontend hash and native library hashes. The local signature is ad-hoc; no notarization or production qualification is implied. Do not use `--allow-dirty` for a release.

Required verification covers backend authoring/persistence/results/job regressions, byte-pinned defect fixtures, TypeScript compilation, production frontend generation and the maintained UI data/interaction contracts. Historical optional Qt UI tests (`test_ui.py`) belong to the superseded prototype; they are retained and can run separately with the GUI extra. Historical browser walkthroughs may require their explicitly named dated artifacts. The integrated browser/native walkthrough and physical host limitations are recorded with each release gate.
