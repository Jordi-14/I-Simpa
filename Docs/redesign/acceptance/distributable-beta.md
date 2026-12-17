# I-Simpa beta acceptance

Use the complete **I-Simpa Beta.app** from the installer. Quit an older I-Simpa
first. Keep your original projects and test with a separately saved copy.
File, Edit and the other application menus are in the macOS menu bar.

The automated qualification report records which build and platforms were tested.
This walkthrough records your experience; it does not replace those checks.

1. **Open and orient.** File → Open an existing `.proj` or `.isimpa`. Verify the
   room, groups, sources and receivers. Click empty space to clear selection;
   Properties should show the project. Test pan, pinch/scroll zoom, right-drag
   orbit and the cube with your actual trackpad or mouse.
2. **Edit safely.** Save As a new `.isimpa`. Change a material coefficient and a
   source position. Apply, Undo and Redo. Switch scenarios and confirm that the
   alternative retains its own settings. File → Update geometry should offer a
   review before replacing anything.
3. **Calculate.** Choose outputs, active sources/receivers, bands and a method.
   Start a short calculation. Verify progress, logs and completion. Cancel a
   second run; inspect its status and retry without changing the first capture.
4. **Read results.** Inspect a point-receiver response and a surface map. Choose
   mapping groups, a single band and a continuous/broadband range. Set manual dB
   limits, then change bands and surfaces: your manual scale should remain.
   Click a map cell to inspect its captured position and values.
5. **Compare and save.** Compare two runs, inspect changed inputs and export a
   report. Save, quit, reopen the copy and confirm scenarios, runs, comparison
   settings and report are retained. The original file should be unchanged.
6. **Use your screens.** Detach Properties or Results onto your second monitor.
   Edit through it, return it to the main window, then repeat with monitor
   disconnect/reconnect. Verify no window becomes inaccessible.
7. **Judge ordinary use.** Check keyboard focus, text scaling, native file dialogs
   and your accessibility setup. On another compatible Mac, repeat Open →
   Calculate → Save → Quit → Reopen without installing Python, Node or the repo.

For a problem, record the build number, project/scenario, exact steps and a
screenshot. Preserve the affected copy and run logs. State which input device,
macOS version and monitor arrangement you used.

The Intel beta has local ad-hoc signing. Developer-ID/notarized distribution,
another clean machine, physical-device acceptance and other platform revisions
need their own observations. Automated screen-loss simulation cannot establish
physical multi-monitor behaviour.
