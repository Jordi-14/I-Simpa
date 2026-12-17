# Workbench acceptance

The owner reports that the 20261217.15 installer works well; [recorded feedback](beta-installer-feedback.json) keeps the remaining clean-machine and physical checks separate.

Current Intel beta: [short acceptance guide](distributable-beta.md) and [source-pinned evidence](../gates/distributable-beta-20261217.json).

Updated 17 December 2026. Start with the
[local beta walkthrough](local-beta-20261217.md) for the recorded candidate and
[implementation status](../current-status.md) for supported scope.
The [full H01–H13 protocol](human-acceptance.md) retains the 35 legacy workflow
families and 246 required cases. Each acceptance item keeps its own Pass, Fail,
Blocked or not-run observation and revision identity.

The latest local beta evidence records 383 backend tests, 23 frontend suites,
nine native test groups, ten browser checks and 12 native window checks. It also
records real theatre runs, an exact packaged recalculation and backend-loss
recovery. Representative-user, physical monitor/device, screen-reader and
clean-machine acceptance remain open. [Dated evidence](../gates/dependable-beta-20261217.json)

A clean checkout starts its own service using the
[build recipe](../reproducible-build.md). Use the printed loopback URL and a
separate review workspace. On the original development machine, the recorded
preloaded session uses `http://127.0.0.1:4196/?native=1`. Preview processes and
ports are session-specific. File → Open uses one command for `.isimpa` and `.proj`.

## Historical 4–5 December walkthrough

The original review package is in `Native workflow review/Human acceptance` on
the development machine. H01–H13 recorded 61 Chromium observations and 30
screenshots through incremental fixes. The 248-test backend result, 26 delta
checks, 787 planning checks and port 4199 belong to that revision.
[Historical readiness record](../gates/human-acceptance-readiness.json)

Safari has recorded partial observations from that earlier walkthrough. The
later native WKWebView and package tests retain their own scope. Representative
Safari browser file-picker/save, physical input and full protocol observations
still need their specific evidence.

Current-standard STI, complete legacy preprocessing/debug equivalence and
GUI-toolkit/custom-element extension migration retain their declared requirements.
The full inventory remains the reference for preservation acceptance.
