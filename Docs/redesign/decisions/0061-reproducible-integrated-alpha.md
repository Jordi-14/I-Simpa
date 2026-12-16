# Complete source and reproducible integrated Alpha

Accepted 16 December 2026. Refs GitHub #1, #5 and PR #6.

The repository owns the complete React/TypeScript frontend (`src/workbench-web`), Python authority and schema (`src/workbench`), C++ engines, native desktop host, build recipes and frozen regression inputs. The former sibling prototype is a preserved reference, never a build dependency. Existing scientific kernels and approved interaction behavior remain the baseline.

The bundled project is named **Example Theatre**. The owner explicitly authorized publishing the Laboratori theatre geometry, material assignments and saved reflection examples. Original input filenames and hashes remain provenance; existing personal projects are not renamed or rewritten. Captured synthetic two-room defect fixtures are committed with byte hashes instead of requiring dated external review folders.

The Python build/runtime dependencies use exact versions and published wheel SHA-256 hashes. The Intel desktop builder discovers dependencies from its selected isolated interpreter, refuses dirty release sources, records commit and dependency versions, relocates native libraries and verifies its ad-hoc signature. It never replaces a running bundle. Reproducible means a documented clean source build with recorded inputs and passing behavior checks; timestamped/ad-hoc signed bundles are not claimed byte-identical across machines.

Windows translation packaging discovers installed gettext tools and validates execution during configuration. It retains all translations. The prior failure happened on the first `msgfmt` invocation after the application linked; the final MSBuild diagnostic printed the entire post-build block.

Release scope remains the tested Intel macOS Alpha. CI on other platforms and emulated display scaling are evidence with their stated limits, not substitutes for physical multiscreen or platform acceptance. Required failed checks block merging/tagging. No upstream submission is part of this phase.

Clean integration exposed a native portability defect: GCC could resolve the global sphere-intersection `abs(double)` call to integer `abs`, rejecting propagation segments below one metre. Captured Linux tutorial runs had zero punctual energy at 1 ms while the same mesh and inputs produced correct energy with the Intel Mac engine. The fix explicitly uses `std::fabs`; analytic sub-metre sphere intersections and the unchanged absolute direct-field test remain required gates. This is a portability correction, not a change to the SPPS estimator or calibration. Prior captures remain untouched.

Virtual-environment recovery also needs the base framework interpreter path on macOS, because `sys.prefix` points to the virtual environment. The recovery fix retains exact wrapper/input/nonce checks and adds the trusted `sys.base_prefix` framework location. Recovery checks need process-list access; running them in a sandbox that denies `ps` cannot qualify controller reconnection.
