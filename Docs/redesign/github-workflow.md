# GitHub delivery workflow

Updated 17 December 2026 after PRs #12, #14 and #17 merged into the fork's `main`.
The active source includes the frontend, Python services, schemas, tests and build
recipes. [Implementation status](current-status.md)

## Delivery sequence

1. Track a concrete deliverable with its user-visible result, relevant plan IDs,
   acceptance checks and expected scope in an issue.
2. Create a focused branch from the integration baseline. Stacked PRs record their
   prerequisite PR and are retargeted once that prerequisite reaches `main`.
3. Commit working implementation, meaningful regression checks and decisions in
   reviewable increments.
4. Keep the PR description aligned with the final behaviour, tested source,
   screenshots and remaining acceptance work.
5. Run affected checks locally. Use previously qualified evidence only for its
   recorded revision and scope. Preserve the local/hosted/human distinction.
6. Merge the reviewed result after the applicable checks. Keep release builds
   tied to the exact source and recipe that produced them.

All five hosted entry workflows are manual-only and their repository entries
remain disabled under the owner's limited Actions budget. Routine pushes, PR
updates and merges keep that budget intact. Selected platform/release checks can
use a chosen workflow when its scope warrants the cost.
[Actions policy](decisions/0064-local-verification-and-actions-budget.md)

## Current integration

- The integrated alpha source and Intel release are recorded by
  [Decision 0061](decisions/0061-reproducible-integrated-alpha.md).
- [PR #12](https://github.com/Jordi-14/I-Simpa/pull/12) merged reviewed CAD revisions
  and shared hosts as `67de1e1`.
- [PR #14](https://github.com/Jordi-14/I-Simpa/pull/14) was retargeted to `main` and
  merged the locally verified air-region candidate as `ac90c80`.
- [PR #17](https://github.com/Jordi-14/I-Simpa/pull/17) merged loading/compatibility
  closeout as `98dce79`.
- The [Distributable beta milestone](https://github.com/Jordi-14/I-Simpa/milestone/1)
  tracks compatibility #18, resources #19 and packaging/acceptance #20.
  [PR #21](https://github.com/Jordi-14/I-Simpa/pull/21) carries the locally verified
  implementation and its source-pinned package. Physical acceptance stays open.

Issues #11 and #13 retain their remaining human/platform acceptance items after
these implementation merges. An issue closes when its own deliverable is met.
The [task ledger](tasks.yaml) carries the full dependency and acceptance graph.

## Review and provenance

A PR description leads with the concrete problem and resulting behaviour, then
records relevant tests, source identity and material limitations. Historical
logs, qualification records and release hashes retain their dates and scope.
Public source includes reviewed example data, attribution and required license
notices. Generated builds, working studies, caches and private fixtures stay in
their designated output locations.

Use a separate worktree for documentation/integration work alongside another
active branch. Keep uncommitted changes with their owner. Merge commits preserve
ancestry when later stacked work depends on the earlier branch.

## Upstream contribution

Daily delivery uses this fork. Suitable native fixes, reusable service/build
boundaries and application changes form the proposed contribution sequence.
Prepare the architecture/demo and migration/maintenance package early. The
[upstream workstream](plan.md#15-reuse-fork-strategy-and-upstream-contribution)
records the actual contribution process and submission evidence. Upstream
submission and maintainer acceptance keep their own recorded outcomes.

## Historical catch-up

The 16 December audit found the frontend in a sibling directory and an
accumulated local source tree. The integrated alpha milestone subsequently
brought the canonical source, dependency locks and build recipe into this
repository and recorded its real catch-up history. The original integration
records remain in the dated [execution record](status.md).
