# Local beta candidate acceptance

This short walkthrough reviews the new air-region and model-check workflow.
The retained legacy inventory and other operating systems keep their own
acceptance criteria. Use the supplied study copies. The automated evidence records which steps the agent exercised.

1. Quit older previews, then open the supplied local candidate and `Review room.isimpa` from
   `build/dependable-beta-review`. With nothing selected, Properties should show
   about **239.2 m³**. The room is 240 m³ and its solid reflector occupies 0.8 m³.
2. Open **Check model**. Expand **Air spaces and solid boundaries**. There should
   be one enclosing air boundary and one solid reflector. Locate either boundary
   and check that its actual faces are selected and framed.
3. Set the reflector's role to **Enclosed air** to represent a hypothetical
   enclosed cavity. Two Spaces should appear, totalling 240 m³. Undo and Redo
   should restore each interpretation. Save a separate `.isimpa` copy, reopen it,
   and verify the chosen role and room volume. Restore **Automatic** for the
   remaining fixture checks.
4. Open `Open room.isimpa`. Discard only the disposable fixture's changes if
   prompted. Check model should report the open boundary. Locate its open edges
   and inspect the red gap highlights. The reflector must not become a tiny room
   after the enclosing wall is disabled. A mesh-based run must remain unavailable.
5. Open `Outside source.isimpa`. Locate the invalid source from Check model.
   Properties should show **Outside source**, positioned outside the room.
   Correct its position, or exclude it from the particular calculation scope.
   A selected invalid source must not start an acoustic calculation.
6. Open the separately calculated **Example Theatre beta study**. Read the local
   qualification report alongside Results. Compare repeat seeds and particle
   counts, then switch between Total SPL and the point-receiver echograms.
   Unavailable EDT/T20/T30 fits must retain their reasons. The report's sampling
   criteria do not prove a physical treatment improvement.
7. Check keyboard navigation and a narrow window. Escape should close the model
   checks, Tab should stay within the open dialog, and project Undo/Redo should
   work after leaving an input. Detach Properties, edit a source in the separate
   window and verify that the main selection and values remain synchronized.
   Detach the 3D viewport, minimize the main window, click the detached window
   and switch between Front and Top. The visible model should redraw.
8. On your actual displays, move detached panels to a second monitor, disconnect
   it and verify recovery onto an available display. Save, quit, reopen and check
   the project. This physical test and your acceptance observations remain yours
   to record; automated window checks cannot substitute for them.

The agent's isolated crash test kills only its own Python backend during a real
SPPS run, then checks recovered unsaved inputs, original file protection, run
state and a fresh successful calculation. Use normal Save/Cancel/close behaviour on the supplied copies for this
human walkthrough.
