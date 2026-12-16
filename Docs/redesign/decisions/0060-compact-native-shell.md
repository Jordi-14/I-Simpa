# 0060 — Two-row shell and native panel windows

16 December 2026. Requested in issue #3: reduce application chrome to two rows,
use the operating system's menus and preserve the existing workflows. The
follow-up explicitly includes multiwindow and multiscreen behavior.

The main window has a 42 px workspace row and 40 px contextual command row.
Model / Calculate / Results remain the navigation model. The workspace row
contains the editing scenario, compact save state, captured-run context where
applicable and calculation activity. The project name belongs in the native
window title; the browser fallback retains an abbreviated inline title.

The permanent branding/version row and normal engine badge are removed.
Controls remain in View/Help and the status bar. Informational messages use
temporary overlays rather than another toolbar row; action instructions and
errors remain dismissible and visible as needed. Less-frequent actions enter
labelled overflow menus when the toolbar narrows, without dropping commands.

One command inventory drives native File/Edit/Create/View/Tools/Help menus and
the compact browser application menu. Native hosts negotiate menu protocol 1;
the fallback stays available until the host accepts it. Native command dispatch
rechecks current availability. Undo/Redo and Copy respect focused text editors,
including native file dialogs, while application actions use the current study.
The native Window menu remains available.

Viewport controls travel with the detachable 3D viewport. At smaller widths,
standard views use a selector and display/navigation controls remain in the
local Display menu. Menus are rendered in their trigger's document. Dialogs
belong to the focused panel window; their stable portal container can recover
to the main document if that window closes.

Native panel-window protocol 1 registers stable panel identities, meaningful
titles and requested initial sizes. Native frames are saved per panel identity.
Saved detached panels reopen as real windows on native hosts; browsers retain
the floating fallback because automatic popups cannot be assumed. Closing a
panel redocks its unapplied draft. Clean application shutdown retains detached
layout preferences for restart.

Window recovery checks reachable title bars on connected screens. Renderer
pixel density follows its owning window, including document adoption and
resolution changes; navigation state clears when its owning window blurs.
Native backing-scale changes also notify the view through a resize event;
headless emulation can change reported density without emitting a media-query
change. Detached rendering uses the panel's own animation-frame window,
including after restoration and while the main window is minimized.
Actual dual-monitor unplug/reconnect and physical-device feel remain separate
human checks when only one display is attached.

The scientific methods, project format and original project files are unchanged
by this UI phase. Scope and evidence are recorded in the compact-chrome gate;
this does not close wider A06/A07 or platform/scientific qualification.

Git integration is transitional under issue #1. The affected frontend sources
are now tracked under `src/workbench-web`; the active local preview still uses
the sibling frontend. Their equality is verified for each recorded build. The
feature remains a draft until the complete source layout and build recipes are
integrated; no source-based release tag is inferred from this local Alpha.

References:

- [AutoCAD for Mac native menus and tool sets](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-LT-MAC-Customization/files/GUID-8ACA5693-657B-460C-8A36-0A230CDE7A71.htm).
- [EASE 5 task ribbons and quick access commands](https://www.afmg.eu/sites/default/files/2025-12/EASE_5-TE_UsersGuide.pdf).
