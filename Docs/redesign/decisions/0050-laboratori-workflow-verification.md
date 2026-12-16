# 0050 — Real Laboratori workflow verification

Date: 2026-12-06 (Europe/Madrid).
Status: bounded integration verified; human and scientific acceptance separate.

The user asked the agent to exercise the real workflow before handing it back
for human review. The review uses an isolated service on port 4207 and a copy of
`Laboratori ceiling study.isimpa`. The user's unsaved acceptance study on port
4199 and the original Laboratori file are not replaced.

The browser exercise opens the 615-surface theatre, retains its original two
scenarios and 13 runs, calculates Baseline, creates an independent treatment,
changes the 45 roof surfaces' material and one source's power, calculates the
treatment, inspects native maps/cells/3D mappings and receiver responses, compares
the two stalls groups, exports values and a self-contained report, then saves
and reopens a separate `.isimpa`. A fresh Python service independently verifies
the saved scenarios, runs, comparison, material assignments and report bytes
without launching calculations. Accepted reference and alternative run IDs,
exact settings, screenshots and checksums are recorded in the evidence below.

Two product defects were found and corrected:

1. A source's finite but extremely quiet, unselected 50 Hz band blocked a global
   power reduction and calculations at unrelated bands. Effective-level limits
   now determine per-band capabilities and validate the bands requested by a
   run. Non-finite source spectra remain invalid. Export retains the complete
   native source frequency table: filtering that table to the requested bands
   violates the current native reader's layout expectations. Focused source,
   calculation-scope, preparation and authoring regressions pass (35 tests).
2. Saving a comparison changes the project revision. Comparison queries now
   refresh with that revision, clear stale results while loading and display
   query errors locally. The wire error envelope also accepts every one of the
   53 command operations, so a valid stale-context error is not misreported as a
   malformed protocol variant. Contract/error regressions pass (20 tests).

The portable study retains test history: 13 original runs plus four new attempts.
Only Run 15 (Baseline) and Run 17 (Acceptance treatment) form the accepted pair.
An early scenario-switch automation mistake and a rejected exporter experiment
are explicitly excluded from the result comparison rather than deleted.

Open finding L01: Room Properties identifies the main approximately 3672 m³
enclosure and small closed components. Closed components alone do not establish
independent air spaces; reflector solids need proper geometry classification.
No arbitrary size threshold or automatic geometry modification is applied.

The calculations use 100,000 particles/source/band, 3 s, four contiguous bands
(500, 630, 800 and 1000 Hz), two sources, seven point receivers and 46 mapping
surfaces. This establishes workflow operation, not convergence or agreement with
EASE. Unqualified decay fits remain unavailable. A07/full legacy parity,
installed-host/platform/scientific acceptance and production task states are
unchanged.

Evidence: [verification record](../gates/laboratori-workflow-acceptance.json),
`web-prototype-v2/qa/laboratori-acceptance-20261206/` and
`Native workflow review/Laboratori acceptance 2026-12-06/review.html`.
