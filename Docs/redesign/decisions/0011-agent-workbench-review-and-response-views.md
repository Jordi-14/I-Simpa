# Decision 0011: Agent workbench review, point responses and comparison scales

Date: 2026-11-29 (Europe/Madrid).
Status: implemented corrections from the user's requested agent self-review.
This records an agent/browser walkthrough, not representative-user acceptance or
numerical/native qualification. A07 and the scientific gates remain open.

## Review scope and observed defects

Review the existing-study loop across Model, Calculate, Results and comparison:
approaches/shared tuning, mapping-only Plan/3D, point and echogram-only responses,
comparison/exports, validation/save-reopen, and panel/window behaviour.

The [before record](../../../../web-prototype-v2/qa/review-before-findings.json)
captures the reproduced issues:

- Echogram-only opened an empty Total SPL map and an unrequested 73.6 dB readout.
- Its chart stopped at 0.8 s despite a captured 2 s response setting.
- Difference mode overwrote the ordinary SPL query range with -10 to +10 dB;
  returning to Single kept the wrong scale.
- A separately reproduced receiver-selection case left L07 below its table's
  viewport instead of revealing the linked selected row.

## Response is a primary result

For captured point-response data, **Echogram** is an explicit result choice next
to the requested scalar quantities. Its primary canvas is the response chart,
with a point-receiver selector and captured time window. Switching to a scalar
quantity restores its map/spectrum workflow. Mapping/level-only runs do not gain
an unrequested response choice.

A response-only request does not expose a fabricated scalar value, map legend
or scalar table column. Its optional receiver panel is a compact coordinate/
selection table, avoiding a duplicate response plot. Choosing a receiver reveals
its selected row within that table without opening a closed panel or scrolling
the whole workbench. Detached tables use their owning window's frame scheduler.
Response-only spatial comparison is explained as unavailable; selecting a
reference without scalar data cannot expose unrequested fixture values.

Chart and time-series CSV share one deterministic **synthetic** response helper.
It reads the captured SPPS configuration duration (legacy run inputs as fallback),
not the live editable setting or a hardcoded 0.8 s window. The preview is relative
energy normalized to peak 1 / 0 dB, with an explicit -80 dB displayed-level floor.
It is not a calibrated pressure impulse response or native SPPS result. Native
responses must eventually consume authoritative response datasets rather than
this fixture generator. The helper covers short/long windows without invalid
values and keeps the 50 ms marker inside the captured range only.

Response CSV identifies the selected receiver, band, captured duration,
normalization, method and synthetic scope. Figure export captures the actual
response SVG, not a missing spatial map or a Total SPL label.

## Independent comparison presentation limits

Keep one scalar dataset query for run/quantity/band/domain/filter/selection.
Absolute limits remain on that query. Difference presentation keeps separate
per-metric signed limits; the inspector and exported difference figure consume
the visible signed scale. Changing difference metrics uses the appropriate
dB/seconds scale. Returning to Single restores the absolute limits, including
custom limits, and re-entering comparison retains its own settings.

This is presentation state, not another editable project or numerical dataset.
Reference/alternative values and the subtraction direction remain explicit.
Spatial SVG exports now include the visible numeric colour scale; this also
makes a signed-difference figure distinguishable from an absolute field.

## Save/reopen scope stays explicit

Current prototype JSON exports input studies: geometry, objects, materials,
approach/configuration bindings and settings. The action is named **Save prototype
inputs…**, its message identifies input-only persistence, and Run history states
that calculated demo runs are session-only. CSV/figure exports retain viewed data.

Full run-history/project-bundle persistence, native project opening/migration,
geometry import/update and recovery belong to the next browser project-lifecycle
work. This correction does not pretend those workflows have been delivered.
Old schema-2 input files remain readable.

## Evidence and limits

The agent walkthrough uses visible-control hit tests/actual clicks for core
response/calculation/comparison actions, actual prototype input serialization and
file reopening, linked receiver checks, responsive layouts and CSV/SVG inspection.
Existing method, mapping/3D, enclosure, panel/detached-window and Model regression
suites complement it. Production standalone response and scale transitions are
also checked with networking disabled.

Record exact suite counts/current artifact hashes in the sibling prototype's
verification manifest. [The review report](../reviews/2026-11-29-workbench-review.md)
records findings and what remains. These checks do not replace human usability
sessions, physical Magic Mouse/trackpad/multiscreen tests, native OS dialog checks,
all-platform packaging or scientific validation. No task/gate is closed by this
agent review.
