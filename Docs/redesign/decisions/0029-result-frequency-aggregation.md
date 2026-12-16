# Decision 0029 — Result frequency selection and energy aggregation

Date: 2026-12-02 (Europe/Madrid). User approved individual bands, broadband and
custom ranges; custom ranges must be continuous, with no skipped interior bands.
This supersedes the earlier single-band-only **result display** decision. It does
not change engine band capabilities, input spectra or calculation requests.

## Interaction

One Frequency selector lists individual captured bands, Broadband (all calculated
bands), and Custom range. Only Custom range exposes From / To endpoint controls.
Endpoints are inclusive. No checklist, arbitrary subset, inferred missing band or
interpolation. Gaps in a captured octave/third-octave axis prevent a custom range
across that gap. Broadband may sum a sparse capture, but is labelled all calculated
bands and reports its actual count/coverage, never a universal 20 Hz–20 kHz claim.
Unknown band conventions cannot establish multi-band continuous custom ranges.

Opening a native result retains its prior individual-band default (1 kHz when
present). Results-only selection does not modify inputs, start another job or
change archived results. Exports include selection, actual band list, reference,
units and weighting. Range controls use the same component in native Results and
the design prototype. Broadband remains Z/unweighted; this adds no A/C weighting.

## Shared calculation policy

Python owns native aggregation and postprocessing. Queries/details accept an
optional typed FrequencySelection (single / broadband / range); old bandId-only
requests remain valid. The existing bandId anchors the first selected captured
band. Pages and analyses echo the selection. Stale-response guards compare both
identity/generation and the semantic selection, regardless of JSON key order.

Quantity.spectralAggregation explicitly opts an adapter into energy_sum. Missing
capability means no aggregation. The shared resolver checks actual captured bands,
continuous range coverage and common linear energy units/reference, established
calibration, no per-band normalization and unweighted basis. Native SPPS point
Pa² contributions and surface Pa² / W/m² quantities opt in. Other methods may use
the same path only after establishing these semantics; no engine-name assumptions
or universal frequency limits live in the selector.

Sum native linear values per time bin/map cell, then convert to dB. Recompute the
Schroeder curve, EDT, T20/T30, C50/C80 and fit-quality checks from the summed time
response. Never average dB, individual-band RT, clarity or separately normalized
curves. Missing/invalid component samples remain unavailable rather than becoming
zero. All-zero sums retain zero energy, with no finite dB floor.

Design-prototype direct/total SPL maps, point values, 3D maps, comparison and
exports use stable logarithmic energy sums on their synthetic common scale.
Comparison subtracts aggregate levels after aggregation, not per-band dB
differences. Compatibility must hold for every selected band. Synthetic scalar
RT/clarity and separately peak-normalized/saved-path traces lack the required
energy basis and keep single-band selection with an explanation. Native combined
parameters are available because their calibrated energy response is retained.
Spectral charts continue showing individual frequency values.

## Validation and scope

- Eight Python resolver/service tests cover backward compatibility, inclusive
  ranges, missing interior bands, rejected quantities, missing data, recomputation,
  page identity and rejected arbitrary-list requests.
- Thirteen frontend contract checks cover selection, octave grids, stable dB sums,
  unavailable samples, derived-output guards and stale selections.
- Native live-browser checks exercise the recovered Elmia run's individual,
  broadband and continuous-range responses/maps without submitting another job.
- Existing wire and native-service regressions remain required. Source/build
  hashes and final browser evidence are recorded in the accompanying gate.

This change does not establish convergence, measured agreement or platform/A07
qualification. The earlier recovered run retains its unverified exit warning.

## Follow-up — manual legend limits remain manual

User feedback: changing frequency or mapping surface must retain manual colour
limits. Auto limits should adapt only when the user was already in Auto mode.
Native legend state is now an explicit auto/manual union, independent of data
loading. Editing either limit freezes both displayed bounds; frequency, surface,
run and point/map navigation do not reset them. Auto range explicitly restores
adaptive limits. A visible mode label distinguishes the two states. Manual bounds
are finite and ascending. This affects display only; values outside the bounds
saturate at the end colours without changing the underlying results.

Evidence: `qa/native-legend-range-browser-results.json` exercises one-bound edits,
manual limits across frequencies/surfaces and point/map navigation, and explicit
return to Auto mode. No solver or project-edit action is performed by that check.
