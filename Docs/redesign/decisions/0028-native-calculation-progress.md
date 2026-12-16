# Decision 0028 — Native progress and controller reconnection

Date: 2026-12-01 (Europe/Madrid). The user requested visible progress and a check
of a live calculation. SPPS was still running after its web controller had stopped.
The cause of that controller exit was not established. The run was reconnected,
not restarted or cancelled.

## Progress meaning

Read SPPS's aggregate `#percentage` output from the captured stdout log. Convert
to the existing 0–1 Job.progress field; accept only complete finite bounded lines,
read a bounded tail, and retain the largest observed value. This follows the
native progressionInfo hierarchy, not elapsed time. The 5-second response window
is independent of wall-clock execution time.

Calculate shows a compact progress bar, phase, reported percentage and captured
band/source scope. The workbench activity button carries the active percentage.
Preparation/meshing and result checking are indeterminate when no numerical
progress is available. The UI never guesses a remaining time or fills the bar
using a timer. Only confirmed success displays 100%; failed/cancelled/interrupted
runs retain partial progress. The current reviewed run used 27 bands, 3 sources
and 100,000 particles/source/band (8.1 million emitted particles).

Polling is serial rather than overlapping. On loss of the service, retain the last
observed progress, state the connection problem and try to restore the authoritative
session/document/job state. A browser refresh does not submit another calculation.

## Durable monitoring and recovery

New fresh runs capture a small standalone Python process runner with their inputs.
It records a nonce, PID/heartbeat and the actual native exit code. Losing the web
controller therefore does not lose the native exit receipt. Nonzero exits and
missing/invalid output remain failures. Cancellation targets only the verified
owned process group. Imported projects never choose shell commands or executables.

The persistent loopback service can restore applied working inputs, registered
private assets and run metadata. A verified matching process is reattached without
relaunching it; queued work waits behind an attached active process. Applied input
recovery does not promise complete Undo history, editor draft or four-platform
recovery qualification. The existing advanced preparation restrictions still apply.

The already-running older job had no durable exit receipt. Its native progress
remains observable. If it ends, all requested files, input hashes and native final
output markers must validate before recovered datasets can be exposed. Such a run
stays **interrupted / exit_status_unverified**, with imported/recovered provenance
and an explicit warning. It is not marked successful or 100%. Validated recovered
files can be inspected and preserved in a native copy. Incomplete files stay
unavailable. The wire semantic guard admits this narrowly labelled recovered case,
not arbitrary failed-job datasets.

The current host's process identity/adoption uses POSIX process inspection.
Windows and complete installed lifecycle/host qualification remain open. No
scientific, A07 or platform gate is promoted by this change.

## Evidence

- `test_job_progress.py`: 6 controlled process/parser/recovery tests.
- `test_fresh_study.py`: 3 native/analytical/input tests with the new runner.
- Existing execution, service and wire regressions are recorded separately.
- `qa/native-progress-browser-results.json`: 5 read-only checks against the actual
  user's running calculation, including an increasing percentage and completed /
  cancelled state bars. Screenshot: `qa/native-progress-live.png`.
- See `gates/native-calculation-progress.json` for the final scoped evidence.

## Follow-up — recovered Elmia outputs

The original 27-band run ended with both native completion/output markers and an
empty stderr log. All requested files passed validation. Six 5-second point
responses (1,000 bins each) and two surface datasets (1,702 and 1,156 triangles)
were decoded, each with 27 bands. A read-only live API check at 1 kHz found no
missing samples in any of those datasets. This establishes readability, not an
independently observed zero native exit or scientific validation of the values.

Display **Results recovered** for the narrow interrupted / exit_status_unverified
case that has datasets. Suppress the final partial percentage in that case, since
it otherwise looks stuck at 99.8%. Keep the underlying interrupted state, partial
progress and provenance unchanged. Preserve an explicit exit-status warning in
Results and the inspection action. Number runs consistently in Calculate and
Results even when cancelled runs have no datasets. Other interrupted or failed
runs retain their existing handling; no broad success reclassification occurs.

Evidence: `qa/native-recovered-browser-results.json` and the response/mapping
screenshots. No calculation was submitted or cancelled during this investigation.
