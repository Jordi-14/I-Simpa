# Decision 0024 — Engine-specific frequency capabilities and European conventions

Date: 2026-12-01 (Europe/Madrid). Status: browser shared-selector implementation; native integration and engine qualification pending. User preference: follow European
standards where applicable, including when regional conventions conflict.

## Frequency authority

Frequency support belongs to a versioned method/backend/output capability, not a
single hardcoded application band array. Declare spectral representation (band
energy, complex narrowband pressure, discrete modes, or other typed data), exact
supported band definitions or frequency-domain constraints, configurable sampling,
receiver/output restrictions, backend version and qualification/provenance.
A minimum/maximum alone cannot describe arbitrary grids or disjoint support.

The legacy adapter keeps its verified 27 nominal centres, 50 Hz–20 kHz. A proposed
20 Hz–20 kHz or 20–400 Hz capability is illustrative until its backend is verified.
A wave solver's numerical resolution/mesh, source data and boundary/material data
can further restrict a particular run's usable range; executable, qualified and
input-supported frequency ranges are distinguished. Missing input coefficients
stay missing. No automatic endpoint extrapolation to create apparent validity.

## European convention

Prefer the applicable EN adoption and its declared edition, using the UNE-EN
adoption when a Spanish deliverable requires it. For ordinary octave/third-octave
representation use EN ISO 266:1997 preferred-frequency labels and EN 61260-1:2014
base-10 exact band centres/edges. Verify editions/amendments at implementation or
qualification time. Filter specifications do not themselves certify a propagation
solver. Standard band definitions do not mandate a 20 Hz or 50 Hz lower limit.

Keep nominal labels separate from exact centres and edges. Expose Frequency band
for band results and Frequency for individual-frequency data; an individual
pressure sample is not a band SPL. Converting narrowband pressure to band energy
requires an explicit, qualified derivation and spectral normalization.

A required project/report standard takes precedence for that deliverable. When
conventions conflict, prefer the applicable European standard by default, record
the edition/choice, and make genuine incompatibilities explicit. Preserve original
imported standards, grids and units; never relabel ANSI/base-2/unknown data as EN
without a declared conversion. No universal conformity claim follows from labels.

## Calculate and Results

Use **one shared frequency-band selector for the whole calculation**, per the
user's clarification. A band is available if at least one active method supports
it (the union of declared capabilities). Each method calculates the intersection
of the shared requested selection with its own supported bands. There are no
separate per-method selection panels or common-range presets. An expandable
Coverage by method disclosure explains each effective subset. If a method has
no selected supported bands, preflight blocks with an actionable explanation.

Changing methods keeps the requested selection. A selection unsupported by every
active method remains visible for explicit removal; it is not silently discarded.
Unselected unsupported bands are disabled. Narrowband backends with unverified
capabilities remain unavailable rather than borrowing a band grid. Current
connected browser methods retain the verified legacy 50 Hz–20 kHz band list;
20 Hz or 400 Hz limits have not been invented for unavailable engines.
Unsupported bands are disabled even when retained as an old selection. Clear or
Remove unavailable bands provides explicit recovery without making them runnable.

This supersedes the earlier per-configuration *selection* proposal. Capabilities
and effective captured coverage remain method-specific; user selection is shared.

Capture requested/effective grids, band bounds, representation, standard edition,
capability version and input validity alongside each dataset. Results selectors,
charts, exports and reports consume that captured axis, independently of live
engine capabilities. Comparisons use genuinely compatible common data and explain
omitted coverage; interpolation, rebinning and resampling are explicit derivations.
Older files keep their original axes and unknown metadata without fabricated
standards claims. No native scientific/platform gate changes.

## References

- [European adoption of ISO 266](https://www.evs.ee/en/evs-en-iso-266-1999).
- [EN 61260-1:2014](https://www.evs.ee/en/evs-en-61260-1-2014): filters may cover any desired frequency range.
- [EN filter standard and base-10 definition](https://ecommerce.sist.si/catalog/standards/clc/9a944474-ebbf-4b61-89de-e7eda807ffb4/en-61260-1-2014).

## Browser implementation evidence

The shared selector, capability union and effective intersections are implemented
in the browser adapter. Captures include the requested axis, effective per-output
method bands and EN base-10 display definitions. Scalar/response queries, chart
inspection, export guards, reports and comparison compatibility consume captured
coverage. Older captures without convention metadata remain readable and are not
silently declared equivalent to new convention-bearing captures.

Focused contract, browser, calculation-plan, portable-study, result-discovery and
response/report suites provide supporting evidence in the prototype verification
manifest. No native range extension, full European conformity or scientific/platform
qualification is claimed by this frontend implementation.
