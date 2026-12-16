# Browser project lifecycle

Updated 2026-11-29. Implements the browser-design portion of
[Decision 0013](decisions/0013-browser-project-lifecycle.md). It supports A02;
production task/gate states remain separate.

## Approved production format direction — 2026-12-02

[Decision 0036](decisions/0036-isimpa-project-format.md) sets **.isimpa** as the
normal new-project format and **.proj** as legacy import/compatibility-checked
export. Internal schema/required-feature versions provide compatibility control.
Retire `.isimpa-study` production output; only retained historical prototype
fixtures need one-time conversion, keeping synthetic data labelled as such.

The implementation record below describes the earlier browser prototype; its
`.isimpa-study` writer is not the approved production format. The bounded native
workflow now implements `.isimpa` read/write, new room/initial DXF intake, actor
creation/import, atomic saves, reopen/recovery and explicit legacy-export checks.
See [Decision 0038](decisions/0038-native-project-authoring.md) and the
[native guide](native-authoring.md). Full compatibility/platform qualification
remains S01/A04/B1-03/B6-03 work; the historical design-lab behaviors below are
not blanket claims of native binding coverage.

## Entry points

| Action | Destination / behavior |
|---|---|
| File → New project; Ctrl/Command N | Name and optional dimensioned rectangular room; no objectives wizard. Empty projects expose Import/Create room/Add source. |
| File → Open project file; Ctrl/Command O | Stage and review a Workbench, old prototype-input JSON or supported native archive before adoption. |
| Project-title button; File → Recent projects | Local projects, counts, modified dates, independent copies, reversible archive/restore. |
| File → Save project file; Ctrl/Command S | Capture/verify/download a complete portable project; unfinished editor drafts are reviewed first. |
| File → Save project file as; Ctrl/Command Shift S | Explicit file name, contents and format; project naming is a separate command. |
| Header Editing scenario; File → Scenarios | Select/copy/remove editable alternatives while keeping immutable run evidence. |
| File → Import / Update geometry | Read actual DXF, review units/frame/matches/materials/omissions, Apply once or cancel. |
| File → Original imports | Download protected originals; source-model files remain embedded with their inputs. |
| Project manager → Geometry references | Review retired selection membership, scene-bound sampling dependencies and update reports. |
| File → Recovery | Recover an earlier input checkpoint as a separate local project. |
| File → Examples & lifecycle demo | Start a self-paced walkthrough using the existing EASE theatre and a real generated DXF revision. |

Independent browser windows for existing panels keep one live document. File
shortcuts forwarded from those windows use the same lifecycle actions. Enter
repeat remains a Model-tool command; saving/opening files never becomes an
accidental repeat command.

## Data contract

`Study` format `isimpa-workbench-study`, schema 1 owns an ID, name, created/
modified times, monotonic input revision, active scenario, scenario input records,
captured `Run` records and original `StudyAsset` records. Projects retain schema-2
input shape and explicit project/scenario IDs. Entity IDs correspond between
scenario copies; identity is qualified by project and scenario context.

Files contain `manifest.json`, `study.json`, separately stored run JSON and
content-addressed original assets. Hash/size checks precede document replacement.
Modern bundle reading does not merge unrelated browser library state into frozen
inputs. Unknown JSON data is carried; unknown native XML/archive members remain
in the original `.proj` asset. Missing or future data is rejected/explained,
never turned into a zero-valued result.

Native source files are not edited in place. An exported original returns the
original bytes, while supported working edits belong to the Workbench project.
Every historical run has its own scene, source/material definitions, sampling,
request and calculation provenance. A newly opened project cannot inherit the
previous project's catalog or optional coordinate fields.

## Local storage and failures

The IndexedDB stores are `projects`, `runs`, `assets`, `recovery`, and `meta`.
Project/checkpoint records reference immutable chunks rather than duplicating
every run and binary file per edit. Original asset names/roles belong to project
descriptors even when payload bytes are deduplicated. Current and checkpoint
records use the same atomic transaction. Working drafts remain distinct from
committed input state.

The header says Saved in this browser, Saving, or Session only. File export is
a separate explicit operation. If quota/storage fails, inputs remain usable in
memory, accessible from Recent, exportable and retryable. Other unstored local
working projects still receive close protection after a project switch.
Concurrent-writer conflicts keep both versions; a read/preview does not grant a
stale writer a new save token. Unsupported/corrupt files, stale reads/previews and
cancelled operations leave the active document intact.

Recovery is a browser capability, not a guarantee against the user deleting
browser data. Portable files are the relocation/backup path. Native atomic OS
replacement, file handles/dialogs and crash behavior still need desktop-host
qualification.

## CAD preservation and review

The viewer reuses the existing Three.js navigation cube and mouse/trackpad
controls. Before/Proposed share the same preview camera. Rows identify retained,
changed, new and ambiguous faces and explain evidence. Locate highlights actual
staged geometry. Unit/frame controls show transformed dimensions/origin and
never silently move actors. Coordinate changes refresh correspondence review.

New faces have no acoustic material by proximity. Retained identities keep
names, groups, front/rear material, activation and geometry protection. Local
geometry overrides, front/back reversal and changed boundaries require review.
Ambiguous matching has a manual destination. Explicit split/merge parent links
are stored; conflicting definitions are not averaged.

Locks protect changed/retired faces. Unsupported input, removals and opening an
enclosure are explicit decisions. Apply records the original asset and a report,
preserves previous definitions, updates verified selection lineage and marks
unresolved dependencies. Cancel/stale/failure never partially edits the project.
The established one-command Undo/Redo restores inputs while retaining completed
runs and source originals.

## Current support and limits

| Input | Browser scope | Evidence / pending boundary |
|---|---|---|
| `.isimpa-study` schema 1 | Complete prototype inputs/scenarios/synthetic runs/original assets; integrity checks and unknown JSON preservation. | Browser/file/IndexedDB tests; native desktop persistence remains unqualified. |
| Old prototype `.json` schema 2 | Input migration, including custom materials/source assets and sparse spectra; original JSON retained. | Old format never stored historical runs; none are invented. |
| Native `.proj` | Editable configuration outside archived reports; mesh versions 1.0–1.2 reader, finfo 32/64-bit count headers; common actor/environment/spectrum projection and protected full archive. | Actual tutorial fixtures; complete native fields, native result interpretation and edited stock-format writeback are pending. Missing reference-library values stay missing. |
| ASCII DXF R12–2018 headers | 3DFACE, polyface, closed planar 3D polylines, nested block rotation/scale/translation and OCS; m/mm/cm/ft/in, reviewed axis/offset. | Analytical fixtures and EASE-theatre generated round trip; a specific external CAD/exporter qualification remains pending. |
| Unsupported DXF | Binary, solids, curves/2D-only drawings, array inserts and unsupported entities are rejected or counted for explicit partial review. | No implicit extrusion, solid conversion, healing or guessing. |

Prototype budgets: up to 64 MB compressed/128 MB expanded project files, 20 MB
DXF, 5,000 modeled entities, 20,000 map samples, 100 scenarios/runs, and bounded
recent recovery history. These are disclosed prototype limits, not production
performance targets. UI numerical solver outputs remain synthetic; statistical
Room Properties retain their separate calculation identity.

Production parsing belongs behind Python. This preview pins `dxf-parser` 1.1.2
and `fflate` 0.8.3 (MIT) rather than replacing native engines or adding a general
CAD modeler. References: [DXF parser source](https://github.com/gdsestimating/dxf-parser),
[fflate](https://github.com/101arrowz/fflate), and Autodesk's
[OCS](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-D99F1509-E4E4-47A3-8691-92EA07DC88F5.htm)
and [arbitrary-axis algorithm](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-E19E5B42-0CC7-4EBA-B29F-5E1D595149EE.htm).

## Verification record

Review checkout: branch `redesign/1.4`, HEAD
`b055ea29d056393d84d2fc8dbf4c1dc864a16655`. This implementation is uncommitted
workspace work; unrelated native experiments and earlier changes were preserved.


`qa/project-lifecycle-contracts.mjs` checks identity/isolation, immutable evidence,
wire round trips, integrity/future files, units, nested transforms/polyfaces,
CAD correspondence, locks, stale/retired references and atomic Undo.
`qa/project-lifecycle-workflows.mjs` follows the actual demonstration and opens a
real legacy tutorial. `qa/project-lifecycle-safety.mjs` exercises real IndexedDB
writer conflicts, storage failures, recovery copies and asynchronous stale/cancel
paths. The standalone/offline suite and relevant existing-workbench regressions
are recorded with exact current counts and artifact hashes in
`web-prototype-v2/qa/verification.json` (workspace-relative path).

No COMP/CAD/DXF production gate is declared passed by browser implementation.

Final current evidence: **437 checks across 21 suites passed**, including 37
lifecycle contracts, 23 main demo checks, seven editor/native-import checks,
19 storage/race/cancel checks and 11 production-offline checks. Existing source,
receiver, room, Calculate, Plan/3D, window and navigation regressions pass.
TypeScript and the standalone production build pass. Planning consistency
separately passes 991 checks and 11 planning regressions. Artifact/sample hashes
and carried historical checks are explicit in the verification manifest.

## Walkthrough usability (2026-11-30)

Decision 0015 records the user's positive lifecycle review and two focused fixes:
the guide moves by its title bar, retains its position across steps/minimize, and
keeps its controls in view on resize. Steps now identify File → Scenarios, File →
Update geometry and File → Recovery; outlined buttons open the existing commands.
A smaller, self-contained room is planned for an optional built-in beta/production
walkthrough through Help/Examples. The browser theatre remains the current fixture.
