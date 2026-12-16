# 0055 — Desktop reliability and pipeline qualification

Date: 14 December 2026. Status: implemented for the local Intel alpha;
physical and supported-platform acceptance remain pending.

The next desktop phase keeps the accepted React/Three.js interface and existing
engines. It qualifies the packaged workflow and strengthens file ownership;
it does not replace the interface or remove a capability.

## File ownership and failure handling

Native Save resolves its destination using the requesting document context,
including when two independent copies of one study are open. Each opened study
retains the checksum of its external file. An ordinary Save refuses to recreate
a moved/deleted file or overwrite external changes. The user must reopen the
changed file or choose Save As. Checks occur before export, after export and
immediately before replacement. This is optimistic conflict detection, not an
operating-system lock against arbitrary concurrent writers.

The prepared archive is verified and atomically replaced on the same filesystem.
Dirty state is committed only after the external write succeeds. A failed recent
files index does not turn a successful project save into a reported failure;
the recovery warning retains that distinction. Malformed index entries are
discarded safely. The builder refuses to replace a bundle with running processes.

## Qualification lanes

The corpus includes a legacy tutorial, Elmia Hall, Laboratori and a generated
12 × 9 × 4 m room. The downloaded teaching-room archive has the tutorial's
identical SHA-256 and is not counted as another model. Each case uses fresh
geometry preparation, TetGen, actual SPPS, finite nonzero point-response energy,
typed results, Unicode Save As and exact entity-identity save/reopen checks.
Original input files must retain their checksums. These small 1 kHz runs are
operational controls; they do not establish numerical convergence or calibration.

An isolated native host checks startup, model picking, empty-space deselection,
navigation routing, dirty/draft close guards, Save As cancellation, large saves,
captured results, window recovery and forced host loss during a real run.
Automated dialog choices, synthetic routing and frame cadence are named as such.
The QA channel exists only in a compile-time test build and serializes requests;
the shipping executable contains no QA marker. The user's active session is not
used for these tests.

The reproducible drivers live in `scripts/desktop_qualification/`. Run the corpus
with the bundled interpreter and `PYTHONDONTWRITEBYTECODE=1` so validation does
not alter a signed bundle. Do not rebuild a bundle while its corpus is running.

## Acceptance boundary

The [machine evidence](../gates/desktop-qualification-20261214.json) records the
observed timings and explicit exclusions. Memory observations for the native
host and Python exclude WebKit subprocesses; cumulative Python peak memory is
not a per-case allocation or leak measurement. Large archive operations remain
measurable costs, rather than being described as instantaneous.

Physical trackpad/Magic Mouse/mouse feel, actual monitor unplug/replug, a clean
Intel Mac, accessibility, Developer-ID/notarized distribution, older macOS and
the Windows/Linux/Apple Silicon lanes remain acceptance work. A06, A07 and full
scientific/legacy-provider corpus requirements are not automatically promoted.
