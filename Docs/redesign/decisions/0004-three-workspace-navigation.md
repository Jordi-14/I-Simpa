# Decision 0004: Model, Calculate and Results

Date: 2026-11-28 (Europe/Madrid).
Status: accepted by the user; browser implementation and scoped checks complete.

## Decision

Use exactly three primary workspaces: **Model | Calculate | Results**.
This supersedes the four-workspace navigation in the original brief and earlier
references. Compare remains a prominent mode within Results. Task identities,
scientific scope, native parity requirements and architecture ownership remain
in force; no numerical or desktop gate is passed by this navigation change.

- Model prepares geometry, materials, sources, receivers, spaces and acoustic
  inputs. Retain the accepted Model/source-creator experience.
- Calculate requests outputs, selects their scope/method, exposes relevant
  settings, validates and supervises execution. The name includes statistical,
  propagation, derived-metric, coherent and wave calculation responsibilities.
- Results explores captured runs and contains Single run and Compare runs modes.
  Keep reference/alternative selection, changed-input summaries, compatibility
  guards, linked responses/maps and numerical exports. Reports and figure-export
  workflows belong here under B5-03; the navigation change does not implement
  the full reporting system.

Comparison is an analysis operation rather than a separate preparation stage.
Methods do not create more primary workspaces. Use one interface without
competing layouts/control presets or mandatory study-objective forms.

## Context and activity

Always distinguish the editable scenario from the viewed captured run. Selecting
or comparing historical results cannot replace the editable model. Calculation
activity is reachable globally and remains dockable/floatable/detachable. It can
remain visible while editing Model or analysing Results; job inputs remain frozen.
A completed run can be inspected in Single run mode. Legacy #simulate links map
to Calculate and #compare links map to Results comparison.

## Scope and next design work

The browser implements this navigation, comparison relocation, context display
and global activity access, plus SVG map exports with synthetic-data labels.
At acceptance, existing calculation controls remained a demo setup.
[Decision 0005](0005-output-led-calculate.md) and
[Decision 0006](0006-workspace-panel-roles.md) implement the subsequent output-led
sheet and panel layout. The remaining detailed calculation design covers: output selection first,
source/receiver/space scope, capability-aware methods and effects, relevant
frequency/time/spatial settings, workload estimates, validation and execution.
Section 14's planned capabilities remain visible in that design without claiming
unavailable engines. Reuse compatible propagation/response data for requested
metrics; do not fabricate phase from energy or run calculations through display
changes. New waveform/array/wave capabilities retain their scientific gates.

## Verification

The browser checks primary navigation, comparison selectors, context separation,
unchanged model data, Single run return, global activity and old-link redirects.
Other earlier four-workspace tests require navigation-selector updates before
being rerun; their old records remain historical evidence. This is not full
legacy, numerical or packaged-platform qualification.
