# A03 — baseline corpus and qualification evidence

The source reference is preview commit `929a5c8e5f590b189f29155faeff8670f3699479`
(`v1.4.0_snapshot_14_01_2026`). These are observations of that source and its
bundled data. A specification or a planned check is not a passing result.

## Repeatable evidence

Run from the repository root:

```sh
python3 scripts/redesign_baseline.py --verify
python3 -m unittest discover -s tests/redesign_baseline -v
```

On 2026-11-27 these commands passed: 10 original projects, 345 non-directory
archive members, six standalone fixtures, and six historical regression tests.
The unittest run took 1.642 seconds in this environment. This is fixture-reader
test time, not application open/save or interactive latency.

`tests/redesign_baseline/original-corpus.json` records the original ZIP checksum,
every non-directory member's checksum and length, every XML document's canonical
fingerprint, preserved XML identities, engine-input fingerprints, selected full
historical numerical tables, and object-tag counts. ZIP member reads verify CRC.
Do not regenerate this manifest to make a changed fixture pass. Newly created or
migrated files need separate evidence against these originals.

The XML fingerprint retains unknown elements, every attribute (including `eid`,
`wxid`, property values, view attributes and extension data), meaningful text,
and child order. Attribute order and formatting-only whitespace are normalized.
The *additional* portable engine-input fingerprint excludes only the root
`workingdirectory` attribute. Binary model/mesh files remain independently
hashed: matching XML alone does not establish equal effective engine inputs.

The small Python GABE reader is an independent fixture oracle for the bundled
little-endian version 2 layout; it is not the production result importer. It
checks bounds and refuses unsupported layouts. Its output preserves nonfinite
values as explicit validity records. New result semantics and conversions still
need validation against the native reader and original scientific code.

## Actual acceptance corpus

All paths below are relative to `src/isimpa/resources/doc/`.

| Project | Saved version | Sources | Point receivers | Fitting zones | Purpose |
| --- | --- | ---: | ---: | ---: | --- |
| `tutorial/tutorial 1/tutorial_1.proj` | 1.3.4 | 1 | 2 | 0 | Small ordinary study; archived deterministic CTR and stochastic SPPS runs, plots and surface maps |
| `tutorial/tutorial 2/tutorial_2.proj` | 1.3.4 | 3 | 6 | 0 | Elmia hall; 15 project material records, two cut receivers; larger geometry |
| `tutorial/tutorial 3/Industrial.proj` | 1.1.5 | 6 | 5 | 2 | Old industrial project; model-bounded and cuboid fitting zones, three acoustic volumes, comma decimal values |
| `tutorial/tutorial 3/tutorial_3.proj` | 1.3.4 | 6 | 5 | 2 | Industrial calculation study with three archived SPPS contexts |
| `validation/atmospheric_absorption/Validation_atmospheric_absorption.proj` | 1.3.4 | 1 | 1 | 0 | Atmospheric absorption settings and two project materials |
| `validation/clarity_calculation/Clarity_room_125_m3.proj` | 1.3.4 | 1 | 1 | 0 | Small room validation input |
| `validation/clarity_calculation/Clarity_room_504_m3.proj` | 1.3.4 | 1 | 1 | 0 | Ordinary room validation input |
| `validation/clarity_calculation/Clarity_room_1000_m3.proj` | 1.3.4 | 1 | 1 | 0 | Validation input with multiple surface groups |
| `validation/clarity_calculation/Clarity_room_8000_m3.proj` | 1.3.4 | 1 | 1 | 0 | Large room validation input |
| `validation/clarity_calculation/Clarity_room_12000_m3.proj` | 1.3.4 | 1 | 2 | 0 | Large room validation input with two receivers |

These files are ZIP containers, not plain XML. The active XML document is
`instance1/projet_config.xml` except in tutorial 1, which uses `instance2/`.
Historical `projet_config.xml` and `config.xml` files occur deeper in `report/`;
they must not be mistaken for the editable project's document.

Tutorial 1 contains 112 `.csbin`, nine `.gabe`, 27 `.rpi`, two `.gap`, and three
`.recp` files. Tutorial 3 contains two `.csbin`, 12 `.gabe`, two `.rpi`, ten `.gap`,
and 12 `.recp` files. Directory-only ZIP entries are excluded from the 345-member
count, so it differs from ZIP tools that count directory records.

Industrial fitting-zone evidence is explicit: XML `eid=54, wxid=339` references
`7541.finfo`; `eid=56, wxid=462` is a cuboid defined by `ba` and `hc` positions.
At 1000 Hz their `alpha` values are `0,250000` and `0,150000`; `lambda` values are
`0,500000` and `0,300000`. Both are active. The three `volume` objects are distinct
from fitting zones. Regression tests check these facts without substituting
display names or flattening object types.

## Ordinary real calculation and historical numerical anchors

Use tutorial 1's archived CTR context:

```text
instance2/report/Classical theory of reverberation/2019-06-07_11h57m58s/
```

It contains `config.xml`, `mesh.cbin`, `tetramesh.mbin`, the historical project
document, `Main results.gabe`, and two receiver GABE tables. The configuration
selects 27 third-octave centre bands from 50 Hz to 20000 Hz. Re-running this
context with the original `classicalTheory` executable provides deterministic
reference evidence without inventing a numerical model. Relocate to a fresh
directory, preserve original inputs, set `workingdirectory` to that absolute
directory with its trailing separator, and normalize path separators for the
host. Compare effective input semantics and model/mesh hashes before calculation.
Never write the new outputs into the source archive or historical evidence.

Historical `Punctual receivers/Receiver 1.gabe` contains these *stored* values:

| Row | Direct (dB SPL) | Total Sabine (dB SPL) | Total Eyring (dB SPL) |
| --- | ---: | ---: | ---: |
| 50 Hz | 23.2795352935791 | 37.12917709350586 | 36.67442321777344 |
| Global | 56.139122009277344 | 67.96510314941406 | 67.65353393554688 |

These are float32 values exposed without display rounding. They are historical
parser anchors, not asserted tolerances for every future engine/platform.
`Main results.gabe` stores NaN in its Global area and reverberation-time cells:
these remain unavailable, never zero. Its 50 Hz Sabine reverberation time is
0.6789630055427551 s; Eyring is 0.6085626482963562 s.

Old GABE v2 files in tutorial 1 have zero in both header-length fields. The native
reader in `src/lib_interface/input_output/gabe/gabe.cpp` uses fixed 20-byte file
and 280-byte column headers. The modern standalone fixture writes 20 and 280.
Compatibility readers must accept both representations; rejecting the old zero
fields would lose actual archived results.

Other existing anchors:

- `src/python_bindings/tests/retrocompat_test.gabe`: 50 Hz integer statistics
  `[0, 19999966, 0, 2, 32, 20000000]`; historical Windows-1252 French row labels.
- `src/python_bindings/tests/rs_cut.csbin`: native compatibility test expects
  one receiver, 1248 faces, XML receiver ID 920, label `Récepteur coupe`.
- `src/python_bindings/tests/mesh.cbin` and `tetramesh.mbin`: real engine geometry
  and tetrahedral mesh fixtures, also used by the existing SPPS test context.
- `src/spps/tests/config.xml`: two active bands (100 and 1000 Hz), 150000
  particles, existing directivity fixture `speaker-test3.txt`. Decimal-comma
  parsing and actual input meaning must be retained.
- Native `src/lib_interface/tests/io_test.cpp` checks model vertices, faces,
  material/receiver/fitting IDs, mesh roundtrips, and archived binary formats.

SPPS stochastic runs require scientifically justified statistical checks, not
byte-identical reruns. No change to its solver, seed, weighting, source basis,
band definitions or receiver physics is authorized by this baseline work.

## Extension compatibility corpus

| Class | Representative source | Existing coupling | Required future evidence |
| --- | --- | --- | --- |
| Standalone data utility | `src/python_bindings/samples/ReadParticlesFiles.py`; `src/python_bindings/tests/check_retrocompat_gabe.py` | `libsimpa`, binary file formats, Python ABI | Read original files outside the UI and retain values/units |
| Engine integration | `currentRelease/ExperimentalCore/md_octave/md_octave.py` | Frozen engine config, `libsimpa`, Octave/runtime and referenced assets | Execute supported external core from an isolated run context; report missing dependencies honestly |
| Model/API action | `src/isimpa/resources/SystemScript/recp_tool/__init__.py`; `source_tools/__init__.py` | `uictrl`, `wxid`, element enums, typed setters and UI events | Create/transform real sources or receivers through the shared command path and undo atomically |
| UI/menu integration | `src/isimpa/resources/SystemScript/recp_res_tool/__init__.py` | Menu manager registration, application events, report tree elements | Versioned action registration and explicit compatibility boundary |
| Queue/workflow extension | `src/isimpa/resources/SystemScript/job_tool/__init__.py` | Live project loading/saving and synchronous run events | Replace live-project queue execution with immutable run-input binding before production use |

The extension source files are available; their runtime compatibility with a
new frontend is **not run**. File-format compatibility does not imply UI or API
compatibility. A Qt choice must state these separately.

## Performance and usability measurement protocol

No human baseline timing or application interactive measurement has yet been
performed by this lane. Do not infer usability improvement from passing unit
tests. Capture each task for the legacy and redesigned frontends using the same
project, engine, hardware, display scaling and input method. Record completion,
critical errors, help requests, active task seconds, workspace/menu transitions,
and corrective actions. Retain screen/session evidence when available.

| Engineering task | Fixed starting point | Completion evidence |
| --- | --- | --- |
| Correct import units | A copy of tutorial 2's `elmia.ply`; known dimensions from source | Verified transformed dimensions and axis/origin; cancelling leaves project unchanged |
| Assign materials in bulk | Tutorial 1, prescribed surface group selection | Expected assignments, visible mixed state, one undo/redo roundtrip |
| Create a receiver array | Tutorial 1, agreed receiver count and spacing | Exact positions and point-receiver identities; no conversion to surface receivers |
| Configure and start study | Tutorial 1 CTR or agreed SPPS settings | Preflight, genuine active state, frozen inputs and valid expected outputs |
| Find a receiver result | Tutorial 1 historical CTR Receiver 1 at 1000 Hz | Spatial/table/plot agreement and exact numerical export |
| Compare treatment | Two derived scenarios from tutorial 1 | Explicit changed inputs, correspondence and compatible quantity; explain an incompatible pair |

Set numerical improvement targets after collecting the legacy baseline; do not
fabricate percentage targets from this repository audit. Interim no-regression
criteria: zero critical scientific/input errors, zero silent save/data loss,
correct units/missing states, and successful essential keyboard paths.

Performance checks must separately capture cold/warm open, save and reopen,
selection latency, frame time during orbit/pick, result band/receiver changes,
peak resident memory, cancellation latency and run-storage cleanup. Use tutorial
1 as small, tutorial 2 as ordinary geometry, and add a demanding generated or
user-supplied receiver/map/time-series corpus before B6. Physical room volume is
not a substitute for computational dataset size. Test locale decimal commas,
non-ASCII paths, text scaling and high-DPI/monitor transitions independently.

## Evidence status at this handoff

| Check | State | Evidence/remaining work |
| --- | --- | --- |
| Original project ZIP integrity and inventory | pass | Baseline manifest verification, 10 projects/345 files |
| Historical receiver values and unavailable metrics | pass | Six stdlib regression tests, original archived GABE values |
| Industrial fitting-zone/volume distinctions | pass | Direct XML assertions for two zone types and three volumes |
| Portable engine-input fingerprint sensitivity | pass | Relocation preserved; changed source level detected |
| Native binary reader compatibility suite | not run | Coordinator building native code; execute existing tests and record result |
| Real ordinary calculation/rerun parity | not run | Exact CTR context identified above; coordinator owns build/run |
| New persistence migration/unknown-data roundtrip | not run | Requires authoritative contracts and production adapter |
| Legacy GUI task completion and timing | not run | Requires exercising actual GUI; retain human measurement evidence |
| Keyboard/screen-reader/high-DPI/platform qualification | not run | Requires real frontend and supported-platform environments |
| Demanding dataset/resource qualification | not run | Needs a larger receiver/map/time-series corpus and measured run |
| Extension runtime qualification | not run | Corpus identified; dependencies and supported API not qualified |

Next action: integrate this oracle into the foundation check runner; compare the
first real prototype's generated effective engine inputs and save/reopen state
to the original corpus. Append observed application/native results to the task
gate record without converting unperformed checks into passes.
