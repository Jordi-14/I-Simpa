# 0052 — Correctness and UI repairs following the full audit

Date: 2026-12-10 (Europe/Madrid).
Status: implemented; evidence and qualification limits are recorded separately.

The user requested correction of the problems found by Decision 0051. The audit
is retained as historical evidence; a successful repair does not rewrite its
failed observations or imply a new human/scientific acceptance.

Native spectral input now resolves frequency labels against the simulation
axis, rather than assuming equal-length positional source tables. Allocation,
active-band validation and sparse-table handling cover sources, materials,
receiver noise and fittings in the shared native reader. Original sparse input
is preserved: unavailable source bands are not invented. Actual SPPS receiver
files for the three-band and full-table controls are byte-identical; the active
1 kHz source remains 80 dB. Classical-theory controls also match.

Region preparation reuses coincident scene facets and conforms shared constraint
edges. Acoustic materials and receiver markers retain their provenance; virtual
partitions do not turn into opaque room walls. The saved failing scene-fitting
study now meshes and calculates with all four definitions active and its source
geometry unchanged.

Editor repairs give material actions one footer, protect asynchronous library
loads, retain keyboard tree focus during selection, validate polygon holes
before submission and protect owned modal drafts. Console export preserves
recorded output/errors. Image clipboard export shares the existing image
dimensions/camera/section path and reports unsupported/permission failures.

Result derivation uses immutable captured bases regardless of the displayed
derived quantity. Canonical identities avoid duplicate receivers after group
changes and distinguish derived bands/settings. Advanced GAP data has qualified
time, energy-channel and metadata semantics. Complete retained text uses the
verified original asset, without truncating long lines or weakening wire scalar
limits. The Core BIN adapter displays original geometry and assignments without
inventing acoustic quantities.

Renderer changes remove continuous idle drawing, release contexts/resources,
invalidate appearance changes, recover graphics loss, and prevent stale async
geometry commits. Recording sessions own their streams/callbacks and cannot
continue an old canvas under replacement-source metadata. Recorded motion resets
playback on source replacement. The audit's old Chrome-session freeze has no
uniquely established cause; controlled recovery/lifecycle results are scoped
evidence rather than blanket browser/OS qualification.

Read-only model diagnostics identify coincident and zero-area triangle supports
with original selectable surface identities. Diagnostics do not weld, remove or
silently repair geometry, including opposing faces or nearby parallel panels.

[Repair evidence](../gates/full-ui-repairs-20261210.json) pins exact native,
frontend, UI and source-integrity checks. Original user previews and files remain
protected. Unsupported external-provider/scientific capabilities, native-host
integration and physical-device qualification remain explicit requirements;
this repair does not claim pressure/STI/A-weighted processing or full legacy
plugin equivalence. No production task state or qualification gate is promoted.
