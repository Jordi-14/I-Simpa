# Historical first native workflow — 1 December 2026

The current launcher and package recipe are in [reproducible-build.md](reproducible-build.md). The [implementation overview](current-status.md) records the current fresh-mesh and authoring scope.

**Historical first slice.** The current workflow uses fresh meshing and declared
native units, plus new projects, initial DXF intake, native actor imports and
portable `.isimpa` save/reopen/recovery. Start with [native-authoring.md](native-authoring.md);
[fresh-native-study.md](fresh-native-study.md) records the intervening integration.

Date: 2026-12-01 (Europe/Madrid). Decision [0026](decisions/0026-real-native-web-workflow.md).

## Historical preview recipe

From the I-Simpa repository root, using the existing native SPPS build:

```sh
python3 scripts/fetch_native_examples.py
cd ../web-prototype-v2
npm run build
cd ../I-Simpa
python3 scripts/run_native_web.py
```

Open **http://127.0.0.1:4188/?native=1**. Python itself needs no new packages.
The executable defaults to `build/legacy/src/spps/spps`; `--engine PATH` selects
another locally built executable. Windows/native packaging and this launch path
are not qualified by the current Mac check. Use `--storage PATH` for a separate
review session. A standalone `file://` page cannot run Python or SPPS: its File →
Open native I-Simpa project entry explains how to start this service.

The example downloader verifies the original bytes against the committed
[source manifest](research/native-reference-projects.json). Changed upstream
bytes require review rather than silently updating the fixture. The preview
offers installed examples on its native opening page; File → Open native project
also accepts another local `.proj`.

## Reproduce the complete loop

1. Open **Teaching room**. Inspect the actual 6 × 10 × 3 m geometry, three native
   face groups, one source and two point receivers. Select Ceiling; Properties
   initially shows **30% absorbing**.
2. In Calculate, choose the point receiver energy output. Clear bands, select
   **1 kHz**, and use 50,000 particles/source, duration **1 s**, time step **0.01 s**,
   seed **42**. Run SPPS. This is a short integration sample, not a convergence
   study. Logs show the native stages and process output.
3. Inspect the completed run. Select Receiver 1 and export actual values CSV.
   The plot is normalized to its own peak; raw native values remain unchanged.
4. Return to Model → Ceiling. Choose **10% absorbing**, then Assign to selection.
   Undo and Redo verify the authoritative assignment. This changes the material
   assignment, not the library coefficient definition.
5. Run SPPS again with the same settings. Inspect the second receiver energy
   curve and export its values. Both runs retain their own captured inputs.
6. File → Save native copy downloads a separate `.proj` with both real runs.
   File → Open native project opens this copy. Ceiling retains 10% absorbing,
   native settings remain, and both runs can be inspected. The source stays
   unchanged. A fresh Python service can also reopen the copy and its results.

## Observed control comparison

At Receiver 1, 1 kHz, summing the same 100 raw native time bins:

| Case | Ceiling absorption | Raw sum |
| --- | --- | --- |
| Original assignment | 30% absorbing | 2.878677329842816 × 10⁻⁵ |
| Edited assignment | 10% absorbing | 4.279604884771526 × 10⁻⁵ |

`10 log10(edited/original) = +1.7221 dB` for this same native estimator and fixed
recipe. Lower ceiling absorption raises retained energy, as expected. This ratio
is **not** a calibrated absolute SPL, a T30 result or agreement with measurement.
Both curves are individually peak-normalized in the first native results pane;
use the raw CSVs to reproduce this numerical comparison.

## Public comparison projects

All three downloaded originals open with actual decoded geometry. Their source
URLs, exact sizes and SHA-256 values are in the manifest.

| Public project | Useful comparison | Current native adapter status |
| --- | --- | --- |
| [Teaching room](https://i-simpa-wiki.readthedocs.io/fr/latest/tutorial_teaching_room.html) | Small control with historical TCR/SPPS results; explicit 10/20/30% material assignments | 3 groups, 12 triangles. Complete real workflow passed. |
| [Elmia Hall](https://i-simpa-wiki.readthedocs.io/fr/latest/tutorial_Elmia_hall.html) | Theater studied in Round Robin II; tutorial includes the `Auswertung_Phase_II.xls` measurement/software comparison workbook | 10 groups, 7,860 triangles. Open passed; run blocked because no verified historical mesh matches geometry/settings. |
| [Clarity validation, 1,000 m³](https://i-simpa.univ-gustave-eiffel.fr/support/resources/code-verification) | Official verification corpus for later analytical clarity checks | 1 group, 12 triangles. Open passed; same mesh-preparation block. Derived clarity reader also remains to be connected. |

Elmia is the stronger next architectural/acoustic comparison. Its tutorial warns
that geometry correction and meshing are required, restricts supplied materials
to octave bands 125–4,000 Hz, and distinguishes quick particle runs from detailed
results. The current imported file is not claimed to have been rerun or matched
to the measured workbook. Do not extrapolate its material spectra silently or
bypass preparation checks to enable its Run button.

## Verification and artifacts

- `python3 scripts/check_native_web.py`: **8 real integration checks**, including
  two compiled SPPS runs, original SHA protection, changed actual receiver values,
  saved native archive and a fresh-service reopen with exact result buffer hashes.
  Evidence: `build/native-web/service-evidence.json`.
- `tests/workbench/test_native_service.py`: command authority, replay protection,
  revision refresh/write guards, selection isolation, atomic method configuration
  and save destination protections.
- Existing model regression suite: **32 passed**. Wire tests: **18 passed**;
  shared generated TypeScript fixture/buffer/query checks: **14 passed**.
  Existing preparation/job execution suite: **20 passed**, including native SPPS
  and CTR, failed/cancelled/tampered-output cases.
- Browser QA `web-prototype-v2/qa/native-workflow-browser.mjs`: **10 checks**,
  **6 screenshots**, no runtime exceptions, actual downloaded CSVs and .proj.
  Evidence: sibling `qa/native-workflow-browser-results.json`; artifacts in
  `Native workflow review/verified/` at the workspace root.
- Reference preflight: `build/native-web/reference-probe.json`.

The automated browser script expects an isolated Chrome CDP endpoint selected by
`ISIMPA_QA_CDP_PORT`, a fresh Python service storage directory, and an empty owned
artifact folder. Node 20 requires `--experimental-websocket` for the QA helper.
Run the Python integration independently of the browser; it proves reopen after
discarding the original in-memory service.

Full material-definition editing, fresh meshing, native maps/derived parameters,
the complete original report catalog, stock-GUI roundtrip, scientific equivalence,
crash recovery and representative-user/four-platform acceptance remain open.
Task states are unchanged; these checks add bounded evidence to A04/S01/A05.
