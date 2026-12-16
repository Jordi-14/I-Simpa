# Decision 0003: browser-first design and legacy-project compatibility

Date: 2026-11-28 (Europe/Madrid)
Status: accepted development order; design/integration qualification pending.

The user authorized reconciliation of the plan and prefers completing everything
practical in the web frontend before prioritizing project opening and packaged
application testing. Backward compatibility with old projects remains mandatory.

## Development order

1. **Existing-study web workbench.** Continue one TypeScript/React/Three.js
   interface against the supplied EASE theatre. Complete Model, Simulate,
   Results, Compare, shared panels, editing and result interactions, keyboard
   access, units, and the empty/loading/mixed/unavailable/error/recovery states
   that can be reviewed in a browser. Use the dev server or standalone build;
   ordinary frontend review must not require compiling the desktop application.
2. **Project-lifecycle design, also on the web where practical.** After the
   workbench is coherent, prioritize New/Open, legacy-project opening, geometry
   import/units/diagnostics, Update geometry, relinking, migration, save/reopen
   and recovery flows. Interactive mock or fixture-backed previews are useful
   design evidence when their limits are explicit. These flows remain part of
   A07 design readiness; postponing their priority does not delete them.
3. **Real legacy-project integration.** After A04/S01 and A07, A05 proves a real
   old-project open/edit/native-run/result/save-copy/reopen workflow through the
   accepted React/Python/C++ architecture. A06 then qualifies desktop hosting,
   transport, lifecycle and packaging. Retain the existing experiments and
   verified native evidence; do not restart them or call them a completed host.
4. **Production and release qualification.** Complete dependency-ready beta and
   scientific work for the claimed delivery. Installed/offline compatibility,
   native dialogs, monitor behavior and all four required platform lanes remain
   mandatory at their stated gates.

Bounded feasibility experiments can resolve decisions that could invalidate the
design: native-service/engine invocation, real dataset semantics, large-model
transfer/picking, windows/input routing and a viable packaging path. They do not
turn every design iteration into a desktop rebuild or close production gates.
Prefer existing executables and headless/read-only checks when sufficient.

## Compatibility begins before the opening screen is finished

Maintain the original `.proj` corpus, asset/unknown-extension preservation,
result-format/version inventory, migration rules and effective native-input
contracts during the web-design phase. Exercise read-only/headless adapters
where available. Use the old UI as the behavioral reference without requiring
it for every browser change.

[Legacy compatibility qualification](../gates/legacy-compatibility.md) separates
old-project reads, upgraded copies, reopen/recovery, archived results, extensions
and runtime/platform proof. A prototype JSON file, a fixture extraction or a
browser screenshot does not establish native `.proj` compatibility. Preserve
original archives and historical scientific meaning; validated corrections get
separate versions rather than silently rewriting old results.

## Scope and ownership remain unchanged

Decision 0002 still selects the frontend languages, Python application authority
and existing C++ engines. The current TypeScript design store is a temporary
prototype adapter, not a second production authority. Keep command/data seams
clear enough to bind the reviewed frontend to Python later.

The first delivery remains Modern I-Simpa with native/legacy parity and Q0
evidence. Coherent, array, hybrid and wave work remains planned under selected
Q milestones. Design the essential future concepts and unavailable states now;
unknown backend details do not require polishing every later scientific screen
before the initial workbench review.

This decision qualifies no runtime, numerical method, platform, human usability
gate or upstream contribution. It authorizes no publication, maintainer outreach
or agreement execution. Reconciliation preserves recorded work and accurately
distinguishes design prototypes, bounded experiments and production completion.
