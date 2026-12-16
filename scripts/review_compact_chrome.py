#!/usr/bin/env python3
"""Isolated compact-shell browser and packaged-runtime review."""

from pathlib import Path
import json, os, re, subprocess, sys, time, uuid

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/compact-chrome-20261216"
OUT.mkdir(parents=True,exist_ok=True)
packaged = "--packaged" in sys.argv
res = ROOT / "build/desktop-compact-alpha/I-Simpa Alpha.app/Contents/Resources"
env = dict(os.environ)
env.pop("ISIMPA_DESKTOP_TOKEN", None)
if packaged:
    env.update(
        PYTHONHOME=str(res / "runtime/Python.framework/Versions/3.14"),
        PYTHONPATH=str(res / "service") + ":" + str(res / "python-deps"),
        PYTHONNOUSERSITE="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    command = [
        str(res / "runtime/Python.framework/Versions/3.14/bin/python3.14"),
        str(res / "run_server.py"),
        "--engine",
        str(res / "engines/spps/spps"),
        "--mesher",
        str(res / "engines/tetgen/tetgen"),
        "--frontend",
        str(res / "frontend/index.html"),
    ]
else:
    command = [sys.executable, "-B", str(ROOT / "scripts/run_native_web.py")]
tag = str(uuid.uuid4())
log = OUT / ("browser-server-" + tag + ".log")
profile = OUT / ("chrome-" + tag)
server = subprocess.Popen(
    [*command, "--port", "0", "--storage", str(OUT / ("browser-session-" + tag))],
    env=env,
    stdout=log.open("w"),
    stderr=subprocess.STDOUT,
)
chrome = None
try:
    for _ in range(300):
        match = re.search(r"(http://127.0.0.1:\d+)", log.read_text())
        if match:
            break
        if server.poll() is not None:
            raise RuntimeError("UI service stopped: " + log.read_text())
        time.sleep(0.1)
    else:
        raise RuntimeError("UI service startup timeout")
    chrome = subprocess.Popen(
        [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "--headless=new",
            "--remote-debugging-port=0",
            "--user-data-dir=" + str(profile),
            "--renderer-process-limit=1",
            "--no-first-run",
            "--disable-background-networking",
            "--enable-unsafe-swiftshader",
            "--use-angle=swiftshader",
            "about:blank",
        ],
        stdout=(OUT / "browser-chrome.log").open("w"),
        stderr=subprocess.STDOUT,
    )
    for _ in range(300):
        if (profile / "DevToolsActivePort").exists():
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("Isolated Chromium startup timeout")
    record = {
        "base": match.group(1),
        "cdpPort": int((profile / "DevToolsActivePort").read_text().splitlines()[0]),
        "packaged": packaged,
    }
    (OUT / "browser-process.json").write_text(json.dumps(record))
    with (OUT / "browser-checks.log").open("w") as stream:
        subprocess.run(
            [
                "/usr/local/bin/node",
                "--experimental-websocket",
                "qa/compact-chrome-browser.mjs",
                *(["--lab-only"] if "--lab-only" in sys.argv else []),
            ],
            cwd=ROOT / "src/workbench-web",
            stdout=stream,
            stderr=subprocess.STDOUT,
            check=True,
        )
    print("Compact chrome UI walkthrough passed; packaged=" + str(packaged), flush=True)
finally:
    for p in (chrome, server):
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=10)
