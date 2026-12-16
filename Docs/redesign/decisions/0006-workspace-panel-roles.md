# Decision 0006: Panels serve their workspace

Date: 2026-11-28 (Europe/Madrid).
Status: implemented in the browser prototype; user review pending.
Refines Decisions 0004 and 0005 without changing calculation capabilities.

## Why the previous arrangement failed

Calculate inherited Model's project structure and generic Project Properties,
while its sheet also contained a separate explanation/summary column. The tree
repeated scope choices, generic volume/dimension information did not configure
the request, and three columns competed for working space. Reusing the panel
system is useful; copying every panel's content and default visibility is not.

## Default Calculate layout

The central sheet owns editable calculation inputs: outputs, source/receiver
scope, method, frequency/accuracy and review/run. There is no objective wizard,
layout variant, preset chooser or mandatory sequence. Sticky section links give
direct access to each part. Output choices use two columns only when the sheet
has sufficient width. Scope lists support search, with include/exclude actions
restricted to matching objects when a search is active.

One **Calculation details** panel is docked on the right by default. It replaces
both the generic Project Properties content and the embedded summary column.
The panel summarizes the actual enabled source, point receiver, mapping surface,
sample and band counts for this request. Below that it explains the inspected
output or section, including prerequisites and blocking issues. Details buttons
inspect a quantity without selecting it. Editing inputs remains in the sheet;
the panel does not introduce duplicate controls for the same setting.

The full Model tree is absent from Calculate's dock by default. **Project
reference** is available explicitly from the toolbar or View menu. It is a
separate read-only outline with a current editable-model label, name/group
search, object categories and Locate in Model actions. It cannot assign materials,
create geometry or toggle calculation scope. Scope belongs to the sheet. Locate
moves deliberately to Model, selects the object and frames it without editing it.

Model command entry, grid/snap and Edit selection controls do not occupy
Calculate. Its toolbar provides Back to Model, review, run, undo/redo and explicit
panel access. Calculation activity remains globally available; entering Calculate
does not reopen an idle or deliberately closed job panel.

## Panel state and workspace changes

Calculation details and Project reference have independent panel identities.
Their open/mode/position/window state uses the shared docking manager; Calculate
has its own dock side and dock widths. It does not overwrite Model's tree width,
Properties width/side, selected sidebar or worksheet state.

Selecting another output updates context but never opens, closes, floats, docks
or moves a panel. Closed stays closed. Reopening shows the current inspected
content. Context focus survives workspace switches within the session. Panel
layout preferences persist locally and are not acoustic project inputs. Model's
selection is retained when Escape is used in Calculate.

Docked panels are workspace-specific. Explicitly floated or detached panels
remain live across workspace changes and keep their established role: detached
Calculation details never turns into Model Properties. This preserves the user's
intent on another monitor rather than closing or blanking a window. Closing a
separate window redocks its panel in its own workspace. Calculation panel docking
must not change the selected Model side panel.

## Smaller windows and accessibility

At widths up to 1000 px the sheet gets the working area; details and project
reference are explicit drawers. Choosing an output does not open a drawer.
Opening either drawer dismisses the other on these narrow layouts. Closing the
details drawer and reopening it remains an explicit action. Details becomes a
normal dock again when the window is wide enough, according to its stored open
state and mode.

Panel controls have named close, float/dock and separate-window actions. Toolbar
buttons remain reachable at narrow widths; labels compact to icons with accessible
names where needed. The primary Run action remains visible and unobstructed.
Section targets have headings and keyboard focus; scrolling respects reduced
motion. Input and section focus updates explanation content without moving focus
to that panel.

## Verification and boundaries

`qa/calculation-layout.mjs` checks default dock roles, one explanation panel,
closed-panel stability, read-only reference access/search, independent layout,
floating/detaching/redocking, live cross-window context, returning to Model,
section navigation, responsive overflow and Run accessibility at small widths.
`qa/calculate-workflows.mjs` continues to check request validation and captured
inputs. Existing three-workspace navigation and comparison/export checks remain
applicable. These browser checks do not qualify native acoustics, physical
multiscreen interaction or desktop packages. Calculation capabilities and
outstanding method-specific design work remain as recorded in Decision 0005.
