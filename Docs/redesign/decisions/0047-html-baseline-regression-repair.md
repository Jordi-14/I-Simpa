# 0047 — Restore the HTML interaction baseline in the native workbench

Date: 2026-12-05 (Europe/Madrid).
Status: implemented and verified within the recorded scope; human and full preservation acceptance remain pending.

The HTML design is the interaction baseline. Passing a collection of native
workflows does not establish that its information architecture and contextual
controls were preserved. The missing no-selection overview exposed that gap.

This review compares `web-prototype-v2/src/components.tsx`, `main.tsx`,
`room-properties.tsx`, group tools, shared menus, docking and Results with the
native adapters. The archived `I-Simpa Workbench 02.html` stays unchanged.

| Finding | Repair |
|---|---|
| Empty Properties showed entity/triangle diagnostics | Restore room dimensions, enclosure status, enclosed volume, area, object count and access to Room Properties/scenarios. |
| Detected Spaces were buried in a separate utility | Show editable names, individual volumes and Select boundary directly in the overview. |
| Room Properties lost its tabs and used a generic utility dialog | Restore Geometry, Absorption, Reverberation, Noise and Environment with real native data. Scope selects an actual enclosed space; independent spaces never receive one combined RT. |
| Geometry inspection could trigger acoustic recomputation | The overview is geometry-only. The room panel calculates estimates explicitly, retains previous values and marks them stale after relevant changes. |
| Material/room docking had no shared native sidebar target | Use one docking target and a Properties / Room Properties / Materials selector. Floating and separate-window editors retain ownership and drafts. |
| A single face skipped its metadata editor | Restore name/group editing alongside material assignment and protected-geometry actions. Display actual geometry-derived area rather than an uninitialized legacy area field. |
| A mixed selection could be presented as only its surfaces | Show shared properties for all selected identities. Bulk updates validate atomically and undo together. Surface assignment is available only for an all-surface selection. |
| Native tree omitted creation and source-context routes | Restore fitting/room shortcuts and source creation, line/import/editor context actions. The tree footer uses the current project name. |
| Group organization lost drag/drop, hierarchy rename and custom colours | Restore same-kind tree drops, hierarchy rename, guarded empty-group removal and persistent group colours independently of materials. |
| New-source picker could display an existing source | Show Unsaved new source for a creation draft. |
| Check model reduced to one method-availability message | Present detected enclosure/space status, boundary locations, actor prerequisites and method availability without pretending meshing has run. |
| File/Examples was disconnected | Open actual installed example assets and provide the workflow guide. Original example files remain protected. |
| Workspace changes could hide drafts and later reset them | Guard workspace transitions and calculation Apply; restore the actual owning editor, including Room Properties and Materials. |
| Move on sources/receivers only focused an absolute coordinate field | Restore the shared numerical displacement/rotation dialog used by Move and keyboard M. |
| Unrelated project snapshots reset hidden editor drafts and the source tab | Merge refreshed values with outstanding local edits, flag overlapping changes, and reset tabs only when the edited identity changes. |
| Room saves allowed tabs/close to race the pending request | Share room busy state with the workbench, disable tab/close while saving and display progress. |
| Room absorption omitted the material-area breakdown and internal panel exposure | Restore real material-area totals; enclosure surfaces count once and internal sheets count both exposed sides with their native material. No new SPPS side-specific physics is claimed. |
| Native keyboard adapter omitted Model shortcuts, including Escape | Restore Model shortcuts and global New/command focus; preserve text editing and separate-window key forwarding. Escape closes menus independently of model selection. |

Geometry-only diagnostics distinguish planar or enclosed internal sheets from
unclosed room components. These are input checks, not a new qualified meshing or
scientific geometry validator. The actual solver preparation remains authoritative.

Native noise is stored per point receiver. The Noise tab edits those actual
unweighted band spectra, filters them by the selected detected space, and uses
the shared interpolation logic. It does not fabricate the design prototype's
example room-noise values or claim that a project-wide inheritance provider has
been connected. Environment remains project-wide and reaches native inputs.

## Explicit scope boundaries

The approved single Open command, engine-specific bands and energy-based
broadband/range controls remain in place. Actual native capabilities determine
method/output availability. Unsupported DSP/manufacturer evaluation, individual
reflection paths from SPPS time bins, independent front/rear surface physics,
current-standard STI and installed OS/toolkit integration are existing engine or
production-plan gaps, not features silently implemented with synthetic data.
They remain in the preservation ledger; no removal or full parity is approved.

Verification uses isolated copies. The user preview is updated only after checks,
with before/after evidence for project identity, authoritative inputs, geometry,
run IDs and modified state. Corrected derived area readouts are identified
separately from physical input changes. No original project or historical capture
is rewritten by the review.


## Verification and handoff

The regression pass records 13 passing browser checks, 45 targeted backend tests,
and one additional internal-panel exposure test. The final single-room visibility
refinement has two final-build checks; three focused DOM-driven Safari checks use
the final matching build. Single-room projects retain Whole project scope without
a redundant Spaces list; multiple rooms expose independent names and volumes.
Generic specialist writes now share busy state with the workbench, lock their
edit fields and cannot be closed during commit. Read-only playback controls
remain usable while data loads.

The active preview remains on port 4199. Before/after proofs retain project and
scenario identities, every normalized physical property, geometry, all three run
IDs/states, selection and clean state. Surface area is now derived from geometry;
13 corrected area readouts are explicitly separate from physical input changes.
All 15 supplied fixtures and the archived HTML remain unchanged.

This is incremental evidence with recorded build identities; it is not acceptance
of all 246 retained cases. Existing production/engine gaps and all 70 task states
remain unchanged. See [the gate](../gates/html-baseline-regressions.json) and
`Native workflow review/HTML baseline regression review 2026-12-05/review.html`.
