# 0054 — Native Intel desktop alpha using the accepted frontend

Date: 2026-12-14. User authorized the proposed desktop-alpha phase end to end.

Keep the React/Three.js frontend, Python authority and existing C++ engines.
AppKit / WKWebView is the Intel Mac alpha host; Swift supplies platform glue,
not another project model or scientific engine. The previous Qt-widget launcher
remains historical evidence and is not the shipped workbench interface.
Apple's documented WKUIDelegate APIs provide native windows, file panels and
JavaScript UI integration: https://developer.apple.com/documentation/webkit/wkuidelegate.

The app bundles Python, NumPy, Shapely/GEOS, libsimpa and the engines, with relocated
Mach-O dependencies and ad-hoc signatures. Native Open/Save/Save As/recent files,
Finder delivery, atomic external persistence, recovery, owned-service lifetime,
shutdown guards, device-aware navigation, detached windows, window recovery and
PNG/text clipboard routes are connected. Browser iteration remains available.
The local transport binds loopback and additionally authenticates the native
renderer; privileged filesystem operations require a host-only capability.

Desktop saving first prepares and validates an immutable export without clearing
the document's modified state. It then verifies and atomically replaces the
chosen file. Only a successful external replacement commits the save point.
Already-validated retained report bytes are reused rather than reparsing a large
study repeatedly. Legacy `.proj` inputs cannot become overwrite destinations.

A bundled real-project workflow uses protected Laboratori copies, edits an actual
assigned material, generates a fresh mesh, runs SPPS and preserves the study/run
history. Separate numerical evidence compares packaged and retained older native
engine responses on matching inputs. UI automation records native QA selection
seams; it does not impersonate physical human acceptance.

A07's reviewed interface is the implementation baseline; its outstanding human
observations are not automatically accepted. A06's Windows, Linux, native arm64,
older-OS, signing and physical-device lanes remain required. This local alpha
requires macOS26 because of its existing engine build. No production minimum-OS
promise or other platform pass is inferred. See desktop/README.md and the dated
desktop-alpha evidence for actual checks and remaining boundaries.
