# 0046 — Full browser walkthrough and one project-opening command

Date: 2026-12-04 (Europe/Madrid).
Status: 13-session Chromium review complete after fixes and retests; Safari, human and installed-host qualification pending.

File has one **Open project…** entry in the native workbench. Its picker accepts
both `.isimpa` and legacy `.proj`; format detection selects the reader. Recent,
Recovery, Import geometry and Update geometry retain their distinct meanings.
The design lab's switch into the native workbench is an application-mode command
under Tools, rather than a second File/Open action. No project reader is removed.

The 13-session protocol must be exercised through the UI rather than inferred
from backend totals. Evidence distinguishes native browser interaction,
simulated wheel events, backend verification and installed-host requirements.
Safari remote automation was enabled by the user for this review. A complete
human acceptance decision is never inferred from automated observations.

The walkthrough exposed automatic band pruning being classified as an unapplied
user edit. Draft comparison now uses supported saved/draft bands, and snapshot
acceptance initializes the supported selection directly. Explicit user scope or
method edits still retain draft protection.

Receiver links are carried in typed snapshots, including missing targets, and
shown when the orientation editor opens. Room estimates cache their actual
computed values and report staleness after relevant acoustic changes; explicit
Recalculate refreshes the selected room. Actor placement does not invalidate
room-statistical estimates. Geometry revision previews expose physical bounds
and dimensions so scale and axis changes are reviewable.

Original projects, the user-facing acceptance study and historical runs are
protected through isolated services/copies. All 246 preservation cases and 70
production task identities remain required; no removal or desktop/scientific
qualification is approved by this review.


The completed review records 61 browser observations across H01–H13 and 30
screenshots. It is an incremental review with action/build identities retained,
not an uninterrupted rerun of every action on the final hash. The final build
separately verifies the unified Open menu, stored receiver-link preload and Undo,
large actual mesh inspection/export, offline manual, About and acceptance export.

Additional corrections retain empty-project engine output capabilities with
explicit prerequisites, allow bounded geometry ZIP uploads, invalidate stale
preview responses, make scene rebinding atomic, summarize large mesh provenance
in the UI with a complete JSON export, wait for report receiver dependencies and
prevent utility edits while execution is busy. Offline manual and About menu
bindings are connected to the existing dialogs.

The full backend run passed 248 tests; final delta and mesh-report checks passed
separately. Counts are not added as if disjoint. Safari H02/H03 have recorded
passes; later file-dialog/save and interpolation attempts remain failed or
incomplete. Safari is explicitly partial and is not qualified by Chromium.

The final matching frontend/backend preview is active on port 4199. Read-only
before/after proofs confirm identical physical inputs, scenario, three run IDs
and clean state in the original acceptance storage. Human observations remain
unaccepted, all 246 preservation cases remain required, and no production task
state or scientific/platform qualification is advanced by this browser review.

Evidence: [readiness record](../gates/human-acceptance-readiness.json) and the
workspace `Native workflow review/Human acceptance/Agent review 2026-12-04/`
folder (`review.html`, `review.json`, per-session results and screenshots).
