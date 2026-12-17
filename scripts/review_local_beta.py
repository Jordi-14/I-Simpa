#!/usr/bin/env python3
"""Isolated real-frontend model/keyboard review, retaining screenshots locally."""

from pathlib import Path
import json, os, re, signal, subprocess, sys, time, uuid, hashlib

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/workbench"), str(ROOT / "tests/workbench")]
from isimpa_workbench.authoring import new_project, install_geometry, create_entities
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.native_surface_state import set_enabled
from test_air_regions import box

OUT = Path(
    os.environ.get("ISIMPA_QA_OUT", ROOT / "build/dependable-beta-review")
).resolve()
OUT.mkdir(parents=True, exist_ok=True)
doc = new_project(OUT / "fixtures", "Beta review room")
install_geometry(
    doc, box([10, 8, 3], [0, 0, 0], "Room") + box([2, 2, 0.2], [4, 3, 2], "Reflector")
)
create_entities(doc, "source", [{"name": "Review source", "positionM": [2, 2, 1.5]}])
create_entities(
    doc, "point_receiver", [{"name": "Review listener", "positionM": [8, 6, 1.2]}]
)
valid = OUT / "Review room.isimpa"
doc.save_copy(valid)
wall = next(e for e in doc.entities() if e.label == "Room 2")
set_enabled(doc, [wall.ref.entity_id], False, True)
doc.save_copy(OUT / "Open room.isimpa")
doc = ProjectDocument.open(valid)
create_entities(doc, "source", [{"name": "Outside source", "positionM": [20, 2, 1.5]}])
doc.save_copy(OUT / "Outside source.isimpa")
if '--markers' in sys.argv:
    from isimpa_workbench.native_edit import update_entity
    doc=new_project(OUT/'fixtures','Marker orientation room',[12,9,4])
    for kind,objects,vectors,colour in [
        ('source',[{'name':'S1 · East','positionM':[3,3,1.5],'azimuthDeg':-90},{'name':'S2 · Tilted','positionM':[8,3,1.5],'elevationDeg':31}],[[1,0,0],[0,1,.6]],[188,122,44]),
        ('point_receiver',[{'name':'R1 · West','positionM':[3,6,1.2]},{'name':'R2 · Tilted','positionM':[8,6,1.2]}],[[-1,0,0],[0,-1,.3]],[40,138,114])]:
        ids=create_entities(doc,kind,objects)
        for eid,direction in zip(ids,vectors):
            entity=doc.entity(eid)
            if kind=='point_receiver':
                values={'direction_dot.'+axis:float(entity.properties['position.'+axis].value)+direction[i] for i,axis in enumerate('xyz')}
                update_entity(doc,entity.ref,values)
    doc.save_copy(OUT/'Marker room.isimpa')
log = OUT / "service.log"
server = subprocess.Popen(
    [
        sys.executable,
        "-u",
        str(ROOT / "scripts/run_native_web.py"),
        "--port",
        "0",
        "--storage",
        str(OUT / ("session-" + uuid.uuid4().hex)),
    ],
    cwd=ROOT,
    stdout=log.open("w"),
    stderr=subprocess.STDOUT,
    start_new_session=True,
)
chrome = None
try:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        match = re.search(r"http://127.0.0.1:\d+", log.read_text())
        if match:
            break
        if server.poll() is not None:
            raise RuntimeError(log.read_text())
        time.sleep(0.1)
    else:
        raise TimeoutError("Review service startup")
    profile = OUT / ("profile-" + uuid.uuid4().hex)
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
        stdout=(OUT / "chrome.log").open("w"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if (profile / "DevToolsActivePort").exists():
            break
        time.sleep(0.1)
    else:
        raise TimeoutError("Owned browser startup")
    (OUT / "process.json").write_text(
        json.dumps(
            {
                "base": match.group(),
                "sourceCommit": subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                "frontendSha256": hashlib.sha256((ROOT/'src/workbench-web/dist/index.html').read_bytes()).hexdigest(),
                "cdpPort": int(
                    (profile / "DevToolsActivePort").read_text().splitlines()[0]
                ),
            }
        )
    )
    subprocess.run(
        [
            "node",
            "--experimental-websocket",
            "qa/actor-marker-browser.mjs" if '--markers' in sys.argv else "qa/dependable-beta-browser.mjs",
            *(["--theatre"] if "--theatre" in sys.argv else []),
        ],
        cwd=ROOT / "src/workbench-web",
        check=True,
        stdout=(OUT / "checks.log").open("w"),
        stderr=subprocess.STDOUT,
        timeout=600,
    )
finally:
    for process in (chrome, server):
        if process and process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=10)
