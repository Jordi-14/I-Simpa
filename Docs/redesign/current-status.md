# Modern workbench implementation status

Updated 17 December 2026 for integration of PRs #12, #14 and the reviewed
loading/compatibility closeout in PR #17. This overview describes the combined
application; qualification records remain pinned to their tested source revisions.

## Integrated baseline

The shared TypeScript/React/Three.js workbench uses Model, Calculate and Results.
Python owns project commands, identities, engine requests and captured results.
macOS uses AppKit/WKWebView. Windows and Linux use the Qt WebEngine host.

- [PR #12](https://github.com/Jordi-14/I-Simpa/pull/12) merged as
  `67de1e19e0c494b92cb6ae9aa732f629fab22630` with reviewed CAD revisions and shared
  desktop hosts.
- [PR #14](https://github.com/Jordi-14/I-Simpa/pull/14) merged as
  `ac90c80bbde7dd490e0d9dfebd5d4d51f7aeea0d` with enclosed-air/solid roles,
  actionable checks and the locally verified candidate.
- [PR #17](https://github.com/Jordi-14/I-Simpa/pull/17) adds deferred archived
  result decoding, retained-output verification and controlled upstream comparisons.
- The latest recorded Intel candidate is **20261217.11**, built from application
  commit `b1cfb9ff1a2c8b60dc425882219ff6921a804f1a`. Local qualification passes
  388 backend tests, all 23 frontend suites, 11 browser observations and 12 native
  window checks. Packaged calculation and exact result save/reopen also pass.

The candidate and test identities remain pinned to their recorded revisions.
The [closeout evidence](gates/loading-closeout-20261217.json) and earlier
[desktop-platform evidence](gates/everyday-beta-20261217.json) identify the
checks and artifacts belonging to each revision. Generated apps, studies and
screenshots are local build outputs. A clean checkout creates its own outputs
using the [build recipe](reproducible-build.md).

## Working scope and acceptance still open

| Area | Implemented scope | Remaining acceptance or expansion |
| --- | --- | --- |
| Project lifecycle | New/import/open, `.isimpa`, guarded native Save/Save As, originals, scenarios, checkpoints and recovery | Full legacy-extension corpus, clean installations and representative-user acceptance |
| Model preparation | Geometry intake/export, reviewed CAD updates, material and actor editing, receiving polygons/holes, groups, clipping and protected edits | Remaining format/exporter variants, advanced geometry cases and physical interaction tests |
| Air regions | Closed-boundary containment, excluded solids, explicit roles, persistent names and exact gap selection | Review ambiguous imported geometry and the retained theatre normals warning |
| Native execution | Fresh TetGen, SPPS and classical theory, selected actors/bands, frozen inputs, progress/logs, cancellation and recovery | Remaining legacy/expert requirements and acceptance across supported hosts |
| Results and studies | Real maps/responses, guarded metrics, exact values, linked inspection, frequency aggregation, comparisons and reports | Remaining quantity/method coverage, large-study performance and human acceptance |
| Direct/early acoustics | Bounded coherent direct-point model and conventional first-order specular paths with captured phase/transfer inspection | Wider source/array models, higher orders, STI, hybrid, directional/auralization and wave qualification |
| Desktop hosting | Shared interface, native file/menu/clipboard bridges, detached panels and window recovery | Physical devices/monitor transitions, accessibility, clean-machine delivery and current-revision cross-platform checks |

## Interpreting the task ledger

`pending` means the package's work has yet to begin at its declared scope.
`in_progress` covers implemented subsets together with their remaining acceptance
criteria. `complete` requires the package's full criteria and applicable
prerequisites. Integration gates remain open until their own evidence is present.

The reconciled ledger records **one complete, 40 in progress and 29 pending**
packages. Working execution, analysis, study and packaging packages are tracked
as `in_progress`. The bounded scientific implementations
also have `in_progress` records. The 70 package identities, dependency graph,
release scopes and historical qualification records are retained.
[Tasks and acceptance criteria](tasks.yaml) · [Reconciliation evidence](gates/documentation-reconciliation-20261217.json)

## Current priorities

1. Continue remaining memory, startup and cleanup qualification. The complete
   29-run study opens in about 13.4 seconds in the backend, 15.2 seconds in the
   browser walkthrough and 12.1 seconds through packaged HTTP intake, compared
   with the earlier approximately 54-second intake. Run decoding happens on
   inspection (about 1.4 seconds for the first selected run).
2. Extend controlled numerical compatibility coverage. Matched omnidirectional
   SPPS and classical controls match upstream 1.4 exactly. The directed theatre
   difference is reproduced exactly by the established directivity-pole fixes
   alone. The ten-project legacy corpus opens successfully; both exercised
   round trips preserve their checked values and hashes.
3. Resolve the retained legacy workflow checklist and record human/device
   acceptance. The [short candidate walkthrough](acceptance/local-beta-20261217.md)
   accompanies the [full inventory](acceptance/human-acceptance.md).
4. Prepare an upstream architecture/demo package and a reviewable contribution
   sequence. The modern application delivery has its own release boundary in the
   [full plan](plan.md).

SPPS repeat-seed variation is recorded as expected sampling behaviour. The
exploratory 0.5 dB checks describe the theatre study's sampling quality. Further
sampling is relevant to the small reflector-effect interpretation. The owner
accepted expected SPPS variability as ordinary method behaviour. Product
regression checks compare the effective inputs, estimators and supported outputs.
The controlled stock-versus-new evidence and its limits are recorded in the
[closeout gate](gates/loading-closeout-20261217.json).

## Verification and publication

Routine checks run locally. All five hosted entry workflows are manual-only,
and the repository entries remain disabled under the owner's limited Actions
budget. The reusable `workflow_call` definitions remain available to their parent
workflows. [Actions policy](decisions/0064-local-verification-and-actions-budget.md)

Fork PRs #12 and #14 are integrated; PR #17 carries the reviewed closeout. Upstream submission remains an explicit
workstream. The next contribution work is an architecture/demo package and
separable, validated fixes. The upstream review, contribution process and
maintenance proposal belong in that preparation. [GitHub workflow](github-workflow.md)
