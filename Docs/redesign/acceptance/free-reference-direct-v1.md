# Free-software direct-field comparison profile

Frozen before running the comparisons, 16 December 2026 (Europe/Madrid).

Compare the unmodified application kernel and real captured jobs with pinned
free reference software. Pyroomacoustics 0.11.0 supplies the independent room/RIR
propagation implementation. Its published package is installed in a separate
workspace environment; no reference dependency becomes an app dependency.
Acoustic-Toolbox 0.2.2's unmodified ISO 9613-1 standards module provides a
separate atmospheric coefficient implementation. Retain versions, wheel/source
hashes, licenses, exact inputs, raw numerical arrays and scripts.

## Conventions and controls

Use the same world coordinates in metres, sound speed, source reference distance,
RMS reference pressure, channel gains/polarities, source delays, input coherence
groups and receiver coordinates. Test direct propagation with reflection order
zero. Start without air absorption or obstruction, then test those separately.

The reference RIR-to-frequency conversion uses the unnormalized Fourier transform,
with no per-receiver/output normalization. Record the reference engine's pressure
Green-function normalization and a single input calibration conversion before
comparison. Correct only its documented common fractional-delay-filter latency;
do not peak-align receivers or remove physical/source delay. Channel delay cases
use exact sample-aligned values at the declared reference sample rate. Any
sample-quantized delay limitation remains labelled.

Nominal reference sample rate: 192 kHz. Repeat representative controls at 96 kHz
and 384 kHz to expose discretization dependence. This is a sampled reference for
the app's exact discrete-tone model, not an assertion that the models are
numerically identical for arbitrary sample rates or integrated bands.

## Cases

1. Single source: absolute reference calibration, 1/r spreading, travel phase,
   axial and non-axial points, unequal reference distances and selected tones
   from 20 Hz to 20 kHz.
2. Equal coherent pair, equal independent pair, reversed polarity, common delay,
   relative 2 ms delay, unequal gain and separated sources. Include 250/750 Hz
   cancellation and the 500 Hz peak for the equal-path 2 ms case.
3. Complex source response: a known independent FIR source signal, with both
   documented reference-travel conventions represented in the app's CSV model.
4. Mapping: the same retained receiver coordinates, with the app's drawing
   triangles/areas kept separate. No spatial interpolation to improve agreement.
5. Visibility: a documented polygonal/non-convex reference room, clear and blocked
   direct paths, a finite obstruction/aperture where supported, and points away
   from ambiguous wall endpoints. Do not equate room-membership rejection with
   a valid zero field. Unsupported cases remain explicit.
6. Atmosphere: compare pure-tone attenuation coefficients at 50 Hz–10 kHz over
   multiple temperatures, humidity values and pressures with correct Celsius/
   Kelvin, RH fraction/percent and Pa/kPa conversions. Compare resulting fields
   separately from the sampled RIR's octave-filter atmospheric model.
7. Laboratori: reuse frozen ideal-model capture coordinates and source settings.
   First compare unoccluded propagation separately; qualify geometry visibility
   only if the independent reference can represent its retained boundaries.
   Do not substitute manufacturer data or claim a full-room/SPPS/EASE validation.

## Frozen tolerances and reporting

For sampled RIR comparisons away from nulls: absolute level difference ≤0.05 dB,
circular phase difference ≤0.5 degrees. Apply these relative tests only where
both fields exceed 1% of the fixed reference pressure (−40 dB). All samples,
including nulls, must have absolute complex-pressure discrepancy ≤1% of that
fixed pressure. The fixed scale comes from the declared input calibration,
never a fitted peak or a per-curve normalization. At exact nulls compare complex
pressure and report undefined phase; do not compare a fictitious finite dB floor.

Atmospheric coefficients: relative discrepancy ≤1e-9 with 1e-12 dB/m absolute
allowance for near-zero values. Any discrepancy remains a failure of this
profile until explained. Do not loosen a tolerance after looking at results.

Reference-configuration clarification after the initial diagnostic: PRA 0.11.0
enables a 10 Hz RIR high-pass filter by default (`rir_hpf_enable`). Disable it
through the public setting when comparing unfiltered point propagation. The
initial filtered results, inputs and reference manifest remain in
`build/free-reference-20261216/diagnostic-default-hpf/`. This removes an extra
reference processing stage; neither the app nor the tolerances are changed.

Reference discretization clarification: the default 81-tap RIR approximation
passes isolated-source controls but exceeds the frozen relative tolerances at
some partial-cancellation samples. Retain that batch in
`diagnostic-default-resolution/`; test 161- and 321-tap reference filters and
the planned sample-rate controls. The refined nominal reference uses 321 taps,
with its documented common filter latency removed. This is a declared
reference-convergence study, without changing source input calibration, app
results, null masks or acceptance tolerances. Report failed discretizations as
well as the refined result.

Report point counts, frequency counts, maximum errors, excluded phase/level
samples, raw null residuals, reference discretization, model differences and
runtime. Produce overlay/error plots and a self-contained local review.
Cross-software agreement supports the specified direct-point model; it does
not establish real-loudspeaker accuracy, reflections, diffraction, room modes,
general array behavior or full scientific/platform qualification.
