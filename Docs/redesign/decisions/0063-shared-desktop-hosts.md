# Shared desktop hosts

Implementation direction recorded on 17 December 2026. Tracked by GitHub issue #11.

The existing React/TypeScript/Three.js interface and Python command authority are shared across desktop hosts. macOS keeps its AppKit/WKWebView host. Its builder now targets the selected Intel or native Apple Silicon architecture and includes the DXF reader dependencies.

Windows and Linux use a thin Qt WebEngine host. It implements the same native bridge for application menus, file dialogs, safe Save/Save As, recent files, clipboard, PDF export and detached panels. Commands retain their current Model, Calculate and Results destinations. Each platform package includes its own CPython authority, native engines, input resources and dependency metadata. The Qt host uses a separate interpreter for calculations and utilities so the established process supervisor can launch and recover its captured runners.

Native file transport uses Qt networking on the UI event loop. The schema fingerprint treats Windows and POSIX newline conventions equivalently.

Workspace ownership uses the host platform's file lock. Save replacement verifies the written copy and preserves external-change checks. Native window placement is saved and recovered when a display disappears. Precise scrolling pans and a wheel zooms, with a native device override and the established navigation event contract.

The optional Qt environment has its own version and checksum lock. The bundled Python receives the pinned Certifi 2026.11.20 CA data for TLS verification, including its MPL 2.0 metadata. The packager records the certificate-data hash and validates every bundled symlink. CI builds Windows and Linux packages, exercises the actual shared interface and verifies a packaged fresh-mesh SPPS/edit/save/reopen workflow. A native Apple Silicon lane builds the AppKit package and verifies the same packaged calculation workflow.

Automated host checks and package execution each receive their own evidence. Physical devices, physical display changes, clean-machine installation, accessibility and representative-user acceptance retain explicit unrun outcomes until observed on the relevant hardware. Existing Intel releases remain available during qualification of the additional hosts.

References

- [Qt WebChannel JavaScript API](https://doc.qt.io/qtforpython-6/overviews/qtwebchannel-javascript.html)
- [Qt WebEngine page and transport](https://doc.qt.io/qtforpython-6/PySide6/QtWebEngineCore/QWebEnginePage.html)
- [PySide6 6.12.1](https://pypi.org/project/PySide6/6.12.1/)

- [Certifi published package and licence](https://pypi.org/project/certifi/2026.11.20/)
