# Default project format: .isimpa

Approved by the user: 2026-12-02 (Europe/Madrid).
Status: native schema-1 reader/writer, authoring, migration and recovery implemented
in the bounded local workflow (Decision 0038); full corpus/stock-GUI/platform
qualification pending.
Owners: S01/A04 contracts, B1-03 persistence, B3/B4 run/result preservation,
B6-03 compatibility and B6-04 packaging/file associations.

## Decision

Use **`.isimpa`** as the new application's normal Open/Save/Save As project format.
Keep **`.proj`** for legacy import and explicit, compatibility-checked export.
Versions belong inside the file, not in its extension.

`.isimpa-study` is historical browser-prototype material, not a third production
project format. Retire that writer when the new format is introduced. Convert
retained prototype fixtures through a one-time migration path if needed; do not
maintain or expose it as another normal save choice. Synthetic prototype runs
must retain their synthetic origin and cannot become native results by conversion.

The native preview now writes `.isimpa` for normal Save/Save As. Legacy `.proj`
is an explicit checked export and does not replace the modern save point.
The implementation and evidence are recorded in [Decision 0038](0038-native-project-authoring.md)
and the [native authoring guide](../native-authoring.md). Existing originals are
retained; files are not converted by changing their suffix.
Decision 0013 and project-lifecycle.md remain evidence of the older prototype;
this decision supersedes their production extension naming.

## Format and authority requirements

S01/A04 must specify the versioned container and canonical-state contract before
production implementation. Reuse the established single Python document authority;
do not introduce a second independently mutable model merely for serialization.
No serialization technology is selected by the filename decision alone.

Require an unambiguous format identity, schema version, required-feature and
reader-compatibility information, and integrity/size records for stored assets.
A renamed unsupported file must not masquerade as an editable legacy project.
Unsupported required features or future schemas lead to safe rejection or an
explicit read-only path; saving cannot silently strip or downgrade them.

Preserve the complete supported study: project/scenario/entity identities,
geometry and coordinate frames, materials, sources and referenced directivity
assets, listeners, receiving polygons and sampling definitions, groups and CAD
lineage, environment/method settings, immutable run captures and raw results.
Unknown extension data and original imported assets remain recoverable. Migration
must not rebind historical receivers or reinterpret old result estimators.

Keep original `.proj` bytes protected. Save migration into a separate `.isimpa`
file using verified staging and atomic replacement. Failure, cancellation,
corruption, missing assets and recovery must preserve the previous good document
and truthful saved/modified state. Reopening must restore the same study meaning.

## Legacy export

`.proj` is an explicit export target with a named legacy-version/profile check.
Report what is representable, converted, unsupported or excluded before writing.
Only a qualified equivalent representation can be exported as a faithful study.
If fidelity cannot be established, block that export; any separately approved
conversion must produce a separate file and state its changed semantics.

In particular, do not silently replace a polygon-aware receiving domain with a
covering rectangle or relabel its corrected results as legacy-sampler results.
Reading a result in an old viewer and editing/rerunning its inputs in that old
application are separate compatibility promises. An unchanged suffix or a new
suffix alone proves neither promise.

## Acceptance and sequencing

1. S01/A04: specify version/feature negotiation, identity rules, authority and
   migration examples; distinguish prototype, legacy and new-native provenance.
2. A03/B1-03: exercise the old-project corpus, unknown data, protected originals,
   migration/save/reopen, missing assets, interrupted writes and recovery. Include
   the real Laboratori archive with its retained runs and receiving lineage.
3. B3/B4: verify frozen inputs, raw output hashes, units/bands/time axes and
   estimator identities survive migration; old results remain unchanged.
4. B6-03/B6-04: qualify applicable COMP-01–12 cases and file-open/association
   behaviour on Windows, macOS Intel, macOS Apple Silicon and Linux. Verify
   faithful legacy export, explicit refusal of incompatible export, and safe
   handling of unsupported new files.

These are additions to existing packages and gates, not new completion claims.
There remain only two user-facing production project extensions: `.isimpa` and
legacy `.proj`. Approval changes no existing task state or release dependency.
