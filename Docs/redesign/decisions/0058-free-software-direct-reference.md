# 0058 — Free-software verification of the direct point model

16 December 2026. User instruction: use free software for independent comparison.

Use the real Pyroomacoustics 0.11.0 room/image-source/RIR/simulation pipeline as
the independent direct-propagation reference. Use the unmodified ISO 9613-1
standards module from Acoustic-Toolbox 0.2.2 for atmospheric coefficients. NumPy
2.3.2 and SciPy 1.18.1 support the isolated reference environment; Matplotlib
3.11.2 exports figures. The app gains no new dependency and its production
kernel remains unchanged. Pin and retain the reference wheels and hashes.

The [comparison profile](../acceptance/free-reference-direct-v1.md) freezes
source calibration, coordinates, medium, source/input relationships, physical
scope and tolerances. The input-only reference calibration follows PRA's own
`attenuation/r` RIR normalization. No output peak/level is fitted. The only
timing correction removes the documented common fractional-delay-filter
latency; source/propagation delay remains present. Complex CSV responses are
checked against independently convolved FIR source signals. Source delays are
sample-aligned for this sampled reference.

Two reference settings require explicit treatment:

1. PRA enables a 10 Hz RIR high-pass filter by default. Its finite-response
   postprocessing is outside the unfiltered point model. Preserve the initial
   mismatching batch, then disable it through the public constant for a matched
   physical comparison. Do not change the app or tolerances to match it.
2. PRA's default 81-tap RIR approximation exceeds the frozen relative limits at
   some partial-cancellation samples. Retain the failed default-resolution
   batch. Increase reference filter resolution to 321 taps and retain 96/192/
   384 kHz controls. This is reference convergence, not a source-level or phase
   fit. Default and refined results must remain visible together.

The RIR Fourier bridge is independently checked against direct `freqz`
evaluation. Uniform frequency grids use SciPy's chirp-Z transform for efficient
evaluation at the exact requested frequencies. No spatial interpolation,
per-receiver normalization or peak alignment is used.

The bounded evidence comprises 21 matched cases, four sample-rate controls,
450 atmospheric coefficient checks and eight checksum-verified native captures.
Over one million per-source complex sample/frequency comparisons are included.
At nominal 192 kHz/321 taps, maximum group level discrepancy is approximately
0.010904 dB and maximum group phase discrepancy is approximately 0.206735°
over the declared relative-test domain. Full errors and excluded near-null
samples remain in the machine-readable evidence.

Laboratori uses the existing explicitly labelled ideal-source scenarios and
exact retained point/mapping coordinates. This comparison checks captured
unoccluded propagation with a bounding-room reference and independent ISO
attenuation; it does not qualify visibility through the full theatre geometry.
Visibility is independently checked in controlled non-convex and finite-door
rooms, including reversed application triangle winding.

This establishes scoped agreement for the calibrated direct point model. It
does not validate SPPS room responses, reflection/diffraction/wave behavior,
manufacturer directivity/phase, cabinet near field or real-world room accuracy.
The wider S00/S02/S03/S04/S05 and scientific/platform gates remain separate.
