# Project lifecycle demo

Use the workspace's **I-Simpa Workbench 02.html** in Chrome, or the local dev
preview. The guide is optional and self-paced. Starting the example keeps your
current project in Recent projects.

1. **Start.** File → Examples & lifecycle demo → Start lifecycle demo.
   The existing EASE theatre opens as a new project with one Baseline scenario,
   the original CAD asset and no invented run history. Keep the guide open or
   minimize it using the chevron. Drag the title bar to move it out of the way;
   arrow keys move the focused handle and Home resets its position. The guide
   keeps its position between steps. Its action buttons open the commands directly.
2. **Save the starting project.** File → Save project file. Keep the downloaded
   `.isimpa-study` file. This is a complete portable project, separate from local
   browser recovery.
3. **Calculate a baseline.** Open Calculate. Select Direct sound level and Total
   sound level. Keep the preselected approaches and run the demo. Inspect Results.
   These are synthetic solver values used to exercise the workflow.
4. **Create a real alternative.** File → Scenarios. Copy the current scenario as
   Roof treatment. The header now names that editing scenario; the baseline run
   remains frozen.
5. **Change a material.** Use Select roof faces in the guide, or select the Roof
   treatment saved selection in Model. In Properties choose ROCKWOOL 3 and Assign
   to selection. Geometry protection stays on. This changes only the alternative.
6. **Review revised CAD.** File → Update geometry → Use included revised DXF.
   Expect **571 unchanged, one changed, one new**. No geometry is applied yet.
   Select Changed and inspect/confirm the moved reflector. Select New, give the
   new face a material (for example WOOFLR HWD), and choose Two-sided panel.
   Confirm the proposed room remains enclosed, then Apply geometry.
7. **Undo and Redo.** Undo once: the preceding geometry/assignments return together.
   Redo: the accepted update returns. Original CAD revisions remain in Original
   imports, and the baseline run retains its original scene.
8. **Capture the alternative.** Run the same outputs. In Results choose Total SPL
   and Compare runs. Select baseline as Reference and the treatment as Alternative.
   Inspect shared-scale maps and Difference. The displayed change is illustrative
   fixture behavior, not a physically qualified prediction.
9. **Save and reopen everything.** Save project file again, then File → Open
   project file and choose the latest export. A browser may append `(1)` to a
   repeated download name. Review the counts: **two scenarios, two captured runs,
   two original CAD assets**. Open it and verify the active scenario/materials,
   update report and run history. Opening an older differing file offers a
   separate copy rather than overwriting newer local work.
10. **Inspect recovery.** File → Recovery. Earlier input revisions can be recovered
    as separate projects. The current/later project stays in Recent projects.
    File → Original imports downloads the exact original CAD files.

Additional checks: create a blank/dimensioned project with File → New project;
try a real native tutorial `.proj`; stage CAD without units; cancel a preview;
try switching projects with an unapplied source/material draft. Every such action
must either preserve the current work or explain the unresolved condition.

Native opening is a reviewed browser projection with the full original archive
protected. Reference-library coefficients absent from the archive remain missing;
all native result formats/parameters and edited `.proj` writeback are not yet
production-qualified. Use the Workbench project format for this demo.

## Built-in walkthrough for beta and production

Following the user's 2026-11-30 review, plan a similar opt-in walkthrough with a
small, purpose-built room: one enclosed volume, one source, a few point receivers,
one mapping plane at 1.2 m, a few clearly named materials and a two-sided reflector.
Bundle baseline/revised CAD and all required inputs. Keep the normal commands and
real calculation services, clear menu paths, movable guide and self-paced steps.
Starting it creates a separate example and preserves the user's working project.

The current browser demo continues to use the theatre. The smaller production
example and native walkthrough integration remain planned; this review does not
qualify production calculations or close A07. See
[Decision 0015](decisions/0015-movable-and-discoverable-walkthrough.md).
