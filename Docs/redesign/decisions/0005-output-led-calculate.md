# Decision 0005: Output-led Calculate

Date: 2026-11-28. Status: implemented as an interactive browser design preview;
user review pending. Supersedes Decision 0004's retained engine-first setup.

## Problem and structure

Choosing an engine, particle count and duration does not explain which acoustic
questions a calculation answers. Calculate now starts with named quantities and
short physical descriptions, grouped into sound levels, time/room response,
intelligibility, coherent sound and low-frequency waves. Users select any relevant
outputs directly. There are no objective forms, competing layouts or presets.

One scrollable calculation sheet contains outputs, source/receiver scope, method,
frequency/accuracy, and review/run. [Decision 0006](0006-workspace-panel-roles.md)
replaces the original embedded explanation column and inherited Model docks with
one independent Calculation details panel and an on-demand Project reference.
Calculation activity remains separate and globally accessible; the idle job
panel no longer consumes the calculation sheet.

## Selection and physical meaning

Direct/total level, energy echograms, T20 and C50 have synthetic preview paths.
C80, STI, coherent level, phase/transfer response and wave/mode fields are visible
and selectable to inspect requirements, but prevent execution. They are not
silently downgraded. Phase/transfer covers comb filtering and delay alignment;
coherent level includes idealized arrays, while specific line arrays require
qualified distributed source data. Wave modes and driven pressure fields share a
future wave backend. Hybrid calculation remains a separately qualified algorithm,
not addition of complete energy and coherent fields.

The current preview associates supported quantities with SPPS energy data and
shared derivations. Classical Sabine/Eyring estimates remain in Room Properties;
they cannot supply point maps or echograms. Final method choice must be supplied
by versioned backend capabilities, including physical components, exclusions,
receiver support, frequency validity, calibration and platform availability.
No numerical capability is qualified by these controls.

## Scope and persistence

Calculation requests are optional additions to schema-2 project settings and
capture output IDs, source IDs and point/mapping receiver IDs. Existing projects
open with no outputs selected and all enabled acoustic objects as initial scope.
Changes are undoable and saved through the existing project mechanism. Scope
selection does not disable, delete or modify Model entities or cut geometry by
Space. Existing receiver grids are reused; echograms require point receivers.

All Run actions share request validation: output required, supported capability,
nonempty enabled source/receiver scope, frequency bands, positive integer particle
count, positive duration and existing model checks. Captured runs retain the
complete original project plus request; synthetic samples use receiver scope.
New run quantity options disable unrequested metrics. Existing legacy demo runs
without requests retain their prior views. Underlying synthetic arrays remain a
fixture and do not predict effects of source inclusion, power or directivity.

## Remaining design and integration work

The controls are an interactive design baseline. Replace fixed method mapping
with capability-backed choices and shared-data reuse. Complete EDT/T30/C80 and
other legacy metric inventory, decay-fit and response quality, reflection-path
inspection, per-source contributions, signal groups/DSP/phase references, STI
speech/noise/edition inputs, wave boundary/mesh/convergence settings, hybrid
partition review, and versioned resource estimates as the corresponding paths
are designed. Do not expose meaningless particle controls for future wave or
coherent execution. No native solver runs in this prototype.

Runtime and memory are explicitly unestimated until backend calibration; only
requested particle launches are counted. Environment/material/noise editing stays
in Model rather than duplicated configuration. Final desktop parity and numerical
qualification remain governed by the full plan.

## Verification

`qa/calculate-workflows.mjs` exercises output selection, persistence between
workspaces, unsupported-request blocking, receiver requirements, model isolation,
idle panel visibility and captured completed requests. TypeScript/build and a
standalone smoke check accompany delivery. Physical-device and native numerical
qualification are outside these browser checks.
