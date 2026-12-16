# Decision 0020: Device-appropriate app navigation and a trackpad browser demo

Date: 2026-11-30 (Europe/Madrid).
Status: accepted interaction direction. Production integration remains planned;
the browser implementation and its actual checks are recorded by the prototype
verification manifest. No native, scientific or platform gate is promoted.

After the [navigation reference review](../research/trackpad-navigation-standards.md),
the user accepted documenting device-appropriate controls for the application.
For the browser demo, the user explicitly requested trackpad controls only because
that is the input being used to review the frontend. Do not add a browser input
preference, Auto detector or navigation-profile chooser for this testing stage.

## Production application contract

| Input | Pan | Zoom |
| --- | --- | --- |
| Trackpad | Two-finger movement freely in both axes, including diagonal movement | Pinch at the pointer |
| Mouse | Middle drag or Space-drag; Shift-scroll remains a pan fallback | Mouse wheel at the pointer |
| Magic Mouse | Space-drag or Shift-scroll | Vertical surface scrolling at the pointer |

Right-drag continues to orbit. A stationary right-click opens the context menu on
release; an established drag suppresses the menu. Option/Alt-left drag remains an
orbit alternative. Keep explicit pan/zoom controls and useful keyboard/modifier
fallbacks for devices without a usable pinch or middle button. Pan, zoom and orbit
change presentation, never project geometry, selection or acoustic inputs.

Use verified device information from the selected native host when it is available,
with normalized intent passed to the frontend. Device identification, gesture
phases, precise deltas and host forwarding vary across platforms and drivers.
Do not promise that smooth/pixel deltas distinguish a trackpad from a Magic Mouse
or another high-resolution mouse. A remembered input override may be necessary
where identification remains ambiguous; its production integration is still
planned and must be verified on the supported hosts.

The contract is based on input behavior across operating systems. Two-finger
panning and pinch zoom are not restricted to macOS; compatible Windows touchpads
support them too. Native support and physical-device feel remain qualification
work rather than a consequence of browser tests.

## Browser demo for the current review

Use one trackpad-oriented mapping throughout Model, the CAD preview and 3D Results:

- Every unmodified two-axis wheel/scroll gesture pans, whether horizontal,
  vertical or diagonal. A small vertical component must never change pan to zoom.
- Pinch zooms. Preserve the Ctrl-marked wheel pinch path and Safari gesture path.
- Ctrl/Command-wheel is an explicit zoom fallback.
- Right-drag orbit, Option/Alt orbit, Space-drag/middle-drag pan and the existing
  navigation buttons remain available.

The earlier vertical-scroll-zoom / horizontal-pan hybrid is superseded in the
browser demo. No angle threshold or scroll-direction classifier is required:
ordinary scrolling always pans here. An ordinary mouse wheel will therefore pan
in this demo too; this deliberate testing choice does not replace the production
mouse-wheel-zoom requirement.

Help, hints and accessible canvas descriptions must match this mapping. The
browser's inability to identify every physical input is not presented as a
finished application limitation; native integration will implement and qualify
the device-appropriate contract separately.

## Evidence boundary

Use browser checks for horizontal/vertical/diagonal pan, pinch/modifier zoom,
projection modes, shared/detached views and data/selection preservation. Physical
Mac trackpad, Windows Precision Touchpad, ordinary mouse and Magic Mouse testing
is still required to establish the production feel and driver behavior. Preserve
existing right-click/drag semantics. The prototype manifest records executed
checks; this decision itself claims no pass count or gate closure.

Current verification: TypeScript and the 1,660-module standalone build pass.
Twenty-two navigation checks across Model, CAD preview, 3D Results, orthographic
and detached views; 16 right-click/orbit regressions; and seven offline production
checks pass (45 current automated checks). Tiny diagonal noise, vertical motion,
momentum tails, Ctrl/Command pinch-style wheel and Safari-style gesture routes
are covered. Navigation preserves project inputs and selection. These synthetic
checks do not replace the user's physical trackpad trial. Planning consistency
passes 997 checks with task/qualification states retained.
