#!/usr/bin/env python3
"""Preserved original theatre, first reflections and a real surface treatment."""

from pathlib import Path
import hashlib, json, sys, time, uuid
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/workbench"), str(ROOT / "tests/workbench")]
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.desktop import DesktopFiles
from isimpa_workbench.native_analysis import query
from test_native_studies import call, definition
from test_coherent_direct import processing

OUT = ROOT / "build/first-order-20261216"
original = ROOT.parent / "Native workflow review/Native authoring/Laboratori.isimpa"
hashfile = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
proof = dict(
    original=str(original), originalSha256=hashfile(original), checks=[], runs=[]
)
s = NativeService(
    OUT / ("laboratori-session-" + str(uuid.uuid4())),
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
    deadline = time.time() + 300
    while time.time() < deadline:
        j = call(s, "job.get", {"jobId": j["jobId"]})
        if j["state"] in ("failed", "succeeded", "cancelled"):
            break
        time.sleep(0.1)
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
    files = DesktopFiles(s)
    p = files.open(original)
    original_scenario = p["context"]["scenarioId"]
    ids = {e["ref"]["entityId"] for e in p["entities"]}
    old_runs = {jid: j["dto"]["capture"]["inputHash"] for jid, j in s.jobs.items()}
    p = call(
        s, "scenario.duplicate", {"name": "First-order ideal source"}, p["context"]
    )
    source = next(e for e in p["entities"] if e["ref"]["kind"] == "source")
    p = apply(
        p,
        "source-processing",
        ids=[source["ref"]["entityId"]],
        text=json.dumps(
            {
                "sources": [
                    {
                        "id": source["ref"]["entityId"],
                        "processing": processing(
                            "theatre-input", signalName="Theatre input"
                        ),
                    }
                ]
            }
        ),
    )
    p = apply(
        p,
        "calculation-scope",
        text=json.dumps(
            dict(
                sourceIds=[source["ref"]["entityId"]],
                receiverIds=p["calculationScope"]["receiverIds"],
            )
        ),
    )
    p = apply(
        p,
        "direct-settings",
        text=json.dumps(
            dict(
                frequenciesHz=[125, 250, 500, 1000, 2000, 4000],
                airAbsorption=True,
                occlusion=True,
            )
        ),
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
    a, ads = run(p)
    pa = next(d for d in ads if d["kind"] == "saved_paths")
    bundle = s.datasets[pa["datasetId"]]["bundle"]
    candidates = [x for x in bundle["paths"] if x["order"] == 1]
    check(
        "Original theatre listeners have physical first-order arrivals",
        bool(candidates),
    )
    reflector = [
        x
        for x in candidates
        if any(
            "reflect" in (g + " " + n).lower()
            for g in x["groups"]
            for n in x["surfaceNames"]
        )
    ]
    selected = max(
        reflector or candidates,
        key=lambda v: sum(
            re * re + im * im for re, im in zip(v["realPa"], v["imaginaryPa"])
        ),
    )
    pa = next(
        d
        for d in ads
        if d["kind"] == "saved_paths" and d["receiverId"] == selected["receiverId"]
    )
    surface_id = selected["surfaceIds"][0]
    p = call(
        s, "scenario.duplicate", {"name": "First-order surface treatment"}, p["context"]
    )
    face = next(e for e in p["entities"] if e["ref"]["entityId"] == surface_id)
    mid = next(v["value"] for v in face["properties"] if v["spec"]["key"] == "idmat")
    doc = s.documents[p["context"]["documentId"]]
    mat = next(
        m
        for m in doc.materials()
        if m.native_key == str(mid) or m.ref.entity_id == str(mid)
    )
    mref = next(
        e["ref"] for e in p["entities"] if e["ref"]["entityId"] == mat.ref.entity_id
    )
    p = call(
        s,
        "material.clone",
        dict(material=mref, name="Diagnostic treated reflector"),
        p["context"],
    )
    newmat = p["selection"][0]
    me = next(e for e in p["entities"] if e["ref"]["entityId"] == newmat["entityId"])
    p = call(
        s,
        "entity.update",
        dict(
            entity=newmat,
            changes=[
                dict(key=v["spec"]["key"], value=0.95)
                for v in me["properties"]
                if v["spec"]["key"].endswith(".absorb")
            ],
        ),
        p["context"],
    )
    fref = next(e["ref"] for e in p["entities"] if e["ref"]["entityId"] == surface_id)
    p = call(
        s,
        "material.assign",
        dict(surfaces=[fref], material=newmat, side="front"),
        p["context"],
    )
    b, bds = run(p)
    reference = np.load(s.jobs[a["jobId"]]["directory"] / "direct-results.npz")
    alternate = np.load(s.jobs[b["jobId"]]["directory"] / "direct-results.npz")
    check(
        "Surface treatment leaves captured direct pressure unchanged",
        np.array_equal(
            reference["direct_pressure_real"], alternate["direct_pressure_real"]
        )
        and np.array_equal(
            reference["direct_pressure_imag"], alternate["direct_pressure_imag"]
        ),
    )
    check(
        "Surface treatment changes reflected pressure",
        not np.array_equal(
            reference["reflected_pressure_real"], alternate["reflected_pressure_real"]
        ),
    )
    spec = {
        **definition(a["runId"], b["runId"]),
        "quantityId": "early.early.total.pa2",
        "name": "Original surface vs treatment",
        "frequencySelection": {"kind": "single", "hz": 1000},
    }
    cmp = query(s, spec, p["context"]["documentId"])
    check(
        "Theatre component comparison retains actual matched samples",
        cmp["differenceAvailable"],
    )
    p = call(s, "comparison.save", {"definition": spec}, p["context"])
    pd = next(
        d
        for d in bds
        if d["kind"] == "saved_paths" and d["receiverId"] == pa["receiverId"]
    )
    newbundle = s.datasets[pd["datasetId"]]["bundle"]
    path = next(
        x
        for x in newbundle["paths"]
        if surface_id in x["surfaceIds"] and x["receiverId"] == pd["receiverId"]
    )
    view = dict(
        datasetId=pd["datasetId"],
        name="Theatre reflector treatment",
        sourceId=source["ref"]["entityId"],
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
                name="Laboratori first-order treatment",
                comparison=spec,
                includeInputs=True,
                includeValues=False,
                notes="Original geometry and source position. Explicit ideal 80 dB SPL at 1 m source. Assigned absorption interpreted as sqrt(1-alpha) opaque specular reflection magnitude with zero phase assumed. One original surface receives a separate 95% absorption diagnostic material. No full-room/SPPS or manufacturer-source accuracy claim.",
                htmlSha256=None,
            )
        },
        p["context"],
    )
    asset = call(
        s, "report.export", {"definition": p["study"]["reports"][-1]}, p["context"]
    )
    (OUT / "laboratori-component-comparison.html").write_bytes(
        s.assets[asset["assetId"]].read_bytes()
    )
    destination = OUT / "Laboratori first-order study.isimpa"
    files.save(destination, p["context"])
    opened = files.open(destination)
    check(
        "Every original object and historical run is retained",
        ids <= {e["ref"]["entityId"] for e in opened["entities"]}
        and all(
            jid in s.jobs and s.jobs[jid]["dto"]["capture"]["inputHash"] == h
            for jid, h in old_runs.items()
        ),
    )
    check("Theatre path inspection and treatment reopen", opened["earlyView"] == view)
    check(
        "Original theatre file is unchanged",
        hashfile(original) == proof["originalSha256"],
    )
    baseline = call(
        s, "scenario.activate", {"scenarioId": original_scenario}, opened["context"]
    )
    check(
        "Original scenario calibration is untouched",
        all(
            not e.get("sourceProcessing")
            for e in baseline["entities"]
            if e["ref"]["kind"] == "source"
        ),
    )
    proof.update(
        passed=True,
        study=str(destination),
        treatedSurfaceId=surface_id,
        treatedSurfaceName=face["label"],
        originalPath=selected,
        pathsDatasetId=pd["datasetId"],
        view=view,
        oldRunCount=len(old_runs),
        sourceId=source["ref"]["entityId"],
    )
except BaseException as e:
    proof.update(passed=False, error=str(e))
    raise
finally:
    s.close()
    (OUT / "laboratori-qualification.json").write_text(json.dumps(proof, indent=2))
