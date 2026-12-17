# Local verification and the GitHub Actions budget

Recorded on 17 December 2026 after the owner requested limited Actions usage.
This changes when qualification runs, without removing tests or changing the
scope of earlier recorded results.

Routine verification runs on the local development machine. Choose the affected
tests first. Run the broader local suite when the change warrants it, with
bounded parallelism so the machine remains usable. The existing entry point is
`python scripts/verify_workbench.py`, with `--frontend-only` and `--backend-only`
for the relevant scope. Native backend checks require the prepared local
runtime and engines. Workflow-only edits receive local syntax/configuration
checks and do not justify another application build.

All five Actions entry workflows are manual-only. This includes shared desktop
packages, workbench integration, UI contracts, legacy builds and legacy Flatpak
packaging. Reusable `workflow_call` definitions stay available to their parent
workflow. Commits, pushes, PR updates and merges do not automatically start
these workflows. There are no scheduled qualification runs.

Hosted OS qualification is reserved for an explicitly agreed platform or release
checkpoint. Select the workflow needed for the changed component. Do not run
legacy packaging for unrelated work, dispatch every suite on every correction,
or retry successful jobs. If a hosted failure needs debugging, inspect its logs
and reproduce locally before considering another selected job. Preserve the
last qualified source/artifact identities; a new local change is not implicitly
qualified on every OS.

The repository's existing workflow entries are disabled immediately while this
manual-only configuration is awaiting merge. This prevents the older default
branch triggers from continuing to consume the allowance. Re-enable a selected
entry only after verifying its default-branch configuration is manual-only.
Existing logs and artifacts are retained. GitHub commits, PR review and issue
tracking continue normally.
