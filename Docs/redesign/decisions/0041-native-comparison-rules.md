# Native comparison rules

Approved by the user: 2026-12-03 (Europe/Madrid).
Status: approved requirements. The bounded native implementation is recorded in
[Decision 0042](0042-native-scenarios-inspection-comparisons-reports.md); broader
scientific, production and platform qualification remain pending. This records the rules agreed
before implementation, not a claim that the native Compare controls work today.
Owners: A04/S01 contracts, B4 result/query adapters, B5-01 scenarios and input
summaries, B5-02 comparison, B5-03 reports/persistence and S02 references.

## Principle and eligibility

Inputs may change deliberately. Automatic calculated differences require a
common measurement basis. Different materials, source settings or geometry are
expected study alternatives; identical input, source-asset or geometry hashes
must not be blanket prerequisites for comparison.

Evaluate eligibility per quantity, receiver/sample and frequency selection,
rather than declaring two complete runs comparable or incomparable. Distinguish:

1. A supported numerical difference on a common basis.
2. A useful contextual comparison, with the differing basis labelled and no
   unsupported automatic difference.
3. An operation the retained data cannot support, with a precise reason.

Runs are immutable evidence. Compare their captured inputs and results, not the
current editable Model. Any two eligible runs may be compared, including runs
from the same scenario. Scenarios organize alternatives; their names do not
establish scientific compatibility. Cross-project comparisons need explicit
coordinate and receiver/surface correspondence.

## Changes between runs

| Change | Required behavior |
| --- | --- |
| Material or absorption | Permit direct comparison at matched observations. |
| Source position, aiming, power or directivity | Permit comparison; list the changed excitation and calibration basis. |
| One source versus two | Permit comparison as sound-system alternatives on a compatible energy basis. The level change includes the changed excitation/power; do not normalize it away silently. |
| Room geometry | Permit comparison wherever observation locations and measurement definitions correspond. A changed physical mesh alone is not a rejection reason. |
| Receiver/group rename | Renaming alone does not affect compatibility. Matching names alone do not prove correspondence. |
| Receiver moved | Permit explicitly labelled comparison between locations; do not silently present it as a before/after result at the same seat. |
| Grid spacing, cell footprint or receiver radius | Permit inspection together. Automatic pointwise differences need equivalent measurement supports or an explicit qualified conversion. |
| Particle count or random seed | Permit comparison with settings visible. Numerical variation is not proof of an acoustic improvement. |
| Engine, mode or version | Do not reject solely by name/version. Establish compatible quantity, calibration, sampling and derivation semantics before enabling automatic differences. |

Changed-input summaries must expose relevant acoustic and numerical changes.
Several inputs may change together; the interface must not attribute the result
to only one of them. Small differences must not acquire invented significance or
uncertainty estimates; convergence and scientific validation remain separate.

## Spatial correspondence and groups

Use persistent identities/correspondence, captured coordinates, coordinate frames
and measurement footprints. Row numbers, triangle indices, names and unqualified
nearest-neighbour matches are insufficient. Numerical rounding tolerance must not
turn a physically moved receiver into an unchanged observation.

For Laboratori, Baseline stalls versus modified stalls may support a difference
map. Stalls versus balcony is a comparison of distinct seating areas; do not
invent cell correspondence between those levels. Display-group names are not
measurement definitions: compare the captured receivers/samples belonging to
the chosen groups.

Added, removed or unmatched receivers remain identifiable. Compare an explicitly
reported common subset where valid; mark unmatched regions unavailable. Missing
baseline data must not become zero. The same rule applies to partial band or
metric coverage: one missing result must not disable unrelated valid comparisons.

Keep receiver estimator identity separate from display triangulation. A legacy
cover-grid estimate with inherited clipped-piece values and an actual-area
polygon estimator are not equivalent merely because their displayed polygons
look alike. Follow Decision 0037's versioning and qualification requirements.

## Quantities, calibration and frequency

Check physical quantity, units/reference, weighting, source summation/coherence,
normalization, calibration, sampling definition and metric derivation. Differences
in source count are intentional alternatives; incompatible summation or unknown
calibration cannot be ignored.

Use Total SPL against Total SPL, C50 against the same C50 definition, and T20
against the same T20 definition. Direct SPL, total SPL, pressure-based levels,
intensity-based levels and different RT estimators cannot be silently substituted
because their displayed units resemble each other.

Frequency selection must have the same actual band definitions and band list:

- A 1 kHz octave differs from a 1 kHz third-octave band.
- Broadband means its actual captured bands, not an assumed universal range.
- Seven selected third-octave bands do not represent every intervening band.
- Custom ranges remain continuous, with no missing interior bands.
- Where compatible raw data exists, explicitly aggregate onto a common basis;
  do not infer missing bands or hide a convention/coverage conversion.

Retain declared band conventions and metric editions, following the agreed
European EN/ISO convention where applicable; unknown definitions stay unknown.
Decision 0029 remains authoritative: aggregate additive linear energy first,
then derive levels/parameters. Do not average dB, band RT or clarity values as a
substitute for a parameter derived from the combined response.

## Time, derivation and normalization

Different recorded durations are not automatically incompatible. A 2.5 s and a
5 s run may be comparable:

- Display responses on their declared common time reference and identify their
  recorded extents. Never fill unrecorded time with assumed silence.
- Integrated levels require equivalent integration windows, or evidence that
  both captured the complete relevant response. Common-window processing needs
  the required underlying data; an already summed scalar map alone is not proof
  that a different window can be reconstructed.
- Compare T20/T30 when each response independently supports the chosen valid fit.
  A valid T20 does not make an invalid T30 available.
- Different time steps can require explicit energy-preserving rebinning. Do not
  simply interpolate dB traces or equate contributions from unequal bin widths.
- Preserve timing/delay differences. Do not automatically align response peaks.

Absolute SPL comparison establishes level differences. Independently peak-
normalized curves support decay-shape inspection, not absolute loudness/gain
claims. Any normalization, timing adjustment, rebinning or common-window
postprocessing must be explicit and retained in exports/reports. Never infer
pressure phase or coherent interference from energy-only responses.

## Differences and display

Use **Alternative B − Reference A** consistently:

- SPL 60 → 63 dB: +3 dB.
- T20 0.9 → 0.7 s: −0.2 s.
- Positive does not automatically mean better.

Missing values, invalid fits and undefined zero-energy level ratios remain
unavailable, with their reasons. Do not substitute zero or a fictitious finite
dB floor.

The original A/B maps share one absolute colour scale. The difference map has a
separate signed scale centred on zero. Manual limits remain manual; automatic
comparison limits must use a common basis for the two original maps rather than
independently making their colours look similar. Synchronize compatible spatial
views. Show coverage, exclusions and restrictions precisely, for example
“T30 unavailable: insufficient decay,” while retaining valid SPL/T20 comparisons.

## Shared contracts, reports and acceptance

One Python-owned comparison eligibility/query policy must serve maps, plots,
tables, numerical exports and reports. The simpler historical design-lab guards
must not become blanket production rules requiring identical engines, meshes or
all input settings. No wire schema change is implemented by this document.

Comparison/report definitions bind to immutable run IDs, selected quantities,
actual bands, matched observations and groups, measurement/derivation versions,
time windows, normalization, adjustments, legends, changed inputs and validity
reasons. Retain them reproducibly in the planned `.isimpa` study workflow without
rewriting historical captures. Reprocessing retained data is distinguishable from
starting SPPS; a new simulation requires an explicit calculation action.

Acceptance fixtures must cover each change/coverage case above, including the
one-versus-two-source case, changed geometry with fixed observations, moved
receivers, unequal supports, sparse broadband, octave/third-octave mismatch,
unequal time windows/bins, normalization, invalid T30 with valid SPL/T20, and
unmatched/missing samples. Establish conversion and numerical tolerances through
S02 before qualifying automatic differences. Verify all consumers and save/reopen
use the same decision and retain provenance. These requirements do not close
A07/A06, production task states, or scientific/platform qualification.

## Related decisions and reference

- [Result frequency aggregation and manual legends](0029-result-frequency-aggregation.md).
- [Versioned native project format](0036-isimpa-project-format.md).
- [Legacy versus polygon-aware sampling](0037-spps-polygon-aware-receiver-sampling.md).
- [Multiple mapping-group views](0040-mapping-group-views-and-results-review.md).
- [AFMG colour-scale guidance](https://www.afmg.eu/sites/default/files/2025-01/EASE_5-TE_UsersGuide.pdf#page=129):
  independently adjusted map scales hinder absolute-level comparisons.
