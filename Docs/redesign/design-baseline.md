# Workbench design baseline — WB-A07-C2

The accepted three-workspace design is implemented in the canonical React frontend and native hosts. Current source, scope and qualification are in the [implementation overview](current-status.md). The C2 values below retain the dated browser-design reference. The compact two-row native shell is recorded in [Decision 0060](decisions/0060-compact-native-shell.md), and the later model checks in [Decision 0065](decisions/0065-dependable-air-regions-and-local-beta.md). A07 human acceptance remains open.

Version: **WB-A07-C2**. Date: 2026-12-01 (Europe/Madrid).
State: **published candidate for review; A07 remains pending**.

This records the single current browser design, including its component and
interaction conventions. It introduces no new visual direction or workflow
preset. Candidate source/standalone hashes and final checks are recorded in the
historical sibling prototype's `qa/verification.json`; the canonical repository retains the [native baseline record](gates/native-ui-baseline.json).
Use that revision together with this document; a mutable preview URL alone does
not identify the reviewed candidate. The [C2 browser register](reviews/2026-12-01-a07-browser-register.md) records
current coverage and exact evidence. The [earlier C1 baseline review](reviews/2026-11-30-a07-baseline-review.md)
retains the historical findings and human review script.

The values below are derived from the current source and CSS cascade. They are
observed component values, not a newly imposed universal spacing scale. Source
implementation and automated checks do not establish contrast compliance,
representative-user acceptance or native/platform qualification.

## Navigation and workspace responsibilities

The application has three primary workspaces, following
[Decision 0004](decisions/0004-three-workspace-navigation.md):

| Workspace | Primary task | Supporting panels and boundaries |
| --- | --- | --- |
| Model | Prepare and inspect editable geometry, materials, sources, point receivers and mapping surfaces. | Project structure locates objects; Properties edits the selection; Edit selection provides rows for bulk changes. Room Properties, Materials and Source editor use the shared panel system. The worksheet and tree have different roles, rather than repeating a second project browser. |
| Calculate | Choose outputs, their applicable calculation approaches, scope, bands and settings; resolve preflight issues and launch a captured request. | Calculation details explains the focused output/settings/check. Project reference is optional context. The full Model tree and editable object Properties do not occupy the default calculation workspace. Only methods used by selected outputs need tuning. |
| Results | Inspect captured runs and their receiver domains, maps, plots, values, comparisons and reports. | Run history and Result details refer to captured data. Single results, comparison and response comparison remain modes inside Results. A selected mapping run opens its map; point response data opens an appropriate point view. Editing the model never rewrites a captured run. |

The common shell retains File, Edit, View, Tools and Help, a project title that
opens the project manager, the editing-scenario selector, local save/recovery
status and a Demo solver label. The workspaces do not represent quality levels.
Calculations activity is available globally, including while modelling or reading
results. The Model command line is absent from Calculate and Results. Results
context identifies captured reference/alternative data when comparing.

Project lifecycle uses the project manager and File commands; Scenarios and
Update geometry also have the discoverability routes documented in
[Decision 0015](decisions/0015-movable-and-discoverable-walkthrough.md).
The movable walkthrough is a demonstration guide, not a required project-objective
or target-setting wizard. See [Decision 0013](decisions/0013-browser-project-lifecycle.md)
for portable files, local recovery, native projection and preserved original data.

## Color and typography

The root font stack is `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI",
sans-serif`, at `16px`. This names Inter when available; it does not establish a
bundled font download. Body controls inherit the stack. Numeric table values use
tabular figures.

| Source token | Value | Current role |
| --- | --- | --- |
| `--bg` / `--panel` / `--soft` | `#f1f5f8` / `#ffffff` / `#f7f9fb` | Work area, panel surface, secondary surface |
| `--text` / `--heading` / `--muted` | `#283d50` / `#183047` / `#546b7e` | Body, heading and secondary text |
| `--line` / `--line-strong` | `#dfe7ee` / `#c7d4de` | Dividers and stronger control boundaries |
| `--blue` / `--blue-soft` / `--selection` | `#1d6bb5` / `#e9f2fc` / `#237bd0` | Action/focus, selected background, object selection |
| `--green` / `--amber` | `#27725e` / `#805a20` | Supporting success and attention states |
| `--map-border` | `#829dad` | Mapping-domain outline |
| `--shadow` | `0 10px 35px #143b551a` | Shared floating surface shadow |

These tokens coexist with feature-specific colors. Failed calculation records
use `#a04430`; cancelled/interrupted records use `#9a692b`; response comparison
uses reference blue `#1d6bb5` and alternative brown `#b47232`. Status labels,
legends, messages and actions accompany color. Material/group colors are editable
project data, separate from UI selection and status colors.

| Component | Observed text size and hierarchy |
| --- | --- |
| Standard action and normal editable content | `14px`; action weight `500` |
| Tree item / panel title | `14px`; panel title weight `600` |
| Dockable title / table body / field label | `13px`; dockable title weight `600` |
| Table heading | `12px`, weight `500` |
| Calculate section / method title | `18px` / `15px` |
| Properties title / property section | `16px` / `13px` |
| Room/source tabs / help text | `14px` |
| Calculation manager heading / record title / log | `15px` / `13px` / `12px` |
| Response comparison title / controls | `17px` / `13px` |
| Advanced example title / body | `19px` / `14px` |
| Status bar | `11px` |

Compact labels and technical metadata include `11–13px` text. Their readability,
contrast and scaling remain review conditions; this table is not an accessibility
pass. Explain complex settings through on-demand help, rather than adding an
over-title, title, subtitle and explanatory paragraph to each ordinary section.

## Density, spacing and reusable controls

The shell uses thin dividers and compact rows. Lists and output choices usually
share a panel, with row separation, rather than a card for each item. Existing
spacing includes `4`, `6`, `8`, `10`, `12`, `14`, `16`, `18`, `20` and `24px`;
there is no claim that the current CSS implements a formal eight-pixel grid.

| Component | Current dimensions and spacing |
| --- | --- |
| Standard `.button` | Minimum height `31px`, padding `6px 10px`, gap `7px`, radius `4px`, one-pixel border |
| Icon-only action | `29×29px`, padding `5px`; dock title actions are typically `25×25px` and feature overrides can be smaller |
| Checkbox | `14×14px`, blue accent |
| Field label | Gap `7px`, ordinary bottom margin `13px`; Properties uses `9px` vertical field margins |
| Panel title / dockable title | Height `43px` / `33px`, horizontal padding `14px` / `10px` |
| Data table | Body rows `30px` with `6px 10px` cell padding; sticky headings `30px` with `7px 10px`; local editors may override |
| Properties / room / source / material body | `16px` padding in the compact overrides |
| Calculate sheet / section | Sheet `0 24px 40px`; section `18px 20px`; section gap `16px`; content maximum `1040px` |
| Output choice | Minimum `44px`, padding `9px 10px`, `16px` column gap; label, applicable method and information action share a row |
| Method configuration | Padding `16px`, vertical margin `12px`, radius `4px` |
| Standard modal | Width `480px`, maximum `100vw − 28px`, maximum height `100dvh − 50px`, radius `9px` |
| Lifecycle modal | Width `min(660px,100vw − 32px)`, radius `8px`; wide editor up to `1280×880px` within viewport margins |
| Report editor | `300px` settings column beside the live document preview; editor padding `14px 18px` |

Primary buttons use blue with white text and a darker hover (`#1d66b0`; lifecycle
modal override `#1765ad`). Secondary buttons use panel/soft surfaces and stronger
hover borders. Selected controls use blue text and a pale blue background.
Disabled buttons have opacity `.38` and the default cursor; disabled fields use
the soft surface and muted text. Reasons for unavailable scientific output must
be exposed in the corresponding output/state UI.

General focus-visible rules draw a `2px` blue outline; standard controls have a
`3px` outline offset. Help has its own `2px` offset. Lucide line icons provide
the shared action vocabulary; common dock icons are `14px`, help is `17px`, with
larger icons reserved for specific headings/actions. Icon-only actions carry
tooltips and/or accessible labels in the implemented routes. Complete keyboard,
focus-return, target-size and contrast review remains required.

## Help, validation and model feedback

Help uses the reusable `ContextHelp` component: a `30×30px` question-mark trigger
opens a bounded details region, up to `350px` wide, with `16px` padding and
`14px` text at line-height `1.55`. It stays within available clipped/scrolling
bounds, opens upward when useful, permits one open help per document, closes on
outside interaction or Escape, and returns focus to its trigger on Escape.

Field validation, missing data and unavailable methods stay close to the relevant
action. Destructive enclosure changes receive explicit confirmation and visible
open-edge diagnostics; two-sided freestanding patches can be disabled without
an enclosure warning. Locate opening clears clipping and frames the problem.
Geometry remains protected by default. Selection does not automatically open or
close Edit selection; the user controls that state.

Room estimates mark changed inputs as stale and expose Recalculate. They do not
pretend that a model edit refreshed an expensive result. Band editors keep all
27 third-octave values and the established interpolation behavior, including a
constant extension when only one extreme is supplied. Plot/table unit labels and
the distinction between statistical estimate, synthetic fixture and real engine
output remain part of numerical meaning.

## Panels and window behavior

The shared docking system supports project structure, Properties, Edit selection,
3D view, receiver plot/values, Calculations, Room Properties, Materials, Source
editor, Calculation details, Project reference, Result details and Run history.
Panels can dock, float or open in a separate browser window. Floating panels drag
from their title and resize from a grip; minimum resize dimensions are `290×200px`.
Placement is clamped within viewport margins. A side-panel selector changes the
active docked editor; its content remains live when floated or detached.

Window modes share the same React content and project state. A blocked popup
falls back to floating. Closing a satellite returns the panel to its dock;
restoring a saved window layout uses floating because browsers cannot silently
reopen external windows. View commands expose reset layout. Selection changes
do not dictate whether an editor stays open. Workspace-specific side widths and
visibility are distinct from model data and are retained as layout preferences.

Typical source defaults are `225px` for Model structure, `300px` for Properties,
`340px` for Calculation details, `260px` for Project reference and `320px` for
Result details. Floating source/material editors initially use `760px` width;
the 3D view uses `850px`, most other floating panels `440px`. User resizing and
responsive rules change these values. Native multi-monitor persistence,
display-removal handling and installed desktop window behavior are not qualified
by this browser implementation.

## 3D navigation, selection and sections

The current browser demo intentionally uses trackpad controls, following
[Decision 0020](decisions/0020-device-navigation-and-trackpad-demo.md):

- Two-finger scrolling pans in both axes; a small diagonal component stays pan.
- Pinch zooms through Ctrl/Meta-wheel and Safari gesture support.
- Right-drag or Alt/Option-drag orbits; Space-drag and middle-drag also pan.
- A stationary right click opens context actions on release; any qualifying drag
  suppresses that context menu, including when the pointer returns to its start.
- Choose behind and selection cycling expose obstructed objects; context actions
  preserve an already-selected object behind front geometry.

The cube keeps labels attached to their physical faces and supports face, edge,
corner, arrow, Home and projection controls. Perspective and Orthographic are the
two projection modes. Existing navigation buttons remain available.

Sections occupy a compact toolbar above the model, allowing the model to remain
visible while editing. The nine plane choices are X, Y, Z, X=Y, X=−Y, X=Z,
X=−Z, Y=Z and Y=−Z. Offset is measured perpendicularly in metres; zero is the
literal named plane. Enable, position/slider, flip, plane display and whole-model
controls share the row or wrap at narrow widths. Closing the toolbar preserves
an active section and leaves a badge to reopen it. Split/detached views share
section state. Sections are view settings, not destructive geometry edits.

The production per-device navigation contract remains documented work. The demo
does not implement an automatic mouse/trackpad classifier or an angle-based
gesture preference UI, and synthetic wheel tests do not qualify physical devices.

## Calculation, result and report state conventions

The ordinary Calculate path is output-led. Each selected output exposes its
applicable approach; shared settings belong to the selected methods. Scope,
frequency bands and preflight remain visible parts of the request. Design
examples are isolated projects, not alternate product presets. The calculation
recovery example uses a `12×8×4m` room with two sources, one point receiver and
one mapping plane; it leaves the default theatre unchanged.

Calculations activity retains queued, preparation/meshing, running/read-output,
complete, failed, cancelled and interrupted records, stage logs and recovery
actions. A retry explicitly chooses captured inputs or current inputs. Failed
and interrupted jobs cannot masquerade as completed result datasets. The browser
executor and advanced examples are labelled fixtures; they do not run the native
engines or resume scientific checkpoints.

Results follow the captured quantity, band, method, scenario and receiver domain.
Mapping cells cover and clip to polygon borders; 2D and 3D views share the same
data. Point plots and values remain separate from mapping receivers. Comparison
checks compatible captures. Response comparison uses the same point receiver and
band, guards incompatible capture context, and identifies independently normalized
energy; it does not claim a calibrated pressure or SPL subtraction.

Reports use selected captured runs and saved definitions, disclose unavailable
data and captured advanced inputs, and preview/export standalone HTML for print.
One report definition selects one quantity/band. Native report/chart variants,
measured-response import and advanced scientific qualification remain in the
coverage review. See [Decision 0021](decisions/0021-broader-calculation-workflow.md)
for integrated behavior and limits.

## Responsive baseline and remaining review

The default Model shell uses header/workspace/ribbon rows of `53/42/48px`, the
main area, a `37px` command line and a `29px` status bar. Calculate/Results omit
the command row. At `1700px` and above, workspace variants increase shell
heights; at `780px` and below, the dockable title becomes `30px` high with `12px`
text and the workbench minimum height becomes `620px`. The body minimum width
is `360px` and the ordinary workbench minimum height is `640px`; these are current
CSS constraints, not approved minimum supported displays.

At `1000px` and below, Calculate/Results switch side docks to explicitly opened
overlay panels. Output rows wrap below a `620px` container width. Section controls
wrap below `620px` and shorten labels below `480px`. Report settings stack above
the preview below `760px`. Additional feature rules handle short windows and
narrow layouts; these values need whole-task review with text scaling.

WB-A07-C1 is the candidate to assess, not an A07 pass. Remaining conditions are:

- Final candidate hashes and current browser/offline evidence in the manifest.
- User review of ordinary study, recovery, comparisons/reports and advanced edge
  states against the same revision.
- Contrast, text scaling, keyboard/focus and physical device/window sessions.
- Reachable designs for remaining legacy editor and format/action families,
  especially fitting zones, normals/repair and receiver links/scene bindings.
- Representative legacy-baseline/comparative sessions and technical scope review.

No alternate visual layout is retained as a coequal option. Earlier repeated
title/help stacks, static cube behavior, an opaque single-method calculation
picker, Model editing panels in Calculate, separate Compare navigation and
overlay section card are superseded by the recorded decisions and this candidate.

## Canonical locations for the retained component code

These links identify the canonical copies of the retained component files.
The dated evidence records identify the original snapshot hashes.

- [Shared shell, tokens and controls](../../src/workbench-web/src/styles.css),
  [compact hierarchy overrides](../../src/workbench-web/src/compact-ui.css),
  [workspace routing and actions](../../src/workbench-web/src/main.tsx).
- [Help behavior](../../src/workbench-web/src/context-help.tsx),
  [shared panels](../../src/workbench-web/src/docking.tsx),
  [lifecycle components](../../src/workbench-web/src/project-lifecycle.css).
- [Viewport interaction](../../src/workbench-web/src/scene.ts),
  [section controls](../../src/workbench-web/src/section-controls.css).
- [Calculation manager](../../src/workbench-web/src/calculation-manager.css),
  [advanced fixtures](../../src/workbench-web/src/advanced-calculation.css),
  [response comparison](../../src/workbench-web/src/response-comparison.css),
  [report editor](../../src/workbench-web/src/study-report.css).

Report definitions reopen the latest saved selection. Modified report drafts use
the shared navigation/reload guard and an explicit save/discard/keep-editing review
on close or definition changes. This is part of the WB-A07-C1 candidate.

Command-placement refinement: [Decision 0022](decisions/0022-command-placement-and-context.md) supersedes earlier toolbar inventories. Create is the shared primary route, Project data groups project information, Display groups viewport visibility helpers, and comparison modes have stable scalar/energy meanings. Exact current preview hashes remain in the verification manifest.

## C2 browser workflow baseline

[Decision 0023](decisions/0023-browser-a07-completion.md), the [35-family browser register](reviews/2026-12-01-a07-browser-register.md) and [walkthrough](browser-a07-walkthrough.md) supersede earlier missing-editor inventories. C1 remains historical. Current identity comes from the verification manifest; this candidate is not yet accepted by the user. Native-only operations expose capability states rather than fabricated data. Core text tokens and draft/keyboard/layout support have scoped checks, not a blanket accessibility/performance pass.

## Selection clarification — user finding WR-04

Plain clicks replace selection in Model viewports and Project structure.
Command-click (Ctrl on Windows) adds/removes objects explicitly. Group selection
extends partial groups and toggles fully selected groups off; unmodified group
clicks replace the selection. Plain frames replace; modified frames add; Shift
removes. Choose behind retains initial click intent. Empty modified clicks preserve
selection, while empty plain clicks clear it. Status/help text uses this one rule;
legacy viewport profiles no longer change selection semantics.

## Feature-preservation candidate — 2026-12-03

[The current step-1 review](reviews/2026-12-03-feature-preservation.md) compares
the native subset with this agreed browser design and the legacy source/corpus.
It retains all 35 workflow families as requirements, with zero approved removals.
The [gate record](gates/feature-preservation.json) pins the exact current build
and separates fresh source/browser/corpus checks from unrun representative-user
and installed-platform acceptance. This supporting candidate does not silently
replace the previous accepted scope or declare native feature parity.
