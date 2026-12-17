# Workbench frontend

This is the complete canonical React/TypeScript/Three.js frontend shared by the browser, AppKit/WKWebView on macOS and Qt WebEngine on Windows/Linux. The sibling `web-prototype-v2` directory is no longer a build input.

Use the Node version in the repository `.node-version` and the committed npm lockfile:

```sh
npm ci
npm run build
```

The single-file artifact is `dist/index.html`. Serve it through the Python service (`../../scripts/run_native_web.py` from this directory, using the workbench virtual environment) for actual native calculations. `npm run dev` also supports the design laboratory with clearly labelled synthetic calculations.

The bundled **Example Theatre** model, EASE material assignments and saved reflection examples originated in the author's Laboratori project and are included with the owner's explicit permission (16 December 2026). Their original filenames, hashes and source labels remain in provenance. They are demonstration inputs, not an independent scientific validation dataset.

`qa/` contains the retained browser and contract review scripts. Historical walkthrough scripts may require the dated review artifacts named in those scripts. Required clean-checkout checks are listed by `scripts/verify_workbench.py`; they do not depend on those external folders.

The [implementation status](../../Docs/redesign/current-status.md) identifies
current qualification and remaining work. The native browser defaults to the
URL printed by its local service. Historical preview addresses in dated QA
records identify those earlier sessions.
