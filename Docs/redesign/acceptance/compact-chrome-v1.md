# Compact shell and window acceptance

Review protocol, 16 December 2026, issue #3.

1. Two application rows in Model, Calculate and Results: 42 px navigation and
   40 px contextual tools at desktop widths. No horizontal page overflow or
   inaccessible toolbar actions; verify narrow overflow as well as wide views.
2. Preserve the pre-change command inventory. Verify native menu parity,
   contextual availability, keyboard access, browser fallback and View/Help.
3. Keep editing-scenario, captured-run, save and active-calculation context clear.
   Run a real calculation and verify progress plus file Save/Open.
4. Detach and redock the source editor without losing unapplied values; apply
   edits to the shared model and use the same Undo history.
5. In native windows, test text Undo in the focused secondary editor and
   application actions from the native menu. Dialogs and popups open in the
   appropriate window; closing it preserves or recovers the active UI.
6. Detach the 3D viewport with its view controls and rendered geometry. Its local
   Display menu stays in that window. Verify rendering after redocking and
   resolution changes.
7. Respect requested panel size and title. Save/reopen a study, restart the app
   and restore named detached panels and their native frames.
8. Move test windows across every connected logical screen; recover main and
   secondary windows after simulated off-screen placement. Record the actual
   screen count. Do not equate this with a physical unplug/reconnect test or
   dual-DPI validation when those configurations are unavailable.
9. Preserve document isolation and failed-open safety. Keep original studies
   unchanged. No acoustic-kernel or estimator changes belong to this phase.
10. Record the tested frontend/source identities, screenshots, native/browser
    checks and CI separately. Keep source integration #1 and wider platform,
    scientific and human-acceptance gates explicit.
