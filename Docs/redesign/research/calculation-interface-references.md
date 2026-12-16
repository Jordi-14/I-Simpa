# Calculation interface references and output-level approach proposal

Reviewed: 2026-11-28 (Europe/Madrid).
Status: proposal accepted by the user on 2026-11-28 and implemented as the browser
baseline in [Decision 0009](../decisions/0009-output-approaches-and-shared-settings.md).
The reference observations inform interface design, not numerical qualification.

## Reference observations

- **EASE 4.4:** the manual's Mapping Calculations chapter documents separate
  Standard, reflection-enhanced and AURA mapping entry paths. Their dialogs
  separate result/source selection, receiver targets, noise and calculation
  controls. AURA generates responses which are postprocessed into multiple
  metrics. Source: [official manual, chapter V](https://www.afmg.eu/sites/default/files/2021-09/Ease44Help_0.pdf#page=307).
- **EASE 5:** its classic mapping dialog retains separate result/scope and
  calculation settings. Current Acousteer presents a metric in the Calculations
  ribbon, contextual options and linked 3D analysis. The official 5.84 screenshot
  shows STI-specific masking controls; the article describes statistical room
  contributions. Source: [official user guide, §14.2](https://www.afmg.eu/sites/default/files/2025-12/EASE_5-TE_UsersGuide.pdf),
  [AFMG 5.84 workflow and screenshot](https://www.afmg.eu/en/speech-intelligibility-live-ease-584-brings-sti-mapping-acousteer-engine).
  AFMG also explicitly distinguishes statistical STI from AURA-based assessment:
  [official STI workflow](https://www.afmg.eu/en/ease-5-state-art-assessment-speech-intelligibility).
- **ODEON:** the Job list combines source/receiver selections with single-point,
  multipoint and grid response requests. Tuning is configured separately in Room
  Setup. Sources: [official quick-start, calculation workflow](https://odeon.dk/download/Version17/QuickStartGuideAuditorium.pdf#page=13),
  [official Room Setup guidance](https://odeon.dk/faq/how-to-optimize-calculation-speed-and-quality-for-point-responses-in-complex-room-geometries/).
- **CATT/TUCT:** prediction actions distinguish direct maps, acoustic-parameter
  maps and source/receiver responses. The Predict SxR dialog places algorithm
  choice above ray/cone count, response length and physical-effect controls;
  algorithm availability also depends on room type. Sources: [official overview](https://www.catt.se/TUCT/TUCToverview.html),
  [official dialog screenshot](https://www.catt.se/TUCT/PredictSxR.gif).

The CATT dialog and AFMG 5.84 screenshot were visually inspected. EASE 4.4 and
ODEON workflow documentation was reviewed. The large EASE 5 guide exceeded the
browser fetch limit; relevant official indexed excerpts and AFMG's current
workflow article were used. These observations do not claim that every release
or edition has identical controls, or that these products implement the exact
output-by-output selector proposed below. No applications were installed/run.

## Proposed interaction

On selecting an output, reveal a **Calculation approach** selector in that output
card. Preselect one compatible approach and explain its assumptions briefly.
Allow an explicit override. Keep selectors out of unselected cards. Show a
read-only approach plus the reason when there is no actual choice. Distinguish
physical incompatibility from a method simply not being available in this build.

Rename the existing Methods section **Method settings**. It contains the settings
for active calculation configurations, with an explicit list of outputs served
by each. Engine/transport controls such as particle count and response duration
belong here. A Settings link on an output scrolls to its corresponding card.
Scope/receiver definitions remain shared where applicable. Metric definitions
and derivation inputs, such as STI's speech model/standard identity, remain
associated with the metric and reference shared project inputs without copying
their values into a second authority.

Illustrative finished-product arrangement, subject to backend qualification:

| Selected output | Approach shown beside it | Shared settings |
|---|---|---|
| Direct SPL | Direct-field propagation | Direct-field calculation controls |
| Total SPL | SPPS room-energy transport | One room-energy configuration |
| T20 / C50 | Derive from the selected SPPS response | That same room-energy configuration |

These are design examples, not a claim that every approach is implemented or
qualified in the current browser prototype.

## Necessary refinements

1. **Group compatible work.** An output request is not necessarily an independent
   propagation run. Reuse data only when method, scope, source/calibration basis,
   sampling, frequency/time definition and settings are compatible. Show each
   actual calculation once with its outputs. Different configurations of the
   same engine are not automatically one job.
2. **Keep explicit choices stable.** Adding Total SPL must not silently replace
   a deliberately selected direct-field method for Direct SPL. Explain possible
   reuse and the resulting work plan. No confirmation modal is needed for ordinary
   selection/tuning; no competing layouts or generic quality presets are added.
3. **Expose physical differences.** Statistical reverberant-field estimates,
   geometric energy transport and coherent pressure are distinct assumptions.
   A method selector must not quietly change source summation, phase meaning or
   a metric definition under a familiar output name. Show those assumptions on
   the output and capture them in the run/result provenance.
4. **Keep derivation separate from propagation.** T20/clarity/STI require suitable
   response or statistical inputs. Some can share a propagation calculation;
   their additional prerequisites/algorithm identities still need review. Never
   obtain phase from energy-only data or accept invalid decay fits as a number.
5. **Use capability-backed defaults.** The default depends on requested outputs,
   model validity, source/receiver support and verified implementation availability.
   Explain why it is recommended. Do not portray all choices as merely a
   speed-versus-quality ladder or substitute a different physical model silently.

Review/run summarizes the actual calculation groups and derived outputs rather
than implying one full simulation for every selected quantity. Existing frozen
requests, independent panels, explicit execution and numerical qualification
gates remain in force. A future implementation needs an audited capability
catalog and per-output approach/configuration references, replacing the current
hardcoded SPPS association rather than just adding decorative dropdowns.
