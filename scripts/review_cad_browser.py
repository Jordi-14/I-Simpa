#!/usr/bin/env python3
"""Run one isolated CAD update browser demonstration and close its processes."""
from pathlib import Path
import json
import os
import signal
import re
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/cad-revision-20261217'
record = json.loads((OUT / 'baseline-proof.json').read_text())
engine = ROOT / 'build/integration-20261216/checkout/build/legacy/src/spps/spps'
mesher = engine.parent.parent / 'tetgen/tetgen'
tag = uuid.uuid4().hex
log = OUT / ('browser-service-' + tag + '.log')
server = subprocess.Popen([sys.executable, str(ROOT / 'scripts/run_native_web.py'), '--port', '0', '--storage', str(OUT / ('browser-session-' + tag)),
                           '--engine', str(engine), '--mesher', str(mesher)], stdout=log.open('w'), stderr=subprocess.STDOUT, start_new_session=True)
chrome = None
try:
    for _ in range(300):
        match = re.search(r'http://127.0.0.1:\d+', log.read_text())
        if match:
            break
        if server.poll() is not None:
            raise RuntimeError(log.read_text())
        time.sleep(.1)
    else:
        raise TimeoutError('CAD browser service startup')
    profile = OUT / ('browser-profile-' + tag)
    chrome = subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--headless=new',
        '--remote-debugging-port=0', '--user-data-dir=' + str(profile), '--renderer-process-limit=1', '--no-first-run',
        '--disable-background-networking', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', 'about:blank'],
        stdout=(OUT / 'browser-chrome.log').open('w'), stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(300):
        if (profile / 'DevToolsActivePort').exists():
            break
        time.sleep(.1)
    else:
        raise TimeoutError('CAD Chromium startup')
    (OUT / 'browser-process.json').write_text(json.dumps({'base': match.group(), 'cdpPort': int((profile / 'DevToolsActivePort').read_text().splitlines()[0])}))
    subprocess.run(['/usr/local/bin/node', '--experimental-websocket', 'qa/cad-revision-browser.mjs', *(['--review-only'] if '--review-only' in sys.argv else [])], cwd=ROOT / 'src/workbench-web', check=True,
                   stdout=(OUT / ('browser-review-checks.log' if '--review-only' in sys.argv else 'browser-checks.log')).open('w'), stderr=subprocess.STDOUT)
finally:
    for process in (chrome, server):
        if process and process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                try:
                    process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    print('The isolated process is still exiting: ' + str(process.pid), file=sys.stderr)
