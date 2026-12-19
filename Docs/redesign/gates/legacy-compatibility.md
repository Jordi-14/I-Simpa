# Legacy-project, result and extension compatibility

## Current local beta observations — 17 December 2026

The [distributable beta record](distributable-beta-20261217.json) extends the
earlier bounded evidence. Its source-pinned local observations are separate from
the full production/platform requirements in the historical matrix below.

| Cases | Local beta checks | Scope still separate |
| --- | --- | --- |
| `COMP-01–04` | All ten corpus archives open and save/reopen with exact entity properties, geometry buffers and 575 retained non-document members, including 413 historical report members. Original hashes are unchanged. | Additional exporter/provider variants and stock-GUI resaves |
| `COMP-05` | Historical tables/maps/paths, typed reader errors, captured provenance, deferred dataset identities and exact result buffers have regression checks. | Remaining quantity/version corpus and scientific qualification |
| `COMP-06/09` | Unknown XML, namespace declarations, opaque assets/container metadata, unsupported schemas and required features have preservation/rejection tests. | External extension-package variants |
| `COMP-07/08` | Native path/save guards, external file changes, corrupt input, interrupted replacement, retained checkpoints and recovery have regression checks. | Current-revision other-platform filesystem and clean-machine observations |
| `COMP-10` | Bundled standalone libsimpa utility smoke; versioned application tools/hooks and session-only trust are exercised. Legacy wxPython toolkit extensions are explicitly unavailable in the modern host; opaque data is retained. | Wider third-party extension inventory and toolkit migration |
| `COMP-11` | Current inputs reach fresh bundled TetGen/SPPS and real tables/maps/responses; exact result save/reopen passes. Earlier controlled upstream comparisons retain their source identity. | Wider scientific and stochastic qualification |
| `COMP-12` | Reviewed CAD correspondence, split/merge, receiver bindings, unmatched inputs, Undo and saved update reports have regression checks. | Further CAD/exporter variants and human acceptance |

The generated migration report records its container transition; it is not
treated as an unchanged original raw asset. Read-only mounted-installer checks
prove use of the bundled runtime on the tested Mac, not another clean machine.

## Full compatibility requirements and historical evidence

Updated 2026-12-02 (Europe/Madrid). Requirements reconciled; production
qualification pending. Owner: integration/fixtures with the owning feature task.

Compatibility is a design and data-contract requirement from A03/A04/S01,
independently of when New/Open screens are prioritized. Read-only/headless
fixtures can progress during browser-first design. Full app rebuilds are not a
prerequisite for ordinary frontend review; installed-runtime proof is required
later. Preserve the corpus and existing evidence in [baselines.md](../baselines.md).

The states below concern the redesigned production workflow. Recorded baseline,
adapter and browser tests are retained supporting evidence; they do not qualify
these complete cases on all required platforms. Each owner records actual
pass/fail/not-run subcases, versions, inputs, hashes and artifacts.

| ID | Required case | Completion evidence | Production state |
| --- | --- | --- | --- |
| COMP-01 | Read original projects | Stage/open representative old `.proj` archives without overwriting originals; distinguish editable project XML from archived run XML. Original archive hashes stay unchanged. | not run |
| COMP-02 | Preserve project meaning | Geometry/units/normals, groups and material bindings, spectra/directivities, source/receiver types and coordinates, mapping domains, fitting zones, volumes, environment and method parameters retain their meaning and references. | not run |
| COMP-03 | Save an upgraded copy | Explicit migration/version report; safe staging/verification/replace; original protected; failure cannot falsely clear dirty state or damage a previous good file. | not run |
| COMP-04 | Reopen the copy | Persistent identities and external face/mesh references survive; reopening reproduces assignments, objects and supported inputs. New fields and unknown preserved data round-trip. | not run |
| COMP-05 | Archived results and inputs | Native result formats/versions remain readable with their original estimator, units, bands, timing and geometry/run context. Unknown provenance remains unknown; energy does not acquire fabricated pressure phase. | not run |
| COMP-06 | Unknown extension data | Preserve unavailable-extension subtrees and assets losslessly; do not silently drop or execute them. Explain unsupported editing and keep recovery possible. | not run |
| COMP-07 | Relocate and relink | Spaced/Unicode paths, case sensitivity and platform separators work; missing assets are explicit; relinking live study assets cannot rewrite historical run evidence. | not run |
| COMP-08 | Corruption/interruption/recovery | Failed extraction/open, corrupt/truncated archives, interrupted saves and recovery are safe and actionable. A failed operation cannot replace the current good document or become a successful run/save. | not run |
| COMP-09 | Future unsupported schemas | Explicit safe rejection or read-only access; no silent downgrade, mutation or overwrite of unknown content. | not run |
| COMP-10 | Three extension lanes | Qualify standalone `libsimpa` utilities, model/application API integrations and toolkit-dependent extensions separately, with explicit supported/migrated/unavailable status. | not run |
| COMP-11 | Native effective inputs and outputs | A real material/source/receiver/configuration edit reaches native engine inputs. Preserve deterministic anchors and justified stochastic convergence/uncertainty. Separate old behavior from independently validated scientific corrections. | not run |
| COMP-12 | Geometry revisions and references | Qualified CAD identities/correspondence preserve or explicitly review material, receiver, Space and extension references, including split/merge/unmatched cases. Atomic undo, save/reopen and archived runs satisfy Decision 0001. | not run |

## Integration and gate boundaries

- A03 inventories the existing corpus, supported behaviors/formats/extension
  lanes and remaining measurements. S02 extends numerical references without
  becoming a prerequisite of A03.
- A04/S01 specify migration, unknown-data handling, identity and scientific
  semantics. They do not claim those runtime guarantees already work.
- A05 demonstrates COMP-01–05 and the applicable COMP-11 path in one actual
  old-project round trip, after reviewed frontend design.
- B1 persistence/recovery gates qualify their relevant cases; B2 adds reviewed
  CAD updates; B3/B4 qualify frozen inputs and actual historical/new results;
  B5 qualifies supported extension migration.
- B6-03/R01/R02 require the applicable full corpus and extension matrix on all
  required platform lanes, alongside [platform qualification](platform-qualification.md).
  A not-run required check prevents its compatibility/release claim.

Document backward reading, upgraded writing and any optional old-version export
as separate promises. Retain raw archives/assets/results and their hashes.
Neither an unchanged `.proj` extension nor successful browser JSON save/reopen
establishes compatibility with the stock application.

## Approved format/sampler subcases — 2026-12-02

Add these required subcases to the existing matrix; production states above do
not change merely because the requirements are approved:

- COMP-01–04/06–09: protect `.proj` originals; migrate to versioned `.isimpa`;
  preserve complete inputs, unknown data/assets and identities; exercise atomic
  save/reopen/recovery, large real studies and unsupported required features.
  `.isimpa-study` is a historical one-time conversion input only, never a third
  production save format; synthetic results cannot become native by migration.
- COMP-02–04/09/11: qualify a named legacy `.proj` export profile. Faithful
  export and explicit refusal of incompatible input are both required fixtures;
  do not silently substitute covering rectangles for polygon-aware measurements.
- COMP-05/11: retain historical sampler/algorithm identities and raw results.
  New SPPS polygon cells use actual areas and matching crossing contributions;
  legacy rectangle/scene-surface/point behaviour stays on its legacy path.
  Test independent analytical controls, topology/contribution ownership,
  passive-receiver effects, stochastic convergence and estimator versioning.
- COMP-12: preserve source-part lineage and sampling definitions through CAD
  revisions, split/merge operations, Undo/Redo and `.isimpa` round trips.

See Decisions [0036](../decisions/0036-isimpa-project-format.md) and
[0037](../decisions/0037-spps-polygon-aware-receiver-sampling.md). Planned
scientific corrections require independent evidence; current render clipping or
the existing triangular-area cleanup does not qualify the new estimator.


## Bounded native authoring evidence — 2026-12-02

[Decision 0038](../decisions/0038-native-project-authoring.md) and
[native-authoring.json](native-authoring.json) add local integration evidence for
COMP-01–06/08–09/11 subcases: real migration, modern save/reopen, retained unknown
data, actual inputs/results, protected originals, corruption/future-feature
rejection and committed-input recovery. A core legacy input export is readable;
unsupported polygon export is refused. This evidence does not change the full
production matrix above: stock-GUI resaves, the complete corpus and all required
platform lanes remain unqualified.
