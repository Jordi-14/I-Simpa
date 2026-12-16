# Decision 0032 — First real Laboratori native study

Date: 2026-12-02 (Europe/Madrid). The user requested an actual simulation of the
Laboratori project. Use the existing current native conversion, not reconstructed
demo inputs or the architectural CAD export:

`AE/Laboratori/I-Simpa/MAN NORM NEW/AE Theatre - MAN NORM NEW - seven listeners.proj`.

The original was copied without alteration. Its current SHA-256 is recorded in
the study evidence; it differs from an older validation-manifest hash, so the
current file was preserved rather than replaced with the older conversion.
Source spectrum, seven named listeners, material assignments/curves, background
noise and approved 1 mm front/back panel geometry remain from that input.

## Referenced source support

The web exporter previously rejected balloon sources. The new adapter resolves
one unambiguous project/application directivity definition and reads its captured
asset. It accepts a bounded, finite, complete native UTF-8 5-degree table with
consistent poles and a periodic 360-degree seam. Missing bands/assets, ambiguous
references and unsafe paths reject; no omni source or local file fallback is used.

The exact bytes are copied into the private run under a SHA-256-derived filename,
referenced by exported source XML and covered by immutable input-artifact checks.
MAN NORM NEW remains directivity type 5 at (0, 1, 2.5) m, aimed +Y with one degree
downward tilt. Acoustic Lw at 1 kHz is 63.9297359501 dB, preserving the saved EASE
53.78 dB on-axis calibration rather than using the former 80 dB omni template.

Port the two supplied importer fixes into this checkout: reset cached pole values
for each frequency, and avoid dereferencing upper_bound(180) at polar endpoints.
The current native binary passes the supplied 56,847 sample/pole checks plus seam
checks across all 21 source bands (maximum difference 4.76703e-09 dB). This is a
source-import check, not measured validation of room propagation.

The original project uses TetGen -Y. Fresh preparation now recognizes that single
explicit no-boundary-Steiner option; other arbitrary argument strings remain
blocked. Geometry is unchanged. The new mesh has 986 nodes, 3,479 tetrahedra and
1,586 surface triangles; its mesh volume is 3,672.00782599 m³.

## Actual runs and saved copy

A 500/1000/2000 Hz pilot used 10,000 particles per band. The completed main run uses
all 21 saved source bands, 100 Hz–10 kHz, one source, seven listeners, 100,000
particles per band, 3 s, 5 ms bins, Energetic mode, extinction n=8, seed 54321 and
the preserved 0.31 m receiver radius. It completed in about 107 seconds with an
observed zero native exit and all requested files passing validation.

Both runs are saved in `Native workflow review/Laboratori native study/Laboratori -
native SPPS study.proj`. Reopening retained both successful runs and all seven
21-band responses. All 4,200 reopened 1 kHz samples exactly match the saved native
binary files. Original source-project bytes are unchanged. The separate live
preview is http://127.0.0.1:4191/?native=1; the Elmia preview is left intact.

This is the seven-listener study. The existing separate audience version represents
66 EASE domains through 1,328 approved clipped point samples. No audience mapping
or fabricated surface dataset is claimed for this run.

## Quality and next work

Native statistics record 104 particles lost through loops/meshing out of 2,100,000
(0.00495% by count). This does not bound energy-weighted acoustic error. Keep these
statistics with the run; refine/check numerical robustness and convergence.

Across 147 listener/band pairs, EDT is unavailable for all; T20 is available for
2 and caution-marked for 13; T30 is available for 5 and caution-marked for 35.
Most rejected fits fail the current R² >= 0.98 linearity guard; some early fits
also lack sufficient samples. C50/C80 pass the displayed software guards in all
147 cases, but convergence and first-arrival assumptions remain separate. Increased
particle count alone is not promised to turn a genuinely nonlinear decay linear.

Next: convergence/mesh checks and a qualified audience-grid mapping adapter, then
comparisons against the saved EASE study with matched source level, bands and
metric definitions. No EASE-equivalent solver, binaural response, scientific
acceptance or platform/A07 gate is asserted by this integration run.

## Evidence

- Six referenced-asset validation tests; three fresh-study regressions; nine native
  service tests; native lib_interface and SPPS core CTest suites pass.
- Five save/reopen/original-preservation checks and six actual UI checks pass.
- `gates/laboratori-native-study.json` pins evidence and source/executable hashes.
- The study folder includes raw job metadata, per-band analyses, particle
  statistics, source-oracle output, the saved native project and screenshots.
