# Trackpad navigation standards and recommendation

Reviewed 2026-11-30 (Europe/Madrid). Research/proposal only; this note does not
change the prototype controls or establish a qualified input-device detector.

The user reports that nearly horizontal two-finger movement becomes zoom as soon
as it contains any vertical component. The current shared SceneEngine handler
uses `deltaY !== 0` to choose zoom, so the reported behavior is reproduced by the
code. There is no angular tolerance or gesture-action latch. Model, CAD preview
and 3D Results share this handler.

The initial proposal was a ±15° horizontal pan sector with zoom elsewhere. The
user then clarified a stronger preference: two-finger movement should pan freely
in all directions, using pinch to zoom, provided mouse and Windows behavior remain
sensible. This latest preference supersedes the angle split as the preferred
trackpad interaction.

## Primary references

| Source | Relevant finding |
| --- | --- |
| [Microsoft touch gestures](https://support.microsoft.com/en-us/windows/hardware/input-devices/touch-gestures-for-windows) | Windows supports two-finger horizontal/vertical touchpad scrolling and pinch/stretch zoom. Some gestures require Precision Touchpads. This is not a Mac-only convention. |
| [AutoCAD for Mac pan/zoom](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-MAC-Core/files/GUID-52AD9858-B299-45CD-ADBE-ECAF6E69E711.htm) | Two-finger swipe pans in the movement direction; pinch/spread zooms. |
| [AutoCAD web pan/zoom](https://help.autodesk.com/cloudhelp/ENU/AutoCAD-Web-Help/files/Drafting-and-Creating/AutoCAD_Web_Help_Drafting_and_Creating_Pan_and_Zoom_html.html) | Trackpad swiping pans; Ctrl/Command plus swiping zooms. Mouse wheel zoom and middle-button pan remain available. |
| [Figma navigation](https://help.figma.com/hc/en-us/articles/15297425105303-Explore-design-files) and [zoom](https://help.figma.com/hc/en-us/articles/360041065034-Adjust-your-zoom-and-view-options) | Two fingers pan freely; pinch zoom is documented on both Mac and Windows trackpads. |
| [Apple predominant-axis scrolling](https://developer.apple.com/documentation/appkit/nsscrollview/usespredominantaxisscrolling) and [directional lock](https://developer.apple.com/documentation/uikit/uiscrollview/isdirectionallockenabled) | Recognizing predominant direction and retaining an interaction is an established native pattern. A drawing canvas may instead support free two-dimensional panning. These APIs do not specify our pan-versus-zoom mapping or a universal 15° threshold. |
| [W3C wheel event specification](https://w3c.github.io/uievents/split/wheel-events.html) and [device ambiguity discussion](https://lists.w3.org/Archives/Public/public-webapps-github/2022Nov/0811.html) | Wheel events cover multiple physical inputs and expose deltas/modifiers, not a reliable physical mouse/trackpad identifier. Diagonal deltas can arrive together or as separate axis events. |
| [MDN ctrlKey](https://developer.mozilla.org/en-US/docs/Web/API/MouseEvent/ctrlKey) | Trackpad pinch can be represented as simulated wheel input with Ctrl set. That identifies a zoom action, not the hardware for ordinary scrolling. |
| [Miro input navigation](https://help.miro.com/hc/en-us/articles/360017731053-Using-Miro-with-a-mouse-trackpad-or-touchscreen) | Miro uses trackpad pan/pinch and mouse wheel zoom, with auto switching plus explicit Mouse/Trackpad overrides. It specifically directs Magic Mouse users to Mouse mode. |
| [tldraw camera](https://tldraw.dev/sdk-features/camera) and [preferences](https://tldraw.dev/sdk-features/user-preferences) | A user input preference can choose trackpad pan versus mouse zoom and persist locally. |
| [Qt QWheelEvent](https://doc.qt.io/qt-6/qwheelevent.html) | Native adapters can receive richer device/delta/phase information, but platform support varies. Do not assume the selected desktop host passes this information to React automatically. |

## Recommended interaction contract

- Trackpad: two-finger movement pans freely in both axes; pinch zooms at the cursor.
- Mouse: wheel zooms at the cursor; middle drag or Space-drag pans.
- Magic Mouse: retain surface-scroll zoom and Space-drag/Shift-scroll pan; do not
  classify it as a trackpad merely because its events are precise or smooth.
- All devices: right-drag orbits, stationary right-click opens context on release;
  existing explicit navigation tools and modifier fallbacks remain available.

Apply the contract by input behavior, not by checking whether the OS is macOS
or Windows. Pinch/zoom handling must consume the viewport gesture so it does not
also change browser page zoom. Older drivers without usable pinch retain explicit
zoom buttons and modifier-wheel alternatives.

For the browser prototype, recommend one remembered Mouse/Trackpad input preference
in Controls as a reliable override. Automatic detection is only a convenience;
wheel magnitude, integer/fractional values and pixel-versus-line units are not
universal hardware identifiers. An explicit choice must win and must not silently
change midway through a gesture. Native integration should use actual device
information where it is available and verified, retaining an override when it
is ambiguous. This is an input preference within the single workbench design,
not a second UI layout or quality preset.

Free trackpad panning removes the need for an angular pan/zoom boundary. If the
legacy hybrid remains as a fallback, use a small initial movement sample and
retain one action through a scroll burst, including momentum, rather than
reclassifying each packet. ±15° is a proposed starting tolerance, not an industry
standard. Browser gesture-end detection needs an inactivity heuristic because
finger-up/momentum phases are not exposed consistently by WheelEvent.

## Verification before adoption

Exercise vertical/horizontal/diagonal two-finger pan, pinch, momentum, new gestures
in quick succession, wheel/Shift-wheel, Magic Mouse, and device changes. Cover
Model, CAD preview, 3D Results, orthographic/perspective and detached viewports.
Physical Mac/Windows input testing is required for feel and driver behavior;
synthetic browser event checks cannot establish that evidence. Preserve geometry,
selection and project inputs while navigating.

The initial research did not change runtime behavior. The accepted disposition
below records the user’s subsequent choice and supersedes the browser-preference
proposal above.

## Accepted disposition — 2026-11-30

The user accepted documenting the production device-appropriate controls and
explicitly requested only trackpad controls in the browser demo. Decision 0020
therefore adopts free two-finger panning in every direction and pinch zoom for
that review artifact, with Ctrl/Command-wheel zoom and existing explicit tools.
No browser Mouse/Trackpad preference, Auto detector or angle classifier is added.
Ordinary wheel input also pans in this demo; production mouse/Magic Mouse zoom
behavior and verified native device handling remain separate planned work.

See [Decision 0020](../decisions/0020-device-navigation-and-trackpad-demo.md) for
the accepted contract. The prototype verification manifest records implementation
and actual checks; the source comparisons above remain research evidence.
