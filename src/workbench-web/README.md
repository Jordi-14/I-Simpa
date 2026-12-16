# Workbench frontend integration

Issue #3 introduces the compact shell and native window/menu bridge here under
version control. The preserved baseline commit makes the existing behavior and
the feature diff reviewable. The implementation and validation still run from
the existing local `web-prototype-v2` sibling while issue #1 integrates the rest
of the frontend, Python services and build recipes into the repository.

These are tracked source snapshots of the active frontend, not a second
independently maintained UI. Before committing a change, verify that each
tracked source matches its active counterpart. The integration milestone must
remove this transitional layout and establish one buildable source tree before
the feature PR is merged or a source-based release is tagged.

The portable menu checks run after `npm ci --ignore-scripts`:

```sh
node qa/menu-contracts.mjs
```

They preserve the pre-change application-menu routes across workspaces, check
context-dependent disabled states and verify the native JSON representation.
GitHub also type-checks the native Swift bridge. These checks do not build or
qualify the complete application. Full frontend builds, browser/native UI
walkthroughs and physical-monitor testing remain separate recorded evidence.
