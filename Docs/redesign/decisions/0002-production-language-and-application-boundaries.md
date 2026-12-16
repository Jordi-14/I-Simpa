# Decision 0002: production languages and application boundaries

Date: 2026-11-27 (Europe/Madrid)
Status: accepted architecture direction; hosting and production qualification pending.

The user accepted this stack. A06 qualifies its hosting and integration after
A05; it does not reopen the language decision without a documented blocker and
an explicit revision of this decision.

| Layer | Required direction | Responsibility |
|---|---|---|
| Interface | TypeScript + React | Four workspaces, forms, docking, tables, plots and presentation state. |
| 3D viewport | TypeScript + Three.js, subject to performance qualification | Render geometry/results, navigation, picking and visual feedback. |
| Application services | Python | Authoritative project document, commands/undo, validation, persistence/recovery, import coordination, frozen inputs, job supervision, result semantics and versioned extension API. |
| Scientific calculations | Existing C++ engines | Preserve SPPS and CTR/TCR numerical behavior and validated engine-input semantics. |
| Extensions | Python through a versioned application API | Supported expert actions use the same commands and validation as the UI. |
| Desktop host | Qualify during A05/A06 | Local installation, windows, file dialogs and transport. Qt WebEngine is a candidate, not yet selected. |

## One authority across the interface boundary

React requests commands and displays application state. Python owns one
editable project model and the authoritative command history, selection service
and result-query controller. Frontend caches are projections; they cannot become
a second editable project, serializer, selection authority or numerical store.
Camera position, panel layout, hover and uncommitted form drafts may remain in
presentation state. Commit gestures and typed coordinate entry use the same
backend commands. The interface updates from accepted command results/events.

A04 must specify a versioned, typed transport contract between TypeScript and
Python: context-qualified identities, units, command requests/responses, errors,
state revisions, selection/query events and generation tokens. Reject stale
mutations. Order/deduplicate events, recover state after reconnection and cancel
obsolete queries. Validate all inputs in Python even when forms validate them.

Keep engine preparation and file mutation out of React. Python coordinates DXF
parsing through a suitable qualified library/adapter; this decision does not
select a parser or prove DXF support. Native libraries may handle costly parsing,
geometry or result operations behind these contracts. Bulk geometry/results
need a measured binary/chunked transfer strategy; do not serialize full meshes
through ordinary UI events for every selection or band change.

## Local desktop execution and packaging

The production product is a local desktop application. Opening, editing, DXF
import/update, calculation and result inspection must work without a cloud
service or mandatory network connection. Package required frontend assets,
Python runtime/dependencies and native engines for Windows, macOS Intel
(x86_64), macOS Apple Silicon (arm64) and Linux. All four are required release
lanes. Apple Silicon requires native arm64 runtime/dependencies/engines; Intel
emulation alone does not qualify it. Separate macOS builds or a qualified
universal package are acceptable. A07 defines minimum OS versions and the
Windows/Linux architecture and distribution/package matrix; A06 must demonstrate
a viable host/dependency path for every lane. See
[platform qualification](../gates/platform-qualification.md).
Python services and engines must not block the UI event loop. The host must
manage startup, shutdown, cancellation, crash recovery and application-service
availability with visible, honest states. Expose only the required local API to
the packaged UI; imported content cannot request arbitrary commands or execute
scripts implicitly. No remote-service product is introduced by this decision.

## Qualification and existing candidates

A07 still validates the design before beta implementation. A05 then demonstrates
the real open/select/material/undo/run/result/save/reopen loop through React →
Python → existing C++ engines. The old wx application is the behavioral baseline;
the Python Qt-widget candidate is reusable technical evidence and service code,
not a second production frontend. Existing web candidates are design references
until bound to the authoritative services and qualified.

A06 must record desktop host/transport choice, renderer lifecycle, large-model
picking/rendering and transfer measurements, map/plot/table agreement, responsive
execution, keyboard/accessibility behavior, extension migration, offline cold
installation and runtime/engine packaging on the supported platform matrix.
Pass/fail/not-run evidence is required. Three.js remains the viewport direction
unless evidence demonstrates a blocker; document the proposed alternative and
obtain an explicit architecture revision before replacing it. No language or
framework choice establishes performance or accessibility by itself.

After A06, maintain one production frontend and retire superseded UI experiments
from the production path. Scientific-method changes require separate validation.

## Browser-first development order — 2026-11-28

[Decision 0003](0003-web-first-design-and-legacy-compatibility.md) selects the
browser as the ordinary design/review loop: existing-study workbench first,
project-lifecycle screens next, real legacy-project integration after reviewed
design, then desktop-host/package qualification. This is a development-order
decision, not a language/authority/platform revision. A05 may use the browser
frontend with local Python/native services before a packaged host is qualified;
A06 owns that hosting/packaging proof. No desktop rebuild is required merely to
review a form, panel or interaction.

Maintain compatibility contracts and fixtures from A03/A04/S01. The design store
in the current web prototype remains temporary; later windows/clients use the
same authoritative Python project, commands and result query. Full old-project,
engine, extension and platform acceptance remains mandatory.
