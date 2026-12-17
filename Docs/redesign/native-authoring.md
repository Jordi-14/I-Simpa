# Native authoring workflow

Updated 17 December 2026. The current workflow and source-pinned qualification
are recorded in the [implementation overview](current-status.md),
[desktop guide](desktop/README.md) and [clean-checkout recipe](reproducible-build.md).
The local service prints its URL. The recorded development session uses port
4196; preview addresses identify processes on that machine.

## Start or reopen a study

File → New project offers an empty project or a rectangular room with three
dimensions in metres. A new room contains real physical surfaces and native
reference materials, with no inherited tutorial sources, listeners or results.

File → Open project accepts `.isimpa` and legacy `.proj`. Imported originals are
protected. In the browser, Save downloads a complete separate `.isimpa` and
retains a managed copy. Native desktop Save/Save As uses guarded filesystem
paths and detects external changes. Recent projects and Recovery use the host's
recorded paths and checkpoints. File → Original imports downloads retained input bytes.

The recorded local beta study contains two scenarios, 29 runs, two comparisons
and one report. The initial 29-run opening takes about 54 seconds on the recorded
machine. Loading/compatibility closeout is the active follow-up. Historical
captures retain their geometry, receiving layout, estimator and band definitions.

## Build a new calculation

1. Choose File → New project, enter a name, choose the rectangular room and its
   dimensions. Alternatively choose Empty, then File → Import room geometry.
2. Create → Source opens the docked native creator. Enter its position and sound
   power, then Create source. Line sources create a batch of point sources.
3. Create → Point receiver creates a listener; Receiver array creates a grid.
   Create → Mapping surface accepts three or four planar corners and grid spacing.
   The last determinable missing quadrilateral coordinate completes to the plane.
4. Select physical surfaces in Project structure and assign a material. Materials
   opens actual native definitions; custom edits and assignments are undoable.
5. Calculate selects actual supported receiver outputs and source/engine bands.
   Configure particle count, duration, time step, mode, extinction and receiver
   radius. Run selected outputs performs fresh geometry preparation, TetGen
   meshing and SPPS; Calculations shows progress, failures and retained logs.
6. Results displays only captured outputs. Point receivers provide time-bin energy
   responses and supported decay parameters; mapping surfaces provide native
   levels on their captured geometry. Existing single/broadband/continuous-range
   frequency and manual legend-range behavior is retained.
7. Save `.isimpa`, reopen the downloaded file and inspect the same objects and
   captured runs. Source/directivity/import assets travel with the file.

The verified quick room uses 10 × 8 × 3 m, a source at (2,2,1.5), a listener at
(6,5,1.2), a triangular receiving area at z=1.2 m, 5,000 particles, 0.5 s and
1 kHz. This is a short integration check, not a recommended convergence recipe.

## Initial geometry and source imports

Initial DXF intake imports room geometry into an empty scene. Existing projects
use **Update geometry** to stage the replacement bytes, coordinate conversion,
correspondence and conflict decisions. Review occurs before one atomic Apply.
Unchanged boundaries retain their acoustic data; split/merge, retirement and
reference decisions are recorded with Undo/Redo and save/reopen.

The reviewed ASCII DXF adapter supports 3DFACE, closed 3D POLYLINE, polyface,
MESH and transformed nested/arrayed INSERT content. Units, up-axis and origin
conversion share the same review. EASE-AREAS and supported receiver metadata
identify receiving domains. Unsupported spatial entities and external references
receive diagnostics. Other declared geometry formats use their existing staged
adapters. [CAD revision specification](decisions/0062-reviewed-cad-revisions.md)

Check model reports air/solid boundaries, gaps, coplanar overlaps, assignments
and placements. Locate selects the actual owners and frames the finding.
Nested solids are excluded from enclosed air; ambiguous closed boundaries have
an explicit role. The preflight uses the selected actor scope and accepts a
representative interior point for concave mapping domains.
[Air-region behaviour](decisions/0065-dependable-air-regions-and-local-beta.md)

The source editor's Import path supports:

- Layout CSV: `name,x,y,z,group,horizontal,vertical,roll,lw_db,delay_ms,trim_db,directivity`.
  Choose layout units; roll must be zero. The dummy prototype's source-layout
  template is accepted for supported directivity choices.
- Sound-power CSV: `frequency_hz,lw_db` (also accepted power-column aliases).
  Values are absolute band sound-power levels. Missing bands remain unavailable.
- Native XHN text balloon: complete 5-degree frequency/angular tables. Imported
  data is used by native preparation; arbitrary EASE/GLL/manufacturer files are
  not accepted as if they were XHN.

Preview precedes source-layout creation. All imports capture originals, preserve
stable IDs and use one undoable command. Duplicate/delete apply to editable actors;
protected physical room faces are not casually removed or repositioned.

## Save, export and recovery semantics

`.isimpa` schema 1 preserves authoritative native XML, original assets, unknown
optional data, stable identities, frozen runs and raw results. The reader rejects
corruption, unsafe paths, identity mismatch, unknown required features and future
schemas. Current upload limits are 256 MiB for project archives, 64 MiB DXF,
8 MiB CSV and 32 MiB native balloons; expanded-project budgets also apply.

Legacy `.proj` export is an explicit core-input compatibility operation. It is
checked for receiving footprints, sampling versions, air/solid domains,
scenario/report state and other required semantics. Unsupported legacy profiles
receive explicit blockers. Warnings describe annotation limitations. Export does not clear
unsaved edits or replace the modern save point. Full legacy-GUI resave equivalence
and four-platform file associations remain unqualified.

Save/Discard/Cancel protects project changes and active source/material/calculation
drafts when changing projects. Apply source/material forms before Save or Run.
Committed commands are checkpointed; unsubmitted form text is not a recovery
promise. Restart restores the active working inputs and retained runs. A storage
failure reports session-only state; download a successful save before ending that
session. Recent checkpoint history is bounded to the latest plus nine previous
entries.

## Reproduce locally

From the sibling frontend directory, run `npm run build`. Then from the I-Simpa
repository root:

```sh
python3 scripts/run_native_web.py --port 4191 --storage build/native-web/my-study
```

Use a free port/storage when another preview is running. Existing local compiled
SPPS/TetGen binaries are required; `--engine` and `--mesher` select alternatives.
A standalone `file://` HTML keeps the design lab but cannot invoke Python/SPPS.
The HTTP service is local to this computer; keep its storage to retain recovery.

Automated browser scripts are `qa/native-authoring-browser.mjs`,
`qa/native-authoring-imports-browser.mjs` and
`qa/native-authoring-lifecycle-browser.mjs` in `web-prototype-v2`. They require an
owned fresh review service/profile and Chrome CDP selected by
`ISIMPA_QA_CDP_PORT`; never point destructive QA at a user's active study. The
backend suite includes `tests/workbench/test_native_authoring.py`.

Polygon-aware SPPS sampling v1 is implemented (Decision 0056). New receiving
polygons record crossings within actual retained cells and normalize by their
areas. Old definitions retain the labelled covering-grid approximation until an
explicit SPPS sampling upgrade; old captures are unchanged. The Intel desktop
alpha is implemented. Broader revised-CAD, method, legacy-workflow and
scientific/human/platform requirements retain their individual gates.

## Choosing objects and watching a calculation

Sources & receivers now chooses the Model-active objects for this calculation.
Expand Sources, Point receivers or Mapping surfaces; use checkboxes or search and
Include/Exclude matches. Apply settings or Run commits this request selection.
Model activation remains unchanged, and the selection survives `.isimpa` save/
reopen. An excluded source's spectrum or balloon does not restrict selected
sources' available frequency bands. Outputs require a selected receiver of the
appropriate type.

Two selected sources produce one combined-energy SPPS run, without phase
interference. To inspect each source separately, run each individual selection.
Progress appears in Calculate and the workspace bar; preparation is indeterminate,
then SPPS supplies a percentage. Calculations shows active and queued work before
older runs. See Decision 0039 for request, persistence and recovery semantics.

## Viewing stalls and balconies separately

In Results → Total SPL, open **Mapping groups**. Leave PLATEA_FRONT and PLATEA_REAR
checked to see both stalls groups, or click **Only** beside BALCONY. The checklist
stays open for multiple changes; Escape closes it. All restores every captured
group, while Clear produces an explicit empty view. The surface list, counts,
hover labels, value table and exports follow this selection.

This filters existing results and never changes calculation participation or
reruns SPPS. Frequency and manual dB limits stay fixed. Group choices are retained
per run during the session, including when switching to an echogram and back.
[Decision 0040](decisions/0040-mapping-group-views-and-results-review.md) records
these semantics and the accompanying Results/Calculate layout corrections.
