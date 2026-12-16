# Decision 0031 — Compact controls for captured results

Date: 2026-12-02 (Europe/Madrid).

User feedback: Results wasted vertical space and repeated a fixed output catalogue
with grey unavailable choices. Only calculated outputs should be selectable.
This supersedes decision 0030's disabled placeholder quantity tabs in Results;
it does not change the calculation-planning catalogue or native command bindings.

The native result picker now derives its views from captured supported datasets.
SPPS point energy responses expose Echogram; captured surface levels expose Total
SPL (or Total intensity level for the corresponding quantity). Missing families,
unsupported datasets and unavailable data never become output options. One family
is shown as a current-value label, rather than a redundant choice. Switching to a
run with different coverage selects an actually available family. Unavailable
results retain their explanatory messages without producing selectable outputs.

Captured run, output, receiver/surface and frequency share a content-sized wrapping
bar. The duplicate receiver-domain selector and an empty group filter are removed.
Each output already identifies its domain; the receiver field label changes with
it. Receiver names omit opaque ID suffixes; duplicate names receive an ordinal.
Single-receiver captures show the receiver directly without a one-item dropdown.
Frequency steppers use compact arrows and appear only for individual-band views.
Broadband/custom choices are absent when aggregation is unsupported or only one
band was captured. Native compact selectors omit the duplicate coverage sentence;
the inspector and selector tooltip retain actual coverage/weighting information.

Only the result-query presentation changes. Frequency aggregation, mask handling,
physical units, frozen capture identity and explicit manual/auto legend state
remain unchanged. Decay/clarity quality indications remain available within the
point response; an unreliable derived estimate is not silently hidden as though
no calculation had been attempted.

The controls use their own presentation component and stylesheet, backed by the
shared frequency selector. No new backend commands, calculations or project edits
are required. Evidence is recorded in `gates/compact-captured-results.json` and
`qa/compact-native-results-browser-results.json`: live data plus isolated subsets
of actual descriptors exercise both-family, point-only, surface-only and
unavailable results. No synthetic values are substituted and no native run is
submitted. This is a UI regression review, not scientific/platform/A07 acceptance.
