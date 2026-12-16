# Decision 0015: Movable guide and discoverable walkthrough actions

Date: 2026-11-30 (Europe/Madrid).
Status: browser guide changes implemented; the simpler bundled beta/production
walkthrough is planned product work, not a claim of packaged/native qualification.

The user tested the lifecycle demo and reported that it works well overall.
Two concrete findings remain: the guide could not be moved, and Scenarios and
Update geometry were difficult to find because the guide omitted their File
menu location. The user also suggested a similar built-in demo for beta and
production, using a simpler room.

## Current guide

The title bar has an explicit move handle. Drag it with the primary pointer;
arrow keys reposition it, Shift moves faster, and Home resets the position.
Moving the guide changes only its presentation. Position stays across steps,
workspace changes and minimize/expand. Bounds adjust to the current viewport and
guide size so its controls remain reachable. Position lives in the current UI
session; no project geometry, scenario, run or project-file data is changed.

Minimize/expand and Close are separate controls. Clicking them does not initiate
a drag. Action links become ordinary outlined buttons. The Scenarios, Update
geometry and Recovery steps name their actual File menu paths; the buttons invoke
the same existing application commands directly. Their location stays in File,
without adding permanent toolbar clutter after Decision 0014.

The current theatre example and all nine self-paced steps remain in place.

## Beta and production direction

Plan an optional, bundled walkthrough in beta and production using a purpose-built
small room instead of the Laboratori theatre. It should be available through Help
and Examples, start a separate example project, and leave the user's own work
available. It must not start automatically while the user is working.

Use one clear enclosed room, a source, a few point receivers, one mapping plane
at 1.2 m, a short material list and a freestanding two-sided reflector. Bundle
baseline/revised CAD files so material changes, scenarios, reviewed geometry
updates and preservation of captured runs can be learned without external CAD
software. Keep the ordinary save/calculate/compare/reopen/recovery flow and actual
menu paths. No project objectives, targets, scores or extra quality presets.

The production guide must use the same commands and native services as ordinary
work, with the same validation and error states. Browser synthetic results do not
qualify that integration. Ship the example's geometry, material/source definitions
and revision files together so the guide is self-contained and usable offline.

The guide remains movable, minimizable, closable and keyboard accessible. Steps
are short, self-paced, localized with their actual menu paths and supported by
clear action buttons. Future menu renaming must update guide routes as well.

A02 owns the interaction/example design; existing beta implementation and packaging
work own production integration. A07 still requires its broader representative-user
review. No new release gate or task-state promotion follows from this feedback.

See [the updated demo](../project-lifecycle-demo.md) and the prototype verification
manifest for the actual browser checks and standalone artifact.

Verification on this revision: TypeScript and the production single-file build
pass; 21 offline production guide checks and 23 existing lifecycle checks pass.
The guide checks use actual pointer/keyboard input, resize the viewport and open
the real Scenarios/CAD dialogs. The lifecycle regression covers save/run/scenario/
CAD update/Undo/compare/reopen/recovery. Planning consistency passes 992 checks
with all task and qualification states retained.
