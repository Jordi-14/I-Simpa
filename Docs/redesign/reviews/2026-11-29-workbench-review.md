# Existing-study preview: agent walkthrough and corrections

Date: 2026-11-29 (Europe/Madrid).
Reviewer: agent using an isolated Chrome profile, browser controls, screenshots
and data/export inspection. This is supporting design evidence, not a
representative-user session or A07 pass.
Decision: [0011](../decisions/0011-agent-workbench-review-and-response-views.md).

## Outcome by requested review area

| Area | Observed scope / result |
|---|---|
| Approach selection/shared settings | Defaults and explicit overrides remain stable; compatible outputs share one settings card; planned methods block rather than substitute; saved tuning and frozen metadata checked. |
| Mapping-only levels | Direct/Total, 27 bands, 2,204 complete clipped cells, Plan/3D controls, linked sample/spectrum/table and CSV/PNG/SVG remain functional. Raster check retains zero interior white gaps. |
| Point/echogram results | Fixed response-only opening, unrequested scalar readout, truncated window and linked row visibility. Seven point receivers navigate through an explicit selector; scalar and response choices remain distinct. |
| Comparison | Side-by-side/overlay/difference available for compatible scalar data. Fixed signed-scale leakage; custom absolute/difference limits remain independent; exports state subtraction and visible scale. |
| Validation/save-reopen | Direct open-scene preview, SPPS/mixed closure restrictions and unavailable room estimates checked. Prototype input file reopening preserves approach/tuning/scope. Computed run persistence is explicitly session-only. |
| Panels/Model smoke | Closing/inspecting keeps visibility stable; workspace layout retained; detached viewport navigation, linked receiver selection, worksheet edit/paste and geometry confirmation checked. Geometry-permission undo and behind-selection context actions remain functional. |

## Findings register

| ID | Severity | Finding | Resolution / evidence |
|---|---|---|---|
| REV-01 | Blocking meaning | Echogram-only displayed an empty SPL map and a 73.6 dB scalar not requested. | Fixed: main response view, active-output controls, coordinate-only table, no scalar/legend leakage. Before/after screenshot and 21-check review workflow. |
| REV-02 | Major | Response chart ended at 0.8 s for a captured 2 s setup. | Fixed: captured-duration helper shared by chart/CSV; 3.5 s walkthrough and 3.25 s standalone checks; nine helper contracts. |
| REV-03 | Blocking meaning | Difference range -10..10 overwrote absolute SPL limits on return. | Fixed: independent per-metric signed scales; custom 43..91 absolute and -7..8 difference, seconds transition, CSV/SVG checks. |
| REV-04 | Major usability | Selecting L07 left its linked table row off screen. | Fixed: reveal selected row inside the table only, respecting closed panels/owner windows. |
| REV-05 | Scope clarity | Save study wording could imply computed runs were saved. | Clarified: Save prototype inputs and session-only run-history text. Full study/run persistence is next lifecycle work, not claimed fixed here. |

Before artifacts: `web-prototype-v2/qa/review-before-findings.json`,
`review-echogram-before.png`, `review-scale-before.png`.
After artifacts: `review-echogram-only-final.png`, `review-point-results.png`,
`review-comparison-final.png`, `review-response-laptop.png`,
`preview-review-offline.png` in that QA directory.

## Verification

- `qa/preview-review-workflows.mjs`: 21 core walkthrough checks, including
  visible-control clicks, point/response-only, save/reopen and comparison exports.
- `qa/synthetic-response-contracts.mjs`: nine deterministic/time/normalization/
  availability/bounded-size checks for the synthetic helper.
- `qa/preview-review-offline.mjs`: six production-file checks with no networking.
- Current runs of output-approach, mapping, clipped-3D, method-geometry,
  calculation-layout, window, selection-editing, navigation and figure-export
  regressions are listed in `qa/verification.json`.
- TypeScript and single-file production build pass. The final artifact hash is
  recorded in that manifest; native/scientific qualification is not inferred.

## Next work and unqualified scope

Continue browser New/Open, geometry import/update, migration and safe save/reopen/
recovery design. Full study/run-history persistence is a concrete requirement
there. The current exported JSON is a prototype input format, not a native
`.proj` compatibility implementation. Maintain native compatibility fixtures in
parallel as required by Decision 0003.

Simulation values/responses remain synthetic. Physical hardware gestures,
multimonitor ergonomics, native file dialogs and representative-user outcomes
remain separately unqualified. A02/A07 and all scientific/native/platform gates
retain their existing states. The corrected existing-study flows can support the
next design work without being advertised as a production release.
