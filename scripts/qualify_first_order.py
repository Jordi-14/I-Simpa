#!/usr/bin/env python3
"""Serial first-order native study and independent free software comparisons."""

from pathlib import Path
import copy, hashlib, json, math, sys, time, uuid
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/workbench"), str(ROOT / "tests/workbench")]
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.desktop import DesktopFiles
from isimpa_workbench.native_analysis import query, inspect
from isimpa_workbench.early_kernel import calculate
from test_native_studies import call, definition
from test_coherent_direct import processing

OUT = ROOT / "build/first-order-20261216"
OUT.mkdir(exist_ok=True)
proof = {"checks": [], "runs": []}
s = NativeService(
    OUT / ("study-session-" + str(uuid.uuid4())),
    ROOT / "build/legacy/src/spps/spps",
    resume=True,
)


def check(name, condition):
    assert condition, name
    proof["checks"].append(name)
    print("PASS", name, flush=True)


def apply(p, action, **kw):
    return call(s, "workspace.apply", dict(action=action, **kw), p["context"])


def run(p):
    t = time.monotonic()
    j = call(s, "workspace.run", {"method": "coherent_early"}, p["context"])
    deadline = time.time() + 180
    while time.time() < deadline:
        j = call(s, "job.get", {"jobId": j["jobId"]})
        if j["state"] in ("failed", "succeeded", "cancelled"):
            break
        time.sleep(0.05)
    assert j["state"] == "succeeded", j["message"]
    directory = s.jobs[j["jobId"]]["directory"]
    ds = call(s, "result.list", {"runId": j["runId"]}, p["context"])
    proof["runs"].append(
        dict(
            runId=j["runId"],
            scenarioName=j["capture"]["scenarioName"],
            seconds=time.monotonic() - t,
            directory=str(directory),
            datasets=len(ds),
        )
    )
    return j, ds


try:
    p = call(
        s,
        "project.new",
        dict(
            name="First-order reflection study", geometry="box", dimensionsM=[12, 10, 4]
        ),
    )
    for kind, objects in [
        ("source", [dict(name="S1", positionM=[3, 2, 1.5])]),
        ("point_receiver", [dict(name="Centre listener", positionM=[7, 6, 1.2])]),
        (
            "surface_receiver",
            [
                dict(
                    name="Audience",
                    group="Stalls",
                    polygonM=[[1, 3, 1.2], [11, 3, 1.2], [11, 9, 1.2], [1, 9, 1.2]],
                    spacingM=0.75,
                )
            ],
        ),
    ]:
        p = call(s, "entity.create", dict(kind=kind, objects=objects), p["context"])
    eid = next(
        e["ref"]["entityId"] for e in p["entities"] if e["ref"]["kind"] == "source"
    )
    p = apply(
        p,
        "source-processing",
        ids=[eid],
        text=json.dumps(
            {
                "sources": [
                    {
                        "id": eid,
                        "processing": processing("main-input", signalName="Main input"),
                    }
                ]
            }
        ),
    )
    p = apply(
        p,
        "direct-settings",
        text=json.dumps(
            dict(
                frequenciesHz=[125, 250, 500, 1000, 2000, 4000, 8000],
                airAbsorption=False,
                occlusion=True,
            )
        ),
    )
    p = apply(
        p,
        "early-settings",
        text=json.dumps(
            dict(
                boundaryModel="rigid",
                assumptionConfirmed=True,
                maxPathMs=250.0,
                responses=[],
            )
        ),
    )
    # The same frozen map point also gets an individual point receiver.
    from isimpa_workbench.early_geometry import input_data

    data = input_data(s.documents[p["context"]["documentId"]], p["calculationScope"])
    m = next(r for r in data["receivers"] if r["kind"] == "surface_samples")
    point = data["positionsM"][m["start"]]
    p = call(
        s,
        "entity.create",
        dict(
            kind="point_receiver",
            objects=[dict(name="Map point control", positionM=point)],
        ),
        p["context"],
    )
    a, ads = run(p)
    base = p
    ad = next(
        d
        for d in ads
        if d["kind"] == "saved_paths" and d["receiverLabel"] == "Centre listener"
    )
    check("Rigid box stores direct and six first-order paths", ad["pathCount"] == 7)
    raw = np.load(s.jobs[a["jobId"]]["directory"] / "direct-results.npz")
    data = json.loads(
        (s.jobs[a["jobId"]]["directory"] / "direct-input.json").read_text()
    )
    m = next(r for r in data["receivers"] if r["kind"] == "surface_samples")
    control = next(r for r in data["receivers"] if r["name"] == "Map point control")
    check(
        "Map/point component agreement",
        all(
            np.allclose(
                raw[c + "_total_pa2"][m["start"]],
                raw[c + "_total_pa2"][control["start"]],
                rtol=1e-12,
            )
            for c in ("direct", "reflected", "early")
        ),
    )
    p = call(
        s,
        "scenario.duplicate",
        {"name": "Material absorption assumption"},
        p["context"],
    )
    wall = next(
        e
        for e in p["entities"]
        if e["ref"]["kind"] == "surface" and "wall" in e["label"].lower()
    )
    native_mid = next(
        v["value"] for v in wall["properties"] if v["spec"]["key"] == "idmat"
    )
    doc = s.documents[p["context"]["documentId"]]
    mat = next(
        m
        for m in doc.materials()
        if m.native_key == str(native_mid) or m.ref.entity_id == str(native_mid)
    )
    mref = next(
        e["ref"] for e in p["entities"] if e["ref"]["entityId"] == mat.ref.entity_id
    )
    p = call(
        s,
        "material.clone",
        dict(material=mref, name="75 percent absorption"),
        p["context"],
    )
    newmat = p["selection"][0]
    me = next(e for e in p["entities"] if e["ref"]["entityId"] == newmat["entityId"])
    changes = [
        dict(key=v["spec"]["key"], value=0.75)
        for v in me["properties"]
        if v["spec"]["key"].endswith(".absorb")
    ]
    p = call(s, "entity.update", dict(entity=newmat, changes=changes), p["context"])
    wallref = next(
        e["ref"]
        for e in p["entities"]
        if e["ref"]["entityId"] == wall["ref"]["entityId"]
    )
    p = call(
        s,
        "material.assign",
        dict(surfaces=[wallref], material=newmat, side="front"),
        p["context"],
    )
    p = apply(
        p,
        "early-settings",
        text=json.dumps(
            dict(
                boundaryModel="absorption-zero-phase",
                assumptionConfirmed=True,
                maxPathMs=250.0,
                responses=[],
            )
        ),
    )
    b, bds = run(p)
    first = json.loads(
        (s.jobs[a["jobId"]]["directory"] / "early-paths.json").read_text()
    )
    second = json.loads(
        (s.jobs[b["jobId"]]["directory"] / "early-paths.json").read_text()
    )
    old = next(
        v
        for v in first["paths"]
        if wallref["entityId"] in v["surfaceIds"]
        and v["receiverName"] == "Centre listener"
    )
    new = next(
        v
        for v in second["paths"]
        if wallref["entityId"] in v["surfaceIds"]
        and v["receiverName"] == "Centre listener"
    )
    check(
        "75% absorption gives half reflection pressure on that wall",
        np.allclose(
            np.array(new["realPa"]) + 1j * np.array(new["imaginaryPa"]),
            0.5 * (np.array(old["realPa"]) + 1j * np.array(old["imaginaryPa"])),
            rtol=1e-10,
            atol=1e-12,
        ),
    )
    spec = {
        **definition(a["runId"], b["runId"]),
        "quantityId": "early.early.total.pa2",
        "name": "Rigid vs assigned materials",
    }
    cmp = query(s, spec, p["context"]["documentId"])
    check("Captured component comparisons are available", cmp["differenceAvailable"])
    p = call(s, "comparison.save", {"definition": spec}, p["context"])
    pd = next(
        d
        for d in bds
        if d["kind"] == "saved_paths" and d["receiverLabel"] == "Centre listener"
    )
    bundle = s.datasets[pd["datasetId"]]["bundle"]
    path = next(x for x in bundle["paths"] if x["order"] == 1 and x["receiverId"] == pd["receiverId"])
    view = dict(
        datasetId=pd["datasetId"],
        name="Centre listener · material reflections",
        sourceId=eid,
        hiddenSurfaceIds=[],
        hiddenGroups=[],
        selectedPathId=path["id"],
        haas=False,
        relative=True,
        fromMs=0.0,
        toMs=100.0,
        minDb=-60.0,
        maxDb=15.0,
    )
    p = apply(p, "early-view", text=json.dumps(view))
    p = call(
        s,
        "report.save",
        {
            "definition": dict(
                id=str(uuid.uuid4()),
                name="First-order component comparison",
                comparison=spec,
                includeInputs=True,
                includeValues=False,
                notes="Ideal point source. Assigned absorption interpreted as opaque specular reflection magnitude with zero phase assumed. No statistical/SPPS tail.",
                htmlSha256=None,
            )
        },
        p["context"],
    )
    asset = call(
        s, "report.export", {"definition": p["study"]["reports"][-1]}, p["context"]
    )
    (OUT / "component-comparison.html").write_bytes(
        s.assets[asset["assetId"]].read_bytes()
    )
    destination = OUT / "First-order reflection study.isimpa"
    DesktopFiles(s).save(destination, p["context"])
    opened = DesktopFiles(s).open(destination)
    check(
        "Paths, boundary assumptions, inspection and comparisons reopen",
        opened["earlyView"] == view
        and opened["preferredResultDatasetId"] == pd["datasetId"]
        and len(opened["study"]["scenarios"]) == 2,
    )
    # Independent reference receives exactly the native case inputs and arrays.
    exports = []
    for job in [a, b]:
        directory = s.jobs[job["jobId"]]["directory"]
        target = OUT / ("reference-" + job["jobId"])
        target.mkdir(exist_ok=True)
        for name in ("direct-input.json", "direct-results.npz", "early-paths.json"):
            (target / name).write_bytes((directory / name).read_bytes())
        exports.append(dict(name=job["capture"]["scenarioName"], directory=str(target)))
    proof.update(
        passed=True,
        study=str(destination),
        referenceCases=exports,
        sourceId=eid,
        receiverId=pd["receiverId"],
        pathsDatasetId=pd["datasetId"],
        selectedPathId=path["id"],
    )
except BaseException as e:
    proof.update(passed=False, error=str(e))
    raise
finally:
    s.close()
    (OUT / "qualification.json").write_text(json.dumps(proof, indent=2))
