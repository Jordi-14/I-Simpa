# Workbench information density references

Reviewed 2026-11-29 (Europe/Madrid), following the user's request for a familiar,
modern interface with less introductory and repetitive text. This research informs
presentation; it does not change the calculation catalog or production stack.

## Primary references inspected

| Reference | Evidence inspected | Application to this prototype |
| --- | --- | --- |
| [AutoCAD ribbon](https://help.autodesk.com/cloudhelp/2022/ENU/AutoCAD-Core/files/GUID-D20EF1D7-4135-48A7-B68E-65BF3BFF3D70.htm) | Official description of task groupings, contextual tabs, slide-outs, launchers and floating panels | Keep short command groups and user-controlled panels. Put secondary explanation and controls behind deliberate actions. |
| [AutoCAD contextual ribbon and tooltips](https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-Architecture/files/GUID-455510C1-C6ED-484C-97B3-C57C191D937C.htm) | Official command grouping, selection context, tooltips and detachable panels | Context belongs to the active object/task; the surrounding interface already supplies project and workspace identity. |
| [EASE 5 Third Edition manual](https://www.afmg.eu/sites/default/files/2025-04/EASE_5-TE_UsersGuide.pdf) | Rev. 72, April 2025. Text sections 3.1, 4.2, 5.3–5.8 and 8.2; rendered PDF pages 16, 38 and 43 | Main window uses a ribbon, property pane, document views and status bar. Listener fields use compact labelled position/orientation groups. Material views use names, areas and spectra. Explanation is supplied by the manual/status text. |
| [EASE 4.4 manual](https://www.afmg.eu/sites/default/files/2021-09/Ease44Help_0.pdf) | Main/context-menu descriptions; rendered PDF pages 18, 99 and 112, including the Insert Sequence dialog on printed p. 87 | Familiar field groups, units and explicit action buttons are useful. Its small typography, abbreviations and older visual styling are not copied. |
| [Illustrator Properties](https://helpx.adobe.com/illustrator/desktop/get-started/learn-the-basics/properties-panel-overview.html) | Official selection/document control groups, shared properties and expandable additional controls | Inspect the current selection; show document controls when nothing is selected. Avoid repeating the object name in an overline, title, subtitle and field. |
| [Illustrator Contextual Task Bar](https://helpx.adobe.com/illustrator/desktop/get-started/learn-the-basics/contextual-task-bar-overview.html) | Official description of selection/tool-dependent actions and visibility controls | Apply relevant actions to existing inspectors/toolbars. A second floating action bar would add clutter to this particular shell. |

The PDFs were downloaded to temporary QA storage and their cited figures were
rendered and inspected locally. No vendor screenshots are bundled with the app.
These are versioned references, not claims that every current vendor screen is
identical or that one vendor dictates the redesign.

## Design interpretation

The common pattern is an instrument panel: labelled controls and values occupy
the work area; extended explanation appears when requested. The former prototype
instead repeated onboarding prose in nearly every section and output card.

Use one contextual title, restrained group labels, aligned rows and standard
controls. Retain useful space and readable labels; deleting repeated sentences is
preferable to reducing the entire interface's type size. Short names, units,
selected methods, missing values and actionable status must remain visible.

Help is supplemental. It cannot replace validation, import omissions, unresolved
materials, storage conflicts or the consequences of opening the enclosure.
Details is an explicit inspection action, so it may open a closed explanation
panel. Selecting another object/output alone must not reopen a closed panel.

See [Decision 0014](../decisions/0014-compact-workbench-information.md) for the
implemented scope and acceptance evidence.
