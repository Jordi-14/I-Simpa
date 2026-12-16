# Decision 0001: preserve acoustic work across external CAD revisions

Date: 2026-11-27 (Europe/Madrid)

Status: accepted product requirement; implementation and qualification pending.

Primary task: **B2-05**, with the **B2-06** integration gate. Related contracts
and tasks: A04, B1-01, B1-03, B2-02, B2-03, B3-02, B3-04, B5-02 and B5-03.

## Product decision

External CAD remains a normal way to create and revise complex rooms. A complete
CAD editor inside I-Simpa is not required for this fork. Focused acoustic editing
such as treatment panels, transformations and simple primitives remains useful,
but is not a prerequisite for preserving work during a CAD round trip.

The fork must support **Update geometry…** on an existing project. Revising a
ceiling, adding reflectors or changing a room in CAD must not require rebuilding
the material database, sources, receivers and calculation setup from scratch.
Uncertain correspondence must remain explicit and reviewable. Preservation of
user data does not mean pretending that every new face has a known assignment.

This requirement concerns modeling and revision. It introduces no mandatory
objectives, targets or study-brief setup forms.

## Direct DXF entry and revision

Accepted requirement added 2026-11-27: I-Simpa projects must import `.dxf`
directly through **Import geometry…**, and accept a revised DXF through
**Update geometry…**. Users must not have to convert it manually to another
format. This does not require I-Simpa to export CAD or become a full CAD editor;
CAD remains the geometry authoring source for the repeated CAD → I-Simpa → CAD
revision → I-Simpa workflow.

Before implementation, A02/A07 must document the DXF version/entity matrix and
qualify a proposed CAD/exporter path. Minimum scope includes 3DFACE and polyface
mesh geometry, layers/groups, block instances and nested transforms. Units,
origin, axes, orientation and tessellation policies must be explicit. Missing
units require user confirmation in preview; unsupported entities must be listed,
never silently omitted. Define behavior for binary/text variants, curves,
solids, external references and 2D-only drawings; do not imply support until
qualified. Optional partial import requires an explicit review of omissions.

DXF handles or names are correspondence evidence only within a qualified source
and exporter workflow. Do not assume they survive editing, copying, block
expansion or re-export. Detect collisions and qualify instance identity; retain
logical source surfaces across triangulation where supported. Apply all existing
ambiguity, split/merge, preservation and transaction rules to DXF updates.

| ID | Case | Acceptance condition |
|---|---|---|
| DXF-01 | Direct initial import | Open a supported DXF from a new and an existing project without manual conversion; preview and commit usable 3D geometry and layer/group mapping. |
| DXF-02 | Units and transforms | Equivalent supported unit variants, missing units, translated/rotated/nested block instances and axes produce reviewed dimensions and orientation; no silent scale assumption. |
| DXF-03 | Unsupported or invalid input | Malformed, unsupported-version/entity, missing external-reference and 2D-only fixtures receive actionable diagnostics; Cancel/failure leaves the project unchanged; any partial import is explicit. |
| DXF-04 | Revised DXF in the same project | Complete repeated CAD edits and direct DXF updates with CAD-01 through CAD-12 preservation and conflict rules, including reordered/tessellated geometry and changed/colliding handles. |
| DXF-05 | Scientific and persistence meaning | Verify geometry dimensions/normals, assignments, spectra and effective engine inputs, plus atomic undo/redo and save/reopen; later real run/report checks follow CAD-13 gate boundaries. |
| DXF-06 | Published support boundary | Record actual CAD/exporter/DXF versions, entity and text/binary support, fixtures, parser dependency/license/packaging and limitations; document unsupported content and manual repair burden. |

B2-02 owns initial DXF parsing/preview; B2-05 owns revision correspondence;
B2-06 requires all six checks with pass/fail/not-run evidence. A07 reviews the
interaction and support proposal, not a claim that production import works.

## Existing behavior and its limitation

Stock I-Simpa can replace geometry in the current project and offers **Keep
existing group** with an **Association maximum distance**. It attempts to recover
old surface-group membership from the new faces' positions. The material
definitions and other project data are distinct from those recovered links.

The audited preview implementation records old triangles/groups, queries each
new face's center against the old geometry, and selects the closest eligible
non-pointer group within tolerance. This is useful evidence for minor changes;
it does not establish reliable identity after a move, split, merge or addition.
For example, a new reflector near a wall must not inherit the wall's material
just because it is close, while the same tilted ceiling may remain identifiable
despite moving away from its previous location.

References:

- [I-Simpa import options](https://i-simpa-wiki.readthedocs.io/fr/latest/import_options.html#keep-existing-group).
- [I-Simpa File menu](https://i-simpa-wiki.readthedocs.io/fr/latest/menu_file.html).
- Audited base `929a5c8e5f590b189f29155faeff8670f3699479`:
  `src/isimpa/data_manager/projet.cpp`, `LoadScene`,
  `BuildFaceGroupAssociation`, and `LoadFacesFromModel`;
  `src/isimpa/manager/modelRetriever.cpp`, `GetGroupByDotCoord`.

## Matching and identity policy

Use a combination of identity, geometry evidence and explicit review:

1. **Prefer reliable source identities.** Capture source-model identity,
   object/instance identity and surface/sub-element identity where the CAD
   application and exporter preserve them. Qualify these by source and revision;
   a filename, display name, row number or triangle index is insufficient.
2. **Keep logical acoustic surfaces independent of tessellation.** Store the
   relationship between an acoustic surface/group, the source geometry and its
   exported triangles. Export reordering or retriangulation alone must not erase
   assignments when reliable correspondence is available.
3. **Verify identity evidence.** Detect missing, duplicated, recycled and
   cross-instance IDs. An ID alone does not resolve an ambiguous split or merge,
   nor prove that copied metadata identifies the same object.
4. **Use geometry as a fallback and a consistency check.** Consider boundary or
   shape agreement, overlap, orientation, area, adjacency and source grouping
   together with distance. Document tolerances and qualify them against fixtures.
   Do not invent a numerical confidence percentage without validation.
5. **Require review when evidence is insufficient or contradictory.** Expose
   the reason and candidate correspondence. Never choose a nearby winner merely
   to fill an assignment, and never average conflicting material properties.

Some formats/exporters will not carry dependable IDs. An exporter integration
or companion mapping file may be needed for a qualified workflow. A mapping file
must refer to actual source identities/revisions and integrity records; it must
not claim to recover identity from unchanged names alone.

Start by qualifying one dependable CAD-to-I-Simpa round trip. Record the CAD
application/exporter version, format, identity support, units, coordinate
conventions and limits. Extend support using evidence, rather than promising
lossless updates for every import format.

## Update geometry interaction

1. Open the existing project and invoke **Update geometry…**. The previous
   source reference can be offered as the starting file location.
2. Stage the revised input and show units, axes, origin, transformed dimensions,
   groups and geometry diagnostics before changing live project state. Identify
   coordinate-system or scale changes. Do not silently recenter the study or
   move sources and receivers.
3. Show old/new geometry together or side by side, with **Locate** actions for:
   unchanged matches, identifiable changed geometry, new surfaces, removed
   surfaces, splits, merges and ambiguous/unmatched items.
4. Preview retained assignments, proposed inheritance, conflicts and unresolved
   references. Explain the match evidence. Allow corrections to be reviewed
   before acceptance. A new surface is unassigned unless the user explicitly
   chooses an assignment or default; missing data must not become a silent zero
   or an unrelated nearby material.
5. Apply the accepted update as one atomic, undoable command. Geometry assets,
   identity maps, assignments and dependent references change together. Preserve
   a recoverable previous revision. Cancel or failure leaves the project intact.
6. Invalidate a staged update if the editable project/source revision changes
   while it is being prepared; do not apply stale correspondence results.
7. Save a migration/update report and preserve the result across save/reopen.
   Unresolved items remain visible and block calculations that require them.

The user should only need to resolve genuinely changed or uncertain items.
Opening the review does not authorize a destructive replacement.

## Preservation rules

| Revision | Required behavior |
|---|---|
| Unchanged wall or floor | Retain verified identity, group membership and material assignment. |
| Same identifiable ceiling, now inclined | Retain its assignment; flag changed geometry and review orientation-sensitive semantics. |
| New panel, including one near an old wall | Classify as new; do not infer its material solely from proximity. |
| One surface split into several | Propose inheritance only with reliable parent/child evidence; record lineage. |
| Several surfaces merged | Require compatible acoustic meaning or an explicit conflict decision. Different materials must not be silently reduced to one. |
| Removed surface | Retire its live geometry, preserve prior data in revision history, and identify dependent references requiring attention. |
| Unknown correspondence | Preserve the previous records for review; do not silently discard work or fabricate a match. |

Additionally:

- Preserve material definitions, frequency data, references and provenance,
  source definitions, point-receiver data, calculation settings and referenced
  assets. Validate their continued applicability to the revised model.
- Preserve named groups and selections where correspondence is confirmed;
  present partial or unresolved membership instead of substituting other faces.
- Review geometry-dependent surface receivers, mapping surfaces, fitting zones,
  volumes and extension-owned references. They must not silently bind to new
  triangle indices. Point-receiver arrays and surface receivers remain distinct.
- Report sources/receivers that are outside or otherwise inconsistent with the
  revised space. Do not delete or reposition them automatically.
- Preserve unknown extension data; unresolved references need an explicit state.
- Keep all historical runs bound to their original frozen geometry, inputs,
  assets and raw outputs. Updating the editable project cannot rewrite old
  evidence or relink it silently to the current mesh. Unknown legacy provenance
  remains unknown.
- New comparisons still require quantity/axis compatibility and explicit
  spatial correspondence between their selected runs. A current CAD link is
  not sufficient proof of compatible historical receiver positions or results.

## Acceptance checks

Every check requires pass/fail/not-run evidence. Documentation of the policy is
not proof of implementation.

| ID | Case | Acceptance condition |
|---|---|---|
| CAD-01 | Unchanged project round trip | Qualified identities, assignments, acoustic data, groups, actors, settings and assets survive; no manual reassignment is needed for verified unchanged surfaces. |
| CAD-02 | Moved/tilted ceiling | Reliable source identity retains the material and marks geometry as changed; normal/side-sensitive conflicts are surfaced. |
| CAD-03 | New reflector near an existing wall | The panel is new/unassigned, even inside the legacy matching distance; the wall keeps its assignment. |
| CAD-04 | Reordered names, triangles and tessellation | Logical surface correspondence survives where supported; names/row indices alone never establish identity. |
| CAD-05 | Export without stable IDs | Unambiguous geometric matches have recorded evidence; ambiguous cases require review. |
| CAD-06 | Duplicate/recycled/cross-source IDs | Identity collisions do not merge unrelated entities or silently transfer properties. |
| CAD-07 | Split surface | Verified parent/child lineage preserves appropriate assignments and dependent membership. |
| CAD-08 | Merge with conflicting materials | Conflict is explicit; no automatic averaging or arbitrary winner. |
| CAD-09 | Removed/unmatched geometry | Old data remains recoverable; affected live references are marked unresolved or retired. |
| CAD-10 | Units, origin or axes changed | Transformed dimensions and coordinate changes are previewed; actors and old runs are not silently transformed. |
| CAD-11 | Surface receivers, fitting zones, selections and extensions | Verified links survive; partial/missing membership is identifiable and actionable; unaffected data stays intact. |
| CAD-12 | Cancel, failure, stale preview, undo/redo, save/reopen | No partial update or data loss; one command reverses/reapplies the complete accepted transaction; stored correspondence survives reopen. |
| CAD-13 | Historical evidence after update | Archived geometry/input/output and existing report assets remain intact. Verify full frozen-run/rerun, comparison and report regeneration with their production bindings at the B3/B5 gates. |
| CAD-14 | Qualified exporter path and usability | Record actual CAD/exporter/format versions and limitations; demonstrate a baseline-to-revised-CAD study and measure required manual repairs. |

Use fixtures containing retained, tilted, new, removed, split, merged and ambiguous
geometry, including close parallel surfaces. Verify effective engine inputs and
material spectra, not just displayed names or colors. Numerical-method changes
remain outside this decision and require separate justification and validation.

## Implementation and gate boundaries

- **A04 / B1-01:** extend shared identity and correspondence contracts under the
  integration owner; keep one project model, serializer and selection authority.
- **B1-03:** persist source references, mapping evidence, revisions, unresolved
  data and update reports with safe saving, recovery and unknown-data retention.
- **B2-02 / B2-03 / B2-05:** bind import preview, material semantics, matching,
  review and atomic update to the authoritative production document.
- **B2-06:** qualify CAD-01 through CAD-14 at the geometry-update boundary. For
  CAD-13, require archived real geometry/input/output and existing report-asset
  preservation. New report generation and the later production job/comparison
  bindings are not prerequisites of Beta 2; mark those separate checks not run.
- **B3-02 / B3-04 / B5-02 / B5-03:** complete CAD-13 integration validation with
  real frozen-run, rerun, comparison and report-regeneration bindings when those
  tasks land. Their evidence is required at B3-05/B5-06 respectively. Do not
  introduce a reverse dependency from Beta 2 to those later release gates.

Current state: the requirement is recorded. B2-05 remains pending. Neither the
web prototype nor the native integration candidate is qualified for this update
workflow; no pass status, supported exporter or data-retention guarantee is
claimed until its actual production bindings and acceptance evidence exist.
