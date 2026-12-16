# 0057 — Calibrated direct point fields and source processing

Approved scope: the user's four-milestone implementation phase, 15 December 2026.

Implement one bounded frequency-domain point-source method through the existing
project, immutable job, binary result and Results contracts. It complements SPPS.
It does not replace the particle engine or recover phase from its energy data.

## Source and signal conventions

Each source explicitly declares an ideal omnidirectional point radiator, or a
complex omnidirectional pressure response. An ideal model requires confirmation;
an imported legacy loudspeaker file supplies neither a missing phase nor an
automatic ideal-model consent. The original source asset remains retained.

Pressure is RMS Pa per unit RMS input. Ideal calibration specifies the RMS SPL
at a reference distance, with zero intrinsic phase at the acoustic origin.
Complex calibration supplies exact frequency/real/imaginary samples and declares
whether its phase includes propagation to the reference distance. Remove that
reference propagation exactly once. Retain the imported UTF-8 CSV text, name,
SHA-256 and parsed samples. Do not invent phase or interpolate complex data.

Channels have gain, polarity, delay, and stable named input identities. Sources
sharing an input sum complex pressure. Independent inputs sum mean-square
pressure. They have separate phases; a combined phase is undefined. Existing
source emission delay is added once. SPPS receives gain and delay, while retaining
its energy summation: polarity and coherent input routing do not add interference
to an energy engine. General EQ/filter design is outside this bounded delivery.

## Propagation, samples, validity

`coherent-direct-point-v1` evaluates the calibrated spherical Green function
with `exp(-j 2π f delay)`. Spreading is `r_ref/r`; atmospheric attenuation is
relative to the calibration distance. Sound speed uses the captured ideal-gas
temperature expression. There are no reflections, diffraction, cabinet effects,
room modes, fitting-zone losses, or manufacturer array accuracy claims.

Discrete frequencies are tones, without octave-band edges, averaging or
broadband integration. The point model supports 20 Hz–20 kHz; atmospheric
absorption v1 restricts this to 50 Hz–10 kHz, −20…50 °C, 10…100% RH and
80…120 kPa. The expression follows ISO 9613-1; the current evidence does not
claim qualification of the entire standard's extended environmental range.

Optional obstruction uses two-sided segment/triangle intersection, excluding
endpoints. Open geometry is allowed. Mapping polygons reuse the retained-cell
partition; each cell has an interior representative point, not an area-averaged
pressure. Store exact sample coordinates and drawing ownership separately.
Individual receivers at those coordinates must agree. No TetGen mesh is needed.
Reject coincident source/receiver regions, excessive sample counts and excessive
segment work before launching. Mask phase below the recorded near-null threshold.
Report mean-square pressure below 1e-20 Pa² as numerical zero, without assigning
a finite dB floor; retain the raw complex channels and original NPZ values.

## Reuse/adoption record

Reviewed current primary documentation on 15 December 2026:

| Candidate | Relevant evidence | Decision for this delivery |
| --- | --- | --- |
| [Pyroomacoustics 0.10 room API](https://pyroomacoustics.readthedocs.io/en/stable/pyroomacoustics.room.html) and [directivities API](https://pyroomacoustics.readthedocs.io/en/latest/pyroomacoustics.directivities.html) | Room/RIR propagation, non-shoebox polygonal geometry, measured directivities and fractional-delay conventions. | Retain as a candidate for later reflection integration. A room RIR dependency and its delay/filter conventions are unnecessary for this exact direct-tone slice. No claim that it is limited to shoeboxes. |
| [Pyfar audio conventions](https://pyfar.readthedocs.io/en/stable/classes/pyfar.audio.html) and [DSP](https://pyfar.readthedocs.io/en/latest/modules/pyfar.dsp.html) | Complex frequency data, RMS and FFT normalization options, substantial DSP functionality. | Keep for later general signal processing. No sampled waveform/FFT is required by this calibrated per-tone kernel. |
| Existing NumPy runtime + compact analytic Green function | Already packaged on Intel; no new compiled dependency. Exact per-tone phase and calibration can be checked against an independent scalar complex oracle. | Selected for the bounded direct point method, conditional on numerical, lifecycle, performance and UI evidence. This does not select a custom room solver. |

No third-party source code or manufacturer data was copied. The adoption decision
is specific to this slice; S00/S03/S05 umbrella qualification remains separate.
[ISO 9613-1:1993](https://www.iso.org/standard/17426.html) defines atmospheric
absorption for pure tones. Formula range and table controls are recorded in the
acceptance document rather than inferred from a band label.

## Results and persistence

Retain total direct mean-square pressure, input phases, and per-input/per-source
complex transfers for point receivers. All results share frozen source, geometry,
medium, sampling, signal and code identities. Save them with scenarios in `.isimpa`.
Legacy `.proj` export must refuse source-processing loss.

Results offer only captured quantities. Use cyclic wrapped phase maps and
wrapped/unwrapped transfer plots with gaps at invalid samples. Compatible
transfer overlays require the same input/source identity, point location, units,
normalization and kernel. Save the inspection definition with the scenario;
exports retain complex values and provenance. Map/value differences use common
samples and frequency definitions; phase differences wrap to [−180°,180°).
Different coherence bases or propagation methods block automatic differences.

Retries execute the trusted installed kernel only when its hash matches the
capture; they use frozen physical inputs, not live edits. Recovery must not
execute a study-provided Python file on trust alone.

Qualification started 15 December and continued on 16 December (Europe/Madrid).
The separate Laboratori example retains its one original source and adds one
diagnostic source offset by 0.75 m along X only in the new ideal-model scenarios.
Both use the explicitly declared 80 dB SPL at 1 m calibration. This demonstrates
the workflow; it does not supply missing EASE/manufacturer phase data.

See [acceptance criteria](../acceptance/coherent-direct-point-v1.md) and the
scoped evidence register. Do not promote the broader scientific/platform gates
solely because this bounded implementation passes.
