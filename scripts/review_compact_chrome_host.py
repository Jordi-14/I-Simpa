#!/usr/bin/env python3
"""Native compact-shell and multiwindow/multiscreen verification."""

from pathlib import Path
import json, os, plistlib, subprocess, sys, time, uuid, platform, hashlib, base64

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("ISIMPA_QA_OUT", ROOT / "build/compact-chrome-20261216"))
OUT.mkdir(parents=True,exist_ok=True)
APP = Path(os.environ.get("ISIMPA_QA_APP", ROOT / "build/desktop-compact-alpha/I-Simpa Alpha.app"))
QA = OUT / "Compact Qualification.app"
CHANNEL = OUT / "host-controls"
os.environ["ISIMPA_QA_CHANNEL"] = str(CHANNEL)
sys.path.insert(0, str(ROOT / "scripts/desktop_qualification"))
from host_driver import command, js, wait, click, text, fill, state


def select(selector, value):
    js(
        "const e=document.querySelector("
        + json.dumps(selector)
        + ");e.value="
        + json.dumps(value)
        + ';e.dispatchEvent(new Event("change",{bubbles:true}));return true'
    )


def snapshot(name):
    before = set(CHANNEL.glob("*.png"))
    command("snapshot")
    (OUT / (name + ".png")).write_bytes(
        next(iter(set(CHANNEL.glob("*.png")) - before)).read_bytes()
    )


proof = dict(
    checks=[],
    scope="Isolated AppKit/WKWebView synthetic UI smoke with the exact packaged resources; physical devices, other platforms and clean-machine acceptance remain separate.",
    package=str(APP.resolve()),
    packageManifest=json.loads((APP/'Contents/Resources/bundle-manifest.json').read_text()),
)


def mark(name):
    proof["checks"].append(name)
    print("PASS", name, flush=True)


QA.joinpath("Contents/MacOS").mkdir(parents=True, exist_ok=True)
res = QA / "Contents/Resources"
if not res.exists():
    res.symlink_to(APP / "Contents/Resources", target_is_directory=True)
info = plistlib.loads((APP / "Contents/Info.plist").read_bytes())
info.update(
    CFBundleIdentifier="org.isimpa.workbench.compact-qualification-" + uuid.uuid4().hex,
    CFBundleName="Compact Qualification",
)
(QA / "Contents/Info.plist").write_bytes(plistlib.dumps(info))
subprocess.run(
    [
        "xcrun",
        "swiftc",
        "-D",
        "DESKTOP_QA",
        "-swift-version",
        "5",
        "-target",
        platform.machine() + "-apple-macosx15.0",
        str(ROOT / "src/desktop/macos/Main.swift"),
        "-o",
        str(QA / "Contents/MacOS/I-Simpa"),
        "-framework",
        "Cocoa",
        "-framework",
        "WebKit",
    ],
    check=True,
    capture_output=True,
)
env = dict(
    os.environ,
    ISIMPA_DESKTOP_QA=str(CHANNEL),
    ISIMPA_DESKTOP_STORAGE=str(OUT / ("host-session-" + uuid.uuid4().hex)),
)
p = subprocess.Popen(
    [str(QA / "Contents/MacOS/I-Simpa")],
    env=env,
    stdout=(OUT / "host-process.log").open("w"),
    stderr=subprocess.STDOUT,
    start_new_session=True,
)


def child_js(code):
    return js(code, child=True)


def wait_child(expression, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if child_js("return " + expression):
            return
        time.sleep(0.1)
    raise TimeoutError(expression)


def shot_child(name):
    previous = set(CHANNEL.glob("*.png"))
    command("snapshot", child=True)
    (OUT / (name + ".png")).write_bytes(
        next(iter(set(CHANNEL.glob("*.png")) - previous)).read_bytes()
    )


def source_x():
    return next(
        v["value"]
        for e in state()["project"]["entities"]
        if e["ref"]["entityId"] == source_id
        for v in e["properties"]
        if v["spec"]["key"] == "position.x"
    )


def open_project_and_wait(path):
    deadline = time.monotonic() + 180
    while not command("info")["ready"]:
        if time.monotonic() >= deadline:
            raise TimeoutError("Native frontend initialization")
        time.sleep(.1)
    before = state().get("project")
    previous_id = before["context"]["documentId"] if before else None
    command("open-file", path=str(path))
    while time.monotonic() < deadline:
        current = state().get("project")
        if current and current["context"]["documentId"] != previous_id and js("return !window.__isimpaDesktopState().busy"):
            wait('document.querySelector("[data-native-ready]")?.getAttribute("data-native-ready")==="true"')
            return
        time.sleep(.1)
    raise TimeoutError("Native project open did not finish")


def open_source_window():
    click('[aria-label="Open Source editor in a separate window"]')
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if any(
            w["visible"] and w["id"] == "WorkbenchPanel-native-properties"
            for w in command("info")["windows"]
        ):
            break
        time.sleep(0.1)
    wait_child("!!document.querySelector('[aria-label=\"Native edit position.x\"]')")


try:
    wait('document.readyState==="complete"&&!!window.__isimpaDesktopState', timeout=120)
    js(
        "window.__qaErrors=[];window.addEventListener('error',e=>window.__qaErrors.push(String(e.message)));return true"
    )
    fixture = ROOT / "tests/workbench/fixtures/projects/acceptance.isimpa"
    proof["fixture"] = {"path":str(fixture.relative_to(ROOT)),"sha256":hashlib.sha256(fixture.read_bytes()).hexdigest()}
    open_project_and_wait(fixture)
    wait('document.querySelector(".native-workbench")?.dataset.nativeMenus==="ready"')
    source_id = next(entity["ref"]["entityId"] for entity in state()["project"]["entities"] if entity["ref"]["kind"] == "source")
    assert not js(
        "return !!document.querySelector('[aria-label=\"Application menu\"]')"
    )
    assert (
        js(
            'return document.querySelector(".compact-workspace-bar").getBoundingClientRect().height'
        )
        <= 43
    )
    inventory = command("menu-inventory")
    proof["menuInventory"] = inventory
    expected = json.loads((ROOT / "tests/ui/compact-menu-baseline.json").read_text())["model/single"]
    for label,ids in expected.items():
        observed = next(x for x in inventory if x["title"] == label)
        assert set(ids) <= {x["id"] for x in observed["items"]},label
    file_menu=next(x for x in inventory if x["title"]=="File")
    assert {"cad-layout","export-legacy"} <= {x["id"] for x in file_menu["items"]}
    snapshot("native-model-two-rows")
    mark(
        "Native menu parity is complete; the duplicated menu row and browser fallback disappear after handshake"
    )
    command("native-menu", action="help")
    wait(
        "!!document.querySelector('dialog[aria-label=\"Controls and shortcuts\"][open]')"
    )
    click('[aria-label="Close Controls and shortcuts"]')
    mark("Native View/Help routes open the shared keyboard-accessible controls dialog")
    click('[data-native-entity="' + source_id + '"]')
    wait("!!document.querySelector('[aria-label=\"Native edit position.x\"]')")
    original = source_x()
    open_source_window()
    info = command("info")
    proof["screens"] = info["screens"]
    panel = next(
        w for w in info["windows"] if w["id"] == "WorkbenchPanel-native-properties"
    )
    assert "Source editor" in panel["title"]
    proof["initialPanel"] = panel
    command("activate", child=True)
    child_js(
        "const e=document.querySelector('[aria-label=\"Native edit position.x\"]');e.focus();e.select();return true"
    )
    command("type-text", text=str(original + 0.125))
    wait_child(
        "Number(document.querySelector('[aria-label=\"Native edit position.x\"]').value)==="
        + str(original + 0.125)
    )
    command("native-menu", action="undo")
    wait_child(
        "Number(document.querySelector('[aria-label=\"Native edit position.x\"]').value)==="
        + str(original)
    )
    assert source_x() == original
    mark(
        "Native Undo targets text editing in the detached source window without changing the model"
    )
    child_js(
        'const e=document.querySelector(\'[aria-label="Native edit position.x"]\');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(e,'
        + str(original + 0.25)
        + ');e.dispatchEvent(new Event("input",{bubbles:true}));return true'
    )
    shot_child("native-detached-source")
    command("close-child")
    wait("!!document.querySelector('[aria-label=\"Native edit position.x\"]')")
    assert (
        float(
            js(
                "return document.querySelector('[aria-label=\"Native edit position.x\"]').value"
            )
        )
        == original + 0.25
    )
    text(".native-properties .native-editor-actions button", "Discard")
    mark("Closing a native panel redocks its unapplied source draft safely")
    open_source_window()
    for index, screen in enumerate(info["screens"]):
        command("move-to-screen", screen=index, child=True)
        time.sleep(0.3)
        current = next(
            w
            for w in command("info")["windows"]
            if w["id"] == "WorkbenchPanel-native-properties"
        )
        assert current["screen"] == screen["name"]
        proof.setdefault("screenMoves", []).append(current)
    mark(
        "Detached source window moves correctly across every currently connected screen"
    )
    # Activate after moving a background app window, as a user's click does.
    command("activate", child=True)
    # Dialogs invoked from the native menu belong to the focused panel window.
    command("native-menu", action="help")
    wait_child(
        "!!document.querySelector('dialog[aria-label=\"Controls and shortcuts\"][open]')"
    )
    command("close-child")
    wait(
        "!!document.querySelector('dialog[aria-label=\"Controls and shortcuts\"][open]')"
    )
    click('[aria-label="Close Controls and shortcuts"]')
    open_source_window()
    mark("Native menu dialogs open in the focused secondary window")
    mark(
        "An open secondary-window dialog recovers to the main window when its panel closes"
    )
    command("activate")
    click('[aria-label="Open 3D model in a separate window"]')
    wait_child("!!document.querySelector('canvas[data-isimpa-navigation=\"true\"]')")
    wait_child(
        'document.querySelector("[data-native-ready]")?.getAttribute("data-native-ready")==="true"'
    )
    # Match the user's click before awaiting child-owned animation frames.
    command("activate", child=True)
    child_js(
        'Array.from(document.querySelectorAll("button")).find(e=>e.textContent.trim()==="Display").click();return true'
    )
    wait_child('!!document.querySelector(".viewport-display-options")')
    shot_child("native-detached-viewport")
    child_js(
        'document.querySelector(".context-menu").dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}));return true'
    )
    mark(
        "Detached 3D viewport retains its own view toolbar, local display menu and rendered geometry"
    )
    # Establish a distinct, rendered baseline rather than assuming a restored
    # camera is not already Top. Two child-owned frames flush the camera change.
    child_js("""const e=document.querySelector('[aria-label="Model view"]');e.value="front";e.dispatchEvent(new Event("change",{bubbles:true}));await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return true""")
    previous_image = child_js(
        'return document.querySelector("canvas[data-isimpa-navigation]").toDataURL()'
    )
    # WKWebView.takeSnapshot omits accelerated canvas layers on some macOS
    # versions. Retain the actual GPU frame separately rather than presenting
    # an empty compositor snapshot as proof of the model's appearance.
    (OUT / 'native-detached-frame-front.png').write_bytes(base64.b64decode(previous_image.split(',',1)[1]))
    proof['detachedViewportLayout'] = child_js('''const t=document.querySelector('.viewport-toolbar').getBoundingClientRect(),c=document.querySelector('canvas[data-isimpa-navigation]').getBoundingClientRect();return {toolbarHeight:t.height,toolbarBottom:t.bottom,canvasTop:c.top,canvasWidth:c.width,canvasHeight:c.height}''')
    assert proof['detachedViewportLayout']['toolbarHeight'] < 100,'Detached toolbar is stretching into the model area'
    assert abs(proof['detachedViewportLayout']['canvasTop']-proof['detachedViewportLayout']['toolbarBottom']) < 2,'Blank gap between detached toolbar and canvas'
    proof["detachedRenderBeforeMinimize"] = child_js('return {visibility:document.visibilityState,caption:document.querySelector(".cube-caption")?.textContent,width:document.querySelector("canvas[data-isimpa-navigation]").width,height:document.querySelector("canvas[data-isimpa-navigation]").height}')
    command("minimize-main")
    time.sleep(0.3)
    assert command("info")["mainMiniaturized"]
    # Native focus represents the user's click in the detached window. WebKit
    # can mark an unfocused/occluded page hidden after minimizing the key window.
    command("activate", child=True)
    wait_child('document.visibilityState === "visible"', timeout=30)
    child_js(
        """const e=document.querySelector('[aria-label="Model view"]');e.value="top";e.dispatchEvent(new Event("change",{bubbles:true}));return true"""
    )
    deadline = time.monotonic() + 15
    while (
        time.monotonic() < deadline
        and child_js(
            'return document.querySelector("canvas[data-isimpa-navigation]").toDataURL()'
        )
        == previous_image
    ):
        time.sleep(0.2)
    proof["detachedRenderAfterMinimize"] = child_js('return {visibility:document.visibilityState,caption:document.querySelector(".cube-caption")?.textContent,width:document.querySelector("canvas[data-isimpa-navigation]").width,height:document.querySelector("canvas[data-isimpa-navigation]").height}')
    assert (
        child_js(
            'return document.querySelector("canvas[data-isimpa-navigation]").toDataURL()'
        )
        != previous_image
    ), "Detached viewport did not render Front → Top while the main window was minimized"
    frame=child_js('return document.querySelector("canvas[data-isimpa-navigation]").toDataURL()')
    (OUT / 'native-detached-frame-top.png').write_bytes(base64.b64decode(frame.split(',',1)[1]))
    command("restore-main")
    mark("Detached 3D rendering continues while the main window is minimized")

    assert command("recover-all-windows")
    proof["recoveredWindows"] = command("info")["windows"]
    mark(
        "Main and detached windows recover reachable title bars after simulated screen loss"
    )
    command("close-child")
    wait("!!document.querySelector('[data-panel=\"viewport\"] canvas')")
    # Keep one named detached panel open across a clean shutdown/restart.
    command("activate")
    command("native-menu", action="save-as")
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if any(
            w["title"] == "Save" and w["visible"] for w in command("info")["windows"]
        ):
            break
        time.sleep(0.1)
    destination = OUT / "Compact native accepted.isimpa"
    command("panel-save", path=str(destination))
    wait(
        "!window.__isimpaDesktopState().busy&&!window.__isimpaDesktopState().dirty",
        timeout=180,
    )
    assert destination.is_file()
    before = [
        w
        for w in command("info")["windows"]
        if w["visible"] and w["id"] == "WorkbenchPanel-native-properties"
    ]
    assert before
    command("close", replies=[1])
    p.wait(timeout=30)
    assert p.returncode == 0
    p = subprocess.Popen(
        [str(QA / "Contents/MacOS/I-Simpa")],
        env=env,
        stdout=(OUT / "host-restart.log").open("w"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    wait('document.readyState==="complete"&&!!window.__isimpaDesktopState', timeout=120)
    open_project_and_wait(destination)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        after = [
            w
            for w in command("info")["windows"]
            if w["visible"] and w["id"] == "WorkbenchPanel-native-properties"
        ]
        if after:
            break
        time.sleep(0.1)
    assert after, "Detached panel did not restore"
    proof["restoredPanel"] = after[0]
    proof["savedPanel"] = before[0]
    assert after[0]["frame"] == before[0]["frame"]
    mark("Named detached panel and its native frame restore after app restart")
    wait("!window.__isimpaDesktopState().busy&&window.__isimpaDesktopState().drafts===0",timeout=180)
    command("close", replies=[1])
    p.wait(timeout=30)
    assert p.returncode == 0
    mark("Multiwindow native app closes cleanly after native Save As and reopen")
    proof["passed"] = True
except BaseException as e:
    try:
        proof["browserErrors"] = js("return window.__qaErrors||[]")
        proof["failureWindows"] = command("info")
        proof["failureState"] = js("return window.__isimpaDesktopState?.()")
        proof["alerts"] = command("alerts")
        print(json.dumps({key:proof[key] for key in ("failureState","alerts")}),flush=True)
    except Exception:
        pass
    proof.update(passed=False, error=str(e))
    raise
finally:
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=10)
    (OUT / "native-host-checks.json").write_text(json.dumps(proof, indent=2))
