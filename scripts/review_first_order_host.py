#!/usr/bin/env python3
"""Isolated WKWebView reflection smoke; test channel is absent from shipping app."""

from pathlib import Path
import json, os, plistlib, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/first-order-20261216"
APP = ROOT / "build/desktop-first-order-alpha/I-Simpa Alpha.app"
QA = OUT / "First-order Qualification.app"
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
    CFBundleIdentifier="org.isimpa.workbench.firstorder-qualification",
    CFBundleName="First-order Qualification",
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
        "x86_64-apple-macosx15.0",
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
    ISIMPA_DESKTOP_STORAGE=str(OUT / "host-session"),
)
p = subprocess.Popen(
    [str(QA / "Contents/MacOS/I-Simpa")],
    env=env,
    stdout=(OUT / "host-process.log").open("w"),
    stderr=subprocess.STDOUT,
    start_new_session=True,
)
try:
    wait('document.readyState==="complete"&&!!window.__isimpaDesktopState', timeout=120)
    q = json.loads((OUT / "qualification.json").read_text())
    command("open-file", path=q["study"])
    wait(
        '!window.__isimpaDesktopState().busy&&document.querySelector("[data-native-ready]")?.getAttribute("data-native-ready")==="true"',
        timeout=180,
    )
    mark("Native File Open reaches the shared Model workspace")
    click('[data-native-workspace="results"]')
    wait('!!document.querySelector("[aria-label=\\"Captured reflection viewer\\"]")')
    wait(
        'document.querySelector("[aria-label=\\"Selected native reflection\\"]")?.value!==""'
    )
    wait(
        'document.querySelector(".native-early-scene [data-native-ready]")?.getAttribute("data-native-ready")==="true"'
    )
    snapshot("ui-native-reflection-viewer")
    mark("WKWebView restores the captured reflection path and physical 3D route")
    click('[aria-label="Show native Haas diagram"]')
    fill('[aria-label="Minimum · dB"]', -75)
    fill('[aria-label="Maximum · dB"]', 20)
    select('[aria-label="Native result band"]', "250")
    assert (
        js('return document.querySelector("[aria-label=\\"Minimum · dB\\"]").value')
        == "-75"
    )
    mark("Native Haas and frequency changes preserve manual graph limits")
    text(".native-early-paths button", "Save reflection inspection")
    wait("!window.__isimpaDesktopState().busy")
    deadline = time.monotonic() + 30
    while (
        time.monotonic() < deadline and state()["project"]["earlyView"]["minDb"] != -75
    ):
        time.sleep(0.1)
    assert state()["project"]["earlyView"]["minDb"] == -75
    destination = OUT / "Native first-order accepted.isimpa"
    command("menu", action="saveas")
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if any(
            w["title"] == "Save" and w["visible"] for w in command("info")["windows"]
        ):
            break
        time.sleep(0.1)
    command("panel-save", path=str(destination))
    wait(
        "!window.__isimpaDesktopState().busy&&!window.__isimpaDesktopState().dirty",
        timeout=180,
    )
    assert destination.is_file()
    previous = state()["project"]["context"]["documentId"]
    command("open-file", path=str(destination))
    deadline = time.monotonic() + 60
    while (
        time.monotonic() < deadline
        and state()["project"]["context"]["documentId"] == previous
    ):
        time.sleep(0.1)
    assert state()["project"]["context"]["documentId"] != previous
    wait("!window.__isimpaDesktopState().busy", timeout=180)
    restored = state()["project"]["earlyView"]
    assert (
        restored["minDb"] == -75 and restored["frequencyHz"] == 250 and restored["haas"]
    )
    mark("Native Save As and reopen retain reflection inspection and frozen results")
    click('[data-native-workspace="results"]')
    wait('!!document.querySelector("[aria-label=\\"Captured reflection viewer\\"]")')
    snapshot("ui-native-reopened-reflection")
    proof["processes"] = command("info")
    proof["savedStudy"] = str(destination)
    command("close", replies=[1])
    p.wait(timeout=30)
    assert p.returncode == 0
    mark("Isolated native host closes cleanly")
    proof["passed"] = True
except BaseException as e:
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
