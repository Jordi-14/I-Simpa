# Decision 0014: Compact workbench information

Date: 2026-11-29 (Europe/Madrid).
Status: implemented in the browser prototype under A02/Decision 0003;
representative-user review and native qualification remain separate.

The user requested less text and a familiar, modern professional interface.
The shell remains Model | Calculate | Results, with Compare inside Results.
No competing layout, quality preset, objective or target workflow is introduced.

## Information hierarchy

Use one contextual title and compact groups of controls. Do not stack an overline,
a large question/title, a subtitle and an explanatory paragraph before routine
inputs. Project/scenario identity belongs to the application header. Captured run
identity remains visible in Results, separately from the editable scenario.

Primary information stays visible: control names, units, selected methods,
values, missing data, stale estimates, unavailable calculations, errors and
consequences of destructive actions. Longer explanation belongs in contextual
Help or a named disclosure. Tooltips supplement those paths, not replace them.

Help uses a consistent, keyboard-operable disclosure. Enter/Space opens it;
Escape closes it and returns focus; an outside click dismisses it without
consuming the requested action. Position and bounds use the owning document,
including detached panels, and the available space in scroll containers.
Only one help disclosure is open in a given window.

## Applied presentation

- Calculate opens directly at the section navigation and Outputs. The old
  `CALCULATE / What do you want to calculate? / Choose…` stack is removed.
- Output cards become labelled rows. Selected outputs retain their inline method
  selector, Settings and compatible shared-calculation action. Planned status and
  selected-method unavailability remain visible; repeated Demo available badges
  and default-selection explanations leave the everyday list.
- Calculation details has a concise summary and current quantity. Selecting an
  output respects a closed panel. Explicit Details opens/focuses it, including
  a narrow-screen drawer or detached window. Shared method configuration and
  review/preflight still use the existing request and command contracts.
- Sticky section/method navigation measures the navigation height so wrapped
  links do not cover destination controls.
- Properties shows the selected object type and one editable Name field. Geometry
  protection, activation, material assignment, coordinates and errors remain
  controls. Their explanations move to Help rather than repeating below each.
- Sources keeps Placement / Sound power / Directivity / Import. A compact New,
  Line and Import action group replaces the duplicate heading. Accessible names
  retain the full commands. Coordinate labels omit repeated Source prefixes.
- Materials keeps its spectrum, all 27 bands, editing and assignment actions.
  Coefficient assumptions and reference details are explicitly available without
  appearing as permanent introductory paragraphs.
- Room Properties has its scope selector and tabs without a second project/title
  stack. Calculate/Recalculate remains manual; current/stale/invalid state remains
  visible. Formula and EASE comparison detail is available in disclosures.
- Project and CAD dialogs retain ordinary forms and lists. Contextual help holds
  portable-file/recovery/import format explanations. Original hashes are available
  through File identity. Omission, native projection, conflict, missing-data and
  enclosure acknowledgment flows remain visible and unchanged in meaning.
- Results retains query controls, units, dataset identity and synthetic-data status.
  Dataset/method metadata uses one disclosure. Navigation/inspection instructions
  move to Help. The global Demo solver badge stays; repeated boilerplate does not.

The guided lifecycle walkthrough remains opt-in and may contain explanatory prose
because the user has explicitly requested a demonstration.

## Evidence and limits

[Primary reference review](../research/compact-workbench-references.md) records the
AutoCAD, EASE 4.4/5 and Illustrator sources and inspected figures. The sibling
prototype's `qa/compact-ui-workflows-results.json`, regression records and
`qa/verification.json` record actual checks and the final standalone build hash.
The unselected Calculate sheet contains 1,003 visible characters versus 2,649
in the measured previous version (62% fewer); units and controls are included in
both counts. This measures repeated copy, not human usability acceptance.

Tests that previously asserted removed copy are migrated to the equivalent
control/status contract. Functional selection, drafts, import, snapshots, methods
and calculation guards are retained.

This presentation pass does not implement or qualify native solvers, new scientific
outputs, project writeback, physical input devices or platform packaging. It does
not close A02/A07, COMP, science or release gates. Further full-plan editors must
follow this information hierarchy without adding permanent teaching paragraphs.
