# Decision 0009: Output approaches and shared Method settings

Date: 2026-11-28 (Europe/Madrid).
Status: user accepted the proposal; implemented as a browser design baseline.
Research: [calculation interface references](../research/calculation-interface-references.md).
Refines Decisions 0005–0008. No native method is qualified by this UI work.

## Output-level selection

Selecting an output reveals its **Calculation approach**. The default is visible,
explained and changeable. A **Settings** action focuses the corresponding shared
configuration. Unselected outputs do not show decorative selectors. When the
catalog describes only one compatible configuration, show its name and explain
that this is the current build's coverage rather than a mathematical limitation.
Imported distinct configurations of the same method remain selectable separately.

New direct-only requests default to a direct-field preview. SPPS is the available
room-energy preview for Total SPL and the existing response/decay/clarity outputs.
A newly selected output reuses an active compatible demo configuration where
possible. Existing bindings stay unchanged, including explicit overrides and
previously automatic choices. Removing and reselecting an output restores its
choice and tuning. An explicit **Use shared SPPS calculation** action offers reuse
when a separate compatible configuration is active; there are no confirmation
modals or alternate layout/quality presets.

The pure method catalog distinguishes compatible output types, physical meaning,
parameter requirements and demo/planned availability. It describes direct-field,
SPPS energy, classical/statistical room field, coherent direct/early pressure and
wave paths. Energy methods cannot be selected for phase. Classical estimates
cannot supply fitted T20 by relabeling an RT estimate. C80 and versioned STI
remain unavailable derivations even when a compatible propagation configuration
exists. Choosing a planned path preserves that choice and blocks execution with
an actionable reason; it never substitutes SPPS silently.

## Shared Method settings

Rename the method section **Method settings**. Show one card per active
configuration, with **Used by** outputs and only relevant controls:

- Direct-field preview: requested geometric-obstruction handling.
- SPPS preview: particles per band and response duration.
- Planned classical field: Eyring/Sabine reverberant-field model where relevant.
- Planned coherent early paths: reflection order and early-response duration.
- Planned wave path: upper frequency and target mesh size.

The same engine with different configuration IDs/settings is not automatically
one calculation. Global source/receiver scope and applicable energy bands are
shared by this request; future per-output scope must extend the compatibility
key before work can be reused. Review shows actual configuration groups and
outputs. Restore defaults applies to one configuration and its declared users.

Common third-octave selection moves to **Frequencies**, without duplicate particle
or duration controls. Wave/coherent requests do not present those energy bands
as their own frequency grid. Environment/materials/source definitions/noise stay
in Model. STI exposes its metric identity and diagnostic masking choices with the
output, separately from propagation settings; its service remains blocked.

## Persistence and compatibility

Prototype schema-2 settings gain an additive versioned request:

- `planVersion: 1`.
- `approaches[outputId]`: `configurationId` and automatic/explicit/legacy origin.
- `configurations[id]`: method ID, optional label and parameter settings.
- Optional `metricSettings.sti`: declared standard and masking flags.

Edits use the existing undoable document commands. Reading the legacy request
creates a compatible read model; editing materializes it. Legacy SPPS requests
retain their common SPPS configuration and saved particle/duration settings.
Legacy classical requests retain a planned classical configuration, or an
explicit adapter-review block where the old output cannot be mapped honestly.
They are not converted to SPPS automatically. The old global method field is
retained for prototype-format compatibility, not used as the execution authority
for a versioned request. Native XML/project translation remains a separate gate.

Unknown approaches/configurations and unsupported parameters remain blocked;
malformed structures, reserved IDs and unsupported request versions are rejected.
Only active configurations participate in validation and the work plan. Runtime
validation uses active method data requirements, so direct-only preview does not
require unused room-absorption/scattering inputs. Excluded source objects do not
block selected sources. Echogram-only groups use point receivers.

## Captured runs and truthful execution

Before execution, freeze the resolved request in the run snapshot. Each captured
calculation records its ID, method/label, used outputs, settings, effective source
and receiver IDs, bands, catalog version and **synthetic-preview** execution
identity. Subsequent edits cannot rewrite it. Results shows the captured approach
for the current quantity and a read-only disclosure of its requested settings.
CSV includes method provenance. Unrecorded old approaches remain identified as
legacy/unknown rather than inferred from today's editable model.

Two paths are interactive **synthetic** previews: direct-field and SPPS energy.
Neither executes a physical solver or applies the requested effects numerically.
The job remains the existing scripted driver; configuration groups describe the
intended execution plan, not several native processes already implemented.
All new native adapters, coherent/wave calculations, additional derivations,
scientific defaults and convergence/quality checks retain their existing gates.

## Verification

`qa/calculation-plan-contracts.mjs` covers defaults, explicit choice preservation,
sharing, distinct configurations, legacy migration, invalid/unknown settings,
capability restrictions, effective receiver scope and immutable captured settings.
`qa/output-approach-workflows.mjs` checks the actual selectors, Settings links,
shared tuning, planned-path blocking, STI separation, persistence, frozen runs,
result/CSV provenance and responsive layout. Existing Calculate, mapping, 3D,
navigation and figure-export workflows are rerun. The standalone file receives
an offline method-selection and execution smoke test.
