# Decision 0013: Browser project lifecycle and safe CAD revisions

Date: 2026-11-29 (Europe/Madrid).
Status: browser implementation under A02/Decision 0003; production/native
compatibility and design acceptance remain independently qualified.

Production extension naming is superseded by approved [Decision 0036](0036-isimpa-project-format.md): `.isimpa` is the new default and `.proj` is legacy compatibility I/O. `.isimpa-study` below describes historical prototype implementation, not a third production project format.

The user requested project lifecycle implementation and a guided demonstration.
Retain Model | Calculate | Results. File actions and a Project manager handle
New/Open/Recent, portable files, scenarios, recovery and original imports.
No study objectives, quality presets or alternative interface layouts are added.

## Ownership and file meaning

The existing prototype document adapter now owns one `Study`: persistent project
identity, editable scenario identities/inputs, frozen runs, retained assets and
input revision. React no longer owns a separate global run catalog. Opening a
different project isolates its results and edit history; an empty catalog has
an explicit Calculate entry point.

Production ownership remains Python under Decision 0002. TypeScript here is the
temporary, versioned browser adapter authorized by Decision 0003. The file and
command contracts are reviewable seams, not a change to the accepted stack.

`.isimpa-study` is a Workbench project file, distinct from native `.proj`.
Its version-1 ZIP manifest checks member sizes/hashes; JSON inputs, immutable run
snapshots and binary original assets round-trip together. Unknown JSON fields
remain in their records. Original imports retain exact bytes and SHA-256;
source-model bytes are checked against their declared content hashes. Save
prepares and verifies a snapshot before download. Browser download location and
local recovery are named separately; the UI does not pretend to overwrite an
OS file silently. Preparing a file can be cancelled without a late download.

## Local work and recovery

IndexedDB holds projects and recent input revisions. Immutable run/asset records
are stored once and referenced by checkpoints. Transactions commit their records
and active-project pointer together. A project retains the current state plus
up to nine earlier input revisions. Archive is reversible; recovery creates a
separate project rather than replacing the later version.

Failed storage keeps the latest working data in session memory, with Session
only status, file export and retry. Returning to such a project prefers its
new working copy over an older stored record. Pending/unstored work and editor
drafts receive close protection. Local recovery belongs to the browser, not a
cloud account or an external project file.

Optimistic storage versions reject stale writers. Reading a record does not
advance the current writer's version. Conflict resolution preserves the current
work as a separate copy before adopting the saved version. Opening/switching
checks intervening edits and unapplied drafts. Source/material drafts require
Apply/Discard/Edit; a geometry-impact draft requires its own review. New file
read requests supersede older requests. A reviewed file cannot later overwrite
intervening work without another review.

## Scenarios and captured evidence

Scenario copies keep entity correspondence inside one project while isolating
editable data. Header selection changes the editing scenario. Naming/deleting an
editable scenario does not rewrite captured inputs. Project copies get new
editable identities; inherited runs retain their actual original context.
Cross-project numerical comparison requires qualified correspondence and is
conservatively unavailable in this preview. Use scenarios for ordinary treatment
comparisons. One project-wide Undo history reverses input transactions; completed
runs and original asset revisions survive Undo.

## CAD import and update

Use the pinned `dxf-parser` 1.1.2 MIT reader for the bounded browser adapter and
reuse the established geometry validator/renderer. Production parsing stays
behind Python services; this does not select that production dependency.

Preview ASCII 3DFACE, polyface mesh, closed planar 3D polyline and nested INSERT
transforms, with explicit units, origin/axis/offset and omission diagnostics.
Missing units block Apply. Unsupported content requires an explicit partial-
import decision; 2D-only or malformed files do not become fabricated rooms.
Incoming geometry may be added or explicitly replace existing physical geometry.
Existing actors are never silently transformed with a CAD coordinate correction.

Update matches source/instance-scoped identities, checked against geometry and
orientation, with exact unique boundary geometry as fallback. Distance and names
never supply automatic material inheritance. Changed/local geometry and ambiguous
matches require review. New faces remain Unassigned until an explicit assignment
or visible default is chosen. Explicit split/merge parents create lineage rather
than reusing a parent identity twice; conflicting material/group meaning is
reviewed. Locks still protect affected faces.

Apply is one accepted document transaction containing the geometry, assignments,
source reference, report, dependency diagnostics and original CAD asset. Cancel,
failure or a stale preview leaves the document intact. Prior geometry and source
bytes remain recoverable. Retired saved-selection and scene-bound receiver
references have explicit review destinations. Captured runs retain their original
scene. Closed-room prerequisites still apply to the resulting geometry.

## Legacy input and qualification boundary

A bounded native `.proj` reader reuses the existing strict sceneMesh/finfo
contracts in the browser. It selects editable configuration XML outside report
folders and retains the complete original archive, unknown XML/assets and raw
historical results. Common geometry/groups, source/receiver inputs, environment
and tuning are projected for editing. Missing external material-library values
remain missing; unsupported fitting/volume definitions remain preserved and
flagged. Native surface domains have an explicitly labelled browser preview grid.
An acknowledgment explains this projection before opening.

Saving an edited Workbench copy **does not rewrite the protected original
native XML or establish stock-I-Simpa write compatibility**. Native result
readers, complete parameter/extension semantics, effective engine input parity,
all-platform installed behavior and production recovery remain COMP/A05/A06/B
qualification work. No native/scientific gate or beta task is closed by this UI.

The [lifecycle specification](../project-lifecycle.md),
[demo](../project-lifecycle-demo.md), support matrix and prototype verification
manifest record exact scope and evidence.
