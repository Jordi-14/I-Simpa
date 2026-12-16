#!/usr/bin/env python3
"""Serial real-job ideal-pair demonstration and captured-result acceptance."""

from pathlib import Path
import hashlib, json, math, sys, time, uuid
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/workbench"), str(ROOT / "tests/workbench")]
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_direct import input_data
from isimpa_workbench.native_analysis import query, inspect, quantity_difference
from isimpa_workbench.desktop import DesktopFiles
from isimpa_workbench.contracts import ValidationError
from test_native_studies import call, definition
from test_coherent_direct import processing

OUT = ROOT / "build/coherent-direct-20261215"
OUT.mkdir(parents=True, exist_ok=True)
proof = {"checks": [], "runs": []}
s = NativeService(
    OUT / "demo-session", ROOT / "build/legacy/src/spps/spps", resume=True
)


def check(label, condition):
    assert condition, label
    proof["checks"].append(label)
    print("PASS", label, flush=True)


def apply(p, action, **args):
    return call(s, "workspace.apply", {"action": action, **args}, p["context"])


def run(p):
    start = time.monotonic()
    j = call(s, "workspace.run", {"method": "coherent_direct"}, p["context"])
    deadline = time.time() + 90
    while time.time() < deadline:
        j = call(s, "job.get", {"jobId": j["jobId"]})
        if j["state"] in ("succeeded", "failed", "cancelled"):
            break
        time.sleep(0.04)
    assert j["state"] == "succeeded", j["message"]
    proof["runs"].append(
        {
            "runId": j["runId"],
            "scenarioName": j["capture"]["scenarioName"],
            "seconds": time.monotonic() - start,
            "sources": len(j["capture"]["effectiveMethods"][0]["sourceIds"]),
        }
    )
    return j, call(s, "result.list", {"runId": j["runId"]}, p["context"])


def values(ds, rid, qid):
    d = next(
        d for d in ds if d["receiverId"] == rid and d["quantity"]["quantityId"] == qid
    )
    return np.asarray(s.datasets[d["datasetId"]]["rows"], float)


try:
    p = call(
        s,
        "project.new",
        {
            "name": "Ideal two-speaker direct study",
            "geometry": "box",
            "dimensionsM": [12, 10, 4],
        },
    )
    for kind, objects in [
        (
            "source",
            [
                {"name": "S1", "positionM": [3, 1, 1.5]},
                {"name": "S2", "positionM": [9, 1, 1.5]},
            ],
        ),
        ("point_receiver", [{"name": "Centre listener", "positionM": [6, 6, 1.5]}]),
        (
            "surface_receiver",
            [
                {
                    "name": "Audience",
                    "group": "Audience",
                    "polygonM": [[1, 2, 1.5], [11, 2, 1.5], [11, 9, 1.5], [1, 9, 1.5]],
                    "spacingM": 0.5,
                }
            ],
        ),
    ]:
        p = call(s, "entity.create", {"kind": kind, "objects": objects}, p["context"])
    ids = [e["ref"]["entityId"] for e in p["entities"] if e["ref"]["kind"] == "source"]
    rid = next(
        e["ref"]["entityId"]
        for e in p["entities"]
        if e["ref"]["kind"] == "point_receiver"
    )
    mid = next(
        e["ref"]["entityId"]
        for e in p["entities"]
        if e["ref"]["kind"] == "surface_receiver"
    )
    p = apply(
        p,
        "source-processing",
        ids=ids,
        text=json.dumps(
            {
                "sources": [
                    {"id": i, "processing": processing("demo-input")} for i in ids
                ]
            }
        ),
    )
    p = apply(
        p,
        "direct-settings",
        text=json.dumps(
            {
                "frequenciesHz": list(range(100, 2001, 10)),
                "airAbsorption": False,
                "occlusion": True,
            }
        ),
    )
    data = input_data(s.documents[p["context"]["documentId"]], p["calculationScope"])
    m = next(r for r in data["receivers"] if r["id"] == mid)
    sample = data["positionsM"][m["start"]]
    p = call(
        s,
        "entity.create",
        {
            "kind": "point_receiver",
            "objects": [{"name": "Map sample control", "positionM": sample}],
        },
        p["context"],
    )
    control = next(
        e["ref"]["entityId"]
        for e in p["entities"]
        if e["label"] == "Map sample control"
    )
    p = apply(
        p,
        "calculation-scope",
        text=json.dumps(
            {"sourceIds": ids[:1], "receiverIds": p["calculationScope"]["receiverIds"]}
        ),
    )
    single, one = run(p)
    base = p
    p = call(s, "scenario.duplicate", {"name": "Pair in phase"}, p["context"])
    p = apply(
        p,
        "calculation-scope",
        text=json.dumps(
            {"sourceIds": ids, "receiverIds": p["calculationScope"]["receiverIds"]}
        ),
    )
    pair, two = run(p)
    v1 = values(one, rid, "direct.total.pa2")[0]
    v2 = values(two, rid, "direct.total.pa2")[0]
    check(
        "Equidistant coherent pair +6.020599913 dB", np.allclose(v2, v1 * 4, rtol=1e-10)
    )
    check(
        "Polygon sample matches point receiver at exact captured coordinate",
        np.allclose(
            values(two, mid, "direct.total.pa2")[0],
            values(two, control, "direct.total.pa2")[0],
            rtol=1e-12,
        ),
    )
    pair_p = p
    p = call(
        s, "scenario.duplicate", {"name": "Pair reversed polarity"}, pair_p["context"]
    )
    p = apply(
        p,
        "source-processing",
        ids=[ids[1]],
        text=json.dumps(
            {
                "sources": [
                    {"id": ids[1], "processing": processing("demo-input", polarity=-1)}
                ]
            }
        ),
    )
    reversed_job, reversed_ds = run(p)
    check(
        "Equal-path reversed pressure cancels",
        np.max(values(reversed_ds, rid, "direct.total.pa2")) < 1e-20,
    )
    phase = next(
        d
        for d in reversed_ds
        if d["receiverId"] == rid
        and d["quantity"]["quantityId"].startswith("direct.phase.")
    )
    check(
        "Phase is unavailable at cancellation",
        all(v is None for v in s.datasets[phase["datasetId"]]["rows"][0]),
    )
    p = call(
        s,
        "scenario.activate",
        {"scenarioId": pair_p["context"]["scenarioId"]},
        p["context"],
    )
    p = call(s, "scenario.duplicate", {"name": "Pair with 2 ms delay"}, p["context"])
    p = apply(
        p,
        "source-processing",
        ids=[ids[1]],
        text=json.dumps(
            {
                "sources": [
                    {"id": ids[1], "processing": processing("demo-input", delayMs=2)}
                ]
            }
        ),
    )
    delayed, delay_ds = run(p)
    frequencies = delayed["capture"]["bandAxis"]["bands"]
    k = lambda f: next(i for i, b in enumerate(frequencies) if b["nominalHz"] == f)
    dv = values(delay_ds, rid, "direct.total.pa2")[0]
    check(
        "Captured 2 ms comb notches at 250/750 Hz",
        dv[k(250)] < 1e-20
        and dv[k(750)] < 1e-20
        and math.isclose(dv[k(500)], v2[k(500)], rel_tol=1e-10),
    )
    transfer = next(
        d
        for d in delay_ds
        if d["kind"] == "complex_transfer"
        and d["receiverId"] == rid
        and d["quantity"]["quantityId"] == "direct.transfer.demo-input"
    )
    reference = next(
        d
        for d in two
        if d["kind"] == "complex_transfer"
        and d["receiverId"] == rid
        and d["quantity"]["quantityId"] == "direct.transfer.demo-input"
    )
    p = apply(
        p,
        "direct-view",
        text=json.dumps(
            {
                "datasetId": transfer["datasetId"],
                "overlayDatasetId": reference["datasetId"],
                "unwrap": False,
                "name": "Common input · 2 ms comb filtering",
            }
        ),
    )
    spec = definition(pair["runId"], delayed["runId"])
    spec["quantityId"] = "direct.total.pa2"
    result = query(s, spec, p["context"]["documentId"])
    check(
        "Same-support direct SPL maps compare",
        result["differenceAvailable"]
        and result["eligibility"]["status"] == "compatible",
    )
    p = call(s, "comparison.save", {"definition": spec}, p["context"])
    phase_spec = {
        **spec,
        "id": str(uuid.uuid4()),
        "name": "Input phase difference",
        "quantityId": "direct.phase.demo-input",
    }
    phase_result = query(s, phase_spec, p["context"]["documentId"])
    check(
        "Circular phase delta wraps at ±180 degrees",
        quantity_difference(-179, 179, {"quantityId": "direct.phase.demo-input"}) == 2
        and all(
            abs(v) <= 180
            for surface in phase_result["referenceMap"]["surfaces"]
            for v in surface["differences"]
            if v is not None
        ),
    )
    report = {
        "id": str(uuid.uuid4()),
        "name": "Ideal direct pair comparison",
        "comparison": spec,
        "includeInputs": True,
        "includeValues": False,
        "notes": "Ideal omnidirectional point radiators. Direct field only.",
        "htmlSha256": None,
        "sections": [phase_spec],
    }
    p = call(s, "report.save", {"definition": report}, p["context"])
    asset = call(
        s, "report.export", {"definition": p["study"]["reports"][-1]}, p["context"]
    )
    (OUT / "ideal-pair-report.html").write_bytes(
        s.assets[asset["assetId"]].read_bytes()
    )
    p = call(
        s,
        "scenario.activate",
        {"scenarioId": pair_p["context"]["scenarioId"]},
        p["context"],
    )
    p = call(s, "scenario.duplicate", {"name": "Independent inputs"}, p["context"])
    p = apply(
        p,
        "source-processing",
        ids=[ids[1]],
        text=json.dumps(
            {"sources": [{"id": ids[1], "processing": processing("independent-input")}]}
        ),
    )
    independent, independent_ds = run(p)
    check(
        "Independent pair +3.010299957 dB",
        np.allclose(
            values(independent_ds, rid, "direct.total.pa2")[0], v1 * 2, rtol=1e-10
        ),
    )
    blocked = query(
        s,
        {**spec, "alternativeRunId": independent["runId"]},
        p["context"]["documentId"],
    )
    check(
        "Changed coherence blocks automatic differences",
        not blocked["differenceAvailable"] and bool(blocked["referenceMap"]),
    )
    p = call(
        s,
        "scenario.activate",
        {"scenarioId": delayed["capture"]["context"]["scenarioId"]},
        p["context"],
    )
    path = OUT / "Ideal two-speaker direct study.isimpa"
    DesktopFiles(s).save(path, p["context"])
    opened = DesktopFiles(s).open(path)
    check(
        "Five scenarios, runs and transfer inspection reopen",
        len(opened["study"]["scenarios"]) == 5
        and len(s.jobs) == 5
        and opened["directView"]["datasetId"] == transfer["datasetId"],
    )
    check(
        "Legacy export refuses processing loss",
        not call(s, "project.legacy_check", {}, opened["context"])["compatible"],
    )
    # Free-field studies explicitly need no enclosed model.
    free = call(s, "project.new", {"name": "Free field control", "geometry": "empty"})
    free = call(
        s,
        "entity.create",
        {
            "kind": "source",
            "objects": [{"name": "Free source", "positionM": [0, 0, 0]}],
        },
        free["context"],
    )
    free = call(
        s,
        "entity.create",
        {
            "kind": "point_receiver",
            "objects": [{"name": "1m receiver", "positionM": [1, 0, 0]}],
        },
        free["context"],
    )
    fid = next(
        e["ref"]["entityId"] for e in free["entities"] if e["ref"]["kind"] == "source"
    )
    free = apply(
        free,
        "source-processing",
        ids=[fid],
        text=json.dumps({"sources": [{"id": fid, "processing": processing()}]}),
    )
    fj, fds = run(free)
    check("Empty-geometry direct study runs without TetGen", fj["state"] == "succeeded")
    proof.update(
        passed=True,
        study=str(path),
        sampleCount=m["count"],
        frequencyCount=191,
        delayedRunId=delayed["runId"],
        pairRunId=pair["runId"],
        transferId=transfer["datasetId"],
        sourceIds=ids,
        receiverId=rid,
        mapId=mid,
    )
except BaseException as error:
    proof.update(passed=False, error=str(error))
    raise
finally:
    s.close()
    (OUT / "qualification.json").write_text(json.dumps(proof, indent=2))
