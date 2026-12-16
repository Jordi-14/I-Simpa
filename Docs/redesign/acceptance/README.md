# Human acceptance package

Use **http://127.0.0.1:4199/?native=1** and the workspace folder
`Native workflow review/Human acceptance`. Start with `START.html` or
[the complete protocol](human-acceptance.md). File has one **Open project…**
command for `.isimpa` and `.proj` files.

The agent exercised H01–H13 in isolated Chromium copies: 61 browser observations
passed after fixes and retests, with 30 screenshots. Action/build identities are
retained in `Agent review 2026-12-04/review.json`; the self-contained screenshot
gallery is `Agent review 2026-12-04/review.html`. This is an incremental review,
not one uninterrupted run of every action on the final hash. Final-build smoke
checks cover the unified menu, receiver-link preload/Undo, large mesh report and
full JSON export, manual/About and acceptance metadata.

Safari is **partial, not qualified**. H02/H03 have recorded passes. Later file
picker/save and interpolation attempts failed or did not complete and require
follow-up. Some file intake used DOM FileList injection, which verifies the
reader but does not qualify the OS picker. Chromium does not establish Safari
coverage.

The full backend run passed 248 tests before the final bounded presentation and
mesh-report changes; 26 delta checks and one focused mesh-report test passed
separately. These overlapping counts are not added. TypeScript, generated wire
contracts and 787 planning checks pass. The served build identities and exact
scope are pinned in [the readiness record](../gates/human-acceptance-readiness.json).

The 13 sessions explain destinations, purpose, actions and expected results.
The appendix retains all 35 families and 246 required cases. **Help → Human
acceptance** records Pass, Fail, Blocked and not run with frontend/backend build
identities; automated results never create human acceptance.

The [controlled fixture](../gates/human-acceptance-fixture.json), original files
and existing user study remain protected. The final preview update preserved
its physical inputs, active scenario, three runs and clean state. Use a separate
Laboratori copy for destructive/Undo/failure tests and repeat the navigation,
mapping, comparison and report sessions there after the controlled pass.

Full preservation acceptance remains open. Current-standard STI, complete legacy
preprocessing/debug equivalence, GUI-toolkit/custom-element extensions, installed
OS/device/monitor behaviour and stock-versus-new human observations require
separate evidence. Desktop packaging has not started; no removal is approved.


The active preview was updated on 2026-12-05 after the
[HTML baseline regression repair](../decisions/0047-html-baseline-regression-repair.md).
Use the new screenshot package at
`Native workflow review/HTML baseline regression review 2026-12-05/review.html`.
Earlier review counts above are historical evidence on their recorded builds.
The current scope and build identities are in the readiness/regression gates;
full H01–H13 and all 246 cases are not claimed rerun on this final hash.
