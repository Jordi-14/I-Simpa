# GitHub delivery workflow

Adopted 16 December 2026 for the modernization work in this fork.

## Normal delivery

1. Open a phase issue before implementation. Define the user-visible result, acceptance checks, relevant plan IDs and exclusions.
2. Create a focused branch from the current integration baseline. Keep changes from separate phases reviewable.
3. Commit working increments as they are completed. Include implementation, meaningful tests and associated decisions together. Checkpoint before large experiments or refactors.
4. Open a draft pull request early, linking the issue. Update its description around the final change, test evidence, screenshots and remaining limitations.
5. Run checks against the PR head. Distinguish CI results from local native-host, scientific and human acceptance. A test passing locally is not a GitHub Actions pass.
6. Merge after applicable checks and review. Release tags and downloadable builds identify the exact complete source commit and build recipe.

Do not wait through several implementation phases before committing. Do not invent historical commits for already accumulated work. A recovery/catch-up baseline is labelled as such.

## Immediate catch-up

The audit on 16 December found a local `redesign/1.4` branch at `b055ea2`, modified tracked files and 320 untracked new files. The frontend is outside the Git repository, and the remote fork has no redesign branch. Most recent tested functionality is therefore not represented by the remote source.

Complete a dedicated integration milestone before another large feature phase:

- Preserve the tested local state, including frontend source and its lockfile.
- Bring frontend, Python services, schemas, tests and build recipes into one reproducible source layout. Update sibling-directory assumptions without changing accepted behavior.
- Review content for public distribution. Keep private project fixtures, generated studies, credentials, caches and build outputs outside source commits.
- Integrate the accumulated work in reviewable dependency groups, recording the real catch-up history.
- Add appropriate frontend, contract, Python and native checks to CI. Keep heavier scientific/device qualification explicitly identified.
- Attach phase evidence to the exact commit it tested and publish reproducible build instructions.
- Tag a release only after its complete source and build recipe are tracked.

Current planning/scientific task states are not advanced by this documentation change. The existing locally tested application remains the behavior baseline.

## Issues and project tracking

Use one issue per deliverable phase, with linked child issues when distinct changes need separate PRs. Keep each issue's acceptance checklist current. Do not duplicate every implementation detail in a separate tracker.

Issues were disabled on this fork during the audit and have now been enabled. [Issue #1](https://github.com/Jordi-14/I-Simpa/issues/1) tracks the integration milestone. Keep that issue open until its source, reproducibility and CI acceptance criteria are met; documenting this policy does not complete the milestone.

Use the repository plan for the full dependency graph and scientific qualification requirements; use issues and PRs for the work currently being delivered.

## Commit and PR boundaries

A normal PR contains a concrete behavior change and its required tests/documentation. Separate unrelated fixes and infrastructure changes when they can stand alone. The accumulated baseline may need larger commits; explain their dependency groups rather than representing them as historical incremental deliveries.

A PR description should state:
- The problem and resulting behavior.
- Relevant issue and plan IDs.
- The exact checks run, with links to evidence or artifacts.
- Screenshots for visible changes.
- Remaining limitations that affect acceptance.

Do not publish fixture data merely because it exists in a development directory. Review data rights and user project content as part of source integration.

## Fork and upstream

Daily work and review take place in this fork. Preserve upstream ancestry and attribution. Keep suitable fixes separable for potential upstream contribution. An internal fork PR is not an upstream submission, and upstream acceptance is not implied by a local check or merge.

