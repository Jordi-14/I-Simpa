# Native scenarios, comparisons and reports

The [current overview](current-status.md) records the integrated workflows and
latest qualification. The study walkthrough below describes the 3 December
implementation and its original files, counts and limitations.

## Historical native-study demonstration — 3 December 2026

Date: 2026-12-03 (Europe/Madrid).
[Implementation decisions](decisions/0042-native-scenarios-inspection-comparisons-reports.md).

The normal preview is **http://127.0.0.1:4191/?native=1**. It keeps the user's
existing working inputs and runs. The separate demonstrated study is available at
**http://127.0.0.1:4196/?native=1**; its edits do not modify the primary session.
Use `scripts/run_native_web.py --port 4196 --storage PATH` to run a separate review.

The original workstation retains the screenshot walkthrough at
`Native workflow review/Native studies/review.html`, alongside its portable study
and self-contained HTML/PDF report. [Dated study evidence](gates/native-studies.json)

1. **Model → scenario selector / File → Scenarios.** Baseline and Absorptive
   ceiling retain separate inputs. Duplicate the active case, then edit its
   materials or sources using the existing editors. The demonstrated variant
   assigns 60% absorbing to the 45 Roof surfaces; Baseline stays unchanged.
   Runs 12 and 13 are actual fresh-mesh SPPS calculations, not dummy data.
2. **Results → Single run → Total SPL.** Click a patch in Plan/XY, then try
   3D mapping. The inspection panel identifies the captured surface/group,
   centroid and available spectrum/raw values. Source markers belong to the
   selected run. The two quick runs have only 1 kHz; older retained runs also
   demonstrate multi-band inspection.
3. **Compare values → Saved → Ceiling treatment · stalls.** A is Baseline;
   B is Absorptive ceiling. PLATEA_FRONT and PLATEA_REAR are combined and the
   balcony is excluded on both sides. Side by side uses a common spatial extent
   and absolute scale. Difference shows B − A. Blue means B is lower; red means
   B is higher. Neither sign alone means better. Manual colour limits persist
   until Auto is chosen.
4. **Changed inputs.** Expand the list to see the captured assignments and
   numerical settings, rather than the current editable Model. This demo has
   4,418 matched finite stall patches and 24 unavailable differences; missing
   or zero-energy ratios are not replaced with zero dB.
5. **Compare responses.** Select the captured point receiver, inspect native
   bin contributions and the Schroeder overlay, then read the per-metric
   quality/reason column. Different native bin widths use separate energy
   charts. Relative traces describe shape, while the metric table keeps its
   explicit absolute basis.
6. **Report.** Load Laboratori · ceiling study. Preview its captured maps,
   response, metrics and input details; Export HTML works offline, and
   Print/PDF produces a standalone document. A saved report retains exact
   rendered bytes as well as its definition.
7. **File → Save**, then **File → Open** the downloaded `.isimpa`. The agent
   performed this in the browser and in a new Python service. Both scenarios,
   all 13 runs, comparisons and exact report bytes survived. Opening does not
   submit another calculation.

The 206 MiB package retains the original project and all historical captures.
The short 15,000-particle/source calculations are intentionally quick integration
examples. Sparse sampling produces noisy cell differences; assess convergence
before interpreting a treatment's performance.

## Reproduction and limits

Final verification: **198 backend tests**, **25 browser checks**, **44 frontend
contract checks**, TypeScript/production build and **750 planning checks** passed.
The optional historical Qt UI is excluded because PySide6 is not installed; the
active frontend is React. The final service restart also recovered both cases,
all 13 runs and the saved report without submitting work.

- `tests/workbench/test_native_studies.py`: native isolation, source-gain and
  combined-source controls, actual maps/metrics, comparison restrictions,
  terminal/unfinished run retention, recovery and exact report round trips.
- `scripts/check_native_study_package.py FILE.isimpa --evidence OUTPUT.json`:
  fresh-service verification of this complete Laboratori package without
  submitting calculations. This script checks this named demonstration,
  including its two cases and 45 changed assignments; it is not a general
  project validator.
- Frontend QA: sibling `web-prototype-v2/qa/native-studies-demo.mjs`,
  `native-studies-finish-demo.mjs` and `native-studies-final-inspection.mjs`.
  They use an owned Chrome CDP session. The last two are recorded continuation
  and inspection scripts for this demonstration, not universal end-user tests.
- Machine evidence: [native-studies.json](gates/native-studies.json).

No polygon-aware SPPS estimator, cross-project correspondence, pressure/phase
reconstruction, scientific convergence or four-platform/desktop qualification is
claimed. These controls use the real, declared native energy results. Existing
A07/A06 and production/scientific task states and dependencies are unchanged.
