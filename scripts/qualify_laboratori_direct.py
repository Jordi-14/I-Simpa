#!/usr/bin/env python3
"""Separate ideal point-model Laboratori study; preserve original and old runs."""

from pathlib import Path
import hashlib, json, sys, time, uuid, zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/workbench"), str(ROOT / "tests/workbench")]
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.desktop import DesktopFiles
from isimpa_workbench.native_analysis import query
from test_native_studies import call, definition
from test_coherent_direct import processing

OUT = ROOT / "build/coherent-direct-20261215"
original = ROOT.parent / "Native workflow review/Native authoring/Laboratori.isimpa"
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
before = digest(original)
proof = {"original": str(original), "originalSha256": before, "checks": [], "runs": []}
s = NativeService(
    OUT / ("laboratori-session-" + str(uuid.uuid4())),
    ROOT / "build/legacy/src/spps/spps",
    resume=True,
)


def check(label, condition):
    assert condition, label
    proof["checks"].append(label)
    print("PASS", label, flush=True)


def apply(p, action, **kw):
    return call(s, "workspace.apply", {"action": action, **kw}, p["context"])


def run(p):
    t = time.monotonic()
    j = call(s, "workspace.run", {"method": "coherent_direct"}, p["context"])
    deadline = time.time() + 180
    while time.time() < deadline:
        j = call(s, "job.get", {"jobId": j["jobId"]})
        if j["state"] in ("failed", "succeeded", "cancelled"):
            break
        time.sleep(0.08)
    assert j["state"] == "succeeded", j["message"]
    ds = call(s, "result.list", {"runId": j["runId"]}, p["context"])
    proof["runs"].append(
        {
            "runId": j["runId"],
            "seconds": time.monotonic() - t,
            "datasets": len(ds),
            "mapSamples": sum(
                len(d["sampleIds"])
                for d in ds
                if d["kind"] == "scalar_band"
                and d["receiverDomain"] == "surface_samples"
                and d["quantity"]["quantityId"] == "direct.total.pa2"
            ),
        }
    )
    return j, ds


try:
    files = DesktopFiles(s)
    p = files.open(original)
    old_runs = {jid: j["dto"]["capture"]["inputHash"] for jid, j in s.jobs.items()}
    count = len(p["entities"])
    original_ids = {e["ref"]["entityId"] for e in p["entities"]}
    original_scenario = p["context"]["scenarioId"]
    sources = [e for e in p["entities"] if e["ref"]["kind"] == "source"]
    check("An existing theatre source position is available", len(sources) >= 1)
    p = call(
        s, "scenario.duplicate", {"name": "Ideal point direct reference"}, p["context"]
    )
    diagnostic_source = len(sources) < 2
    if diagnostic_source:
        ref = next(
            e["ref"]
            for e in p["entities"]
            if e["ref"]["entityId"] == sources[0]["ref"]["entityId"]
        )
        p = call(
            s,
            "entity.duplicate",
            {"entities": [ref], "offsetM": [0.75, 0, 0]},
            p["context"],
        )
    sources = [e for e in p["entities"] if e["ref"]["kind"] == "source"]
    ids = [e["ref"]["entityId"] for e in sources[:2]]
    p = apply(
        p,
        "source-processing",
        ids=ids,
        text=json.dumps(
            {
                "sources": [
                    {
                        "id": i,
                        "processing": processing(
                            "theatre-common-input", signalName="Theatre common input"
                        ),
                    }
                    for i in ids
                ]
            }
        ),
    )
    p = apply(
        p,
        "calculation-scope",
        text=json.dumps(
            {"sourceIds": ids, "receiverIds": p["calculationScope"]["receiverIds"]}
        ),
    )
    p = apply(
        p,
        "direct-settings",
        text=json.dumps(
            {
                "frequenciesHz": list(range(100, 2001, 25)),
                "airAbsorption": True,
                "occlusion": True,
            }
        ),
    )
    a, ads = run(p)
    p = call(
        s, "scenario.duplicate", {"name": "Ideal point direct · 2 ms"}, p["context"]
    )
    p = apply(
        p,
        "source-processing",
        ids=[ids[1]],
        text=json.dumps(
            {
                "sources": [
                    {
                        "id": ids[1],
                        "processing": processing(
                            "theatre-common-input",
                            signalName="Theatre common input",
                            delayMs=2,
                        ),
                    }
                ]
            }
        ),
    )
    b, bds = run(p)
    spec = {
        **definition(a["runId"], b["runId"]),
        "quantityId": "direct.total.pa2",
        "name": "Ideal direct · added 2 ms",
        "frequencySelection": {"kind": "single", "hz": 250},
    }
    cmp = query(s, spec, p["context"]["documentId"])
    check("Theatre maps compare on their captured samples", cmp["differenceAvailable"])
    p = call(s, "comparison.save", {"definition": spec}, p["context"])
    tf = next(
        d
        for d in bds
        if d["kind"] == "complex_transfer"
        and d["quantity"]["quantityId"] == "direct.transfer.theatre-common-input"
    )
    ref = next(
        d
        for d in ads
        if d["kind"] == "complex_transfer"
        and d["receiverId"] == tf["receiverId"]
        and d["quantity"]["quantityId"] == tf["quantity"]["quantityId"]
    )
    p = apply(
        p,
        "direct-view",
        text=json.dumps(
            {
                "datasetId": tf["datasetId"],
                "overlayDatasetId": ref["datasetId"],
                "unwrap": False,
                "name": "Laboratori · declared ideal sources",
            }
        ),
    )
    report = {
        "id": str(uuid.uuid4()),
        "name": "Laboratori ideal point direct study",
        "comparison": spec,
        "includeInputs": True,
        "includeValues": False,
        "notes": (
            "The original study has one source; a diagnostic second point was added 0.75 m along X in these separate scenarios. "
            if diagnostic_source
            else "Two existing source positions are used. "
        )
        + "Explicit illustrative substitution: both sources are ideal omnidirectional point radiators calibrated to 80 dB SPL at 1 m per unit RMS input. Original EASE/legacy assets are retained. This is not a manufacturer-calibrated EASE or SPPS comparison. Reflections, diffraction and fitting-zone losses are excluded. Receiver grids require frequency-specific convergence before design use.",
        "htmlSha256": None,
    }
    p = call(s, "report.save", {"definition": report}, p["context"])
    asset = call(
        s, "report.export", {"definition": p["study"]["reports"][-1]}, p["context"]
    )
    (OUT / "laboratori-direct-report.html").write_bytes(
        s.assets[asset["assetId"]].read_bytes()
    )
    destination = OUT / "Laboratori ideal point direct.isimpa"
    files.save(destination, p["context"])
    opened = files.open(destination)
    check(
        "Theatre study reopens with every original object",
        len(opened["entities"]) == count + int(diagnostic_source)
        and original_ids <= {e["ref"]["entityId"] for e in opened["entities"]},
    )
    check(
        "Historical run identities and input hashes are retained",
        all(
            jid in s.jobs and s.jobs[jid]["dto"]["capture"]["inputHash"] == sha
            for jid, sha in old_runs.items()
        ),
    )
    check("Original study hash is unchanged", digest(original) == before)
    baseline = call(
        s, "scenario.activate", {"scenarioId": original_scenario}, opened["context"]
    )
    check(
        "Original scenario source models remain untouched",
        all(
            not e.get("sourceProcessing")
            for e in baseline["entities"]
            if e["ref"]["kind"] == "source"
        ),
    )
    # Compare raw retained report members rather than just their run labels.
    from isimpa_workbench.model import ProjectDocument

    old = ProjectDocument.open(original)
    new = ProjectDocument.open(destination)
    members = new.archive_members()
    retained = {
        k: v
        for k, v in old.archive_members().items()
        if "/report/" in k or k.startswith("report/")
    }
    check(
        "Every original report member is byte-identical",
        bool(retained) and all(members.get(k) == v for k, v in retained.items()),
    )
    proof.update(
        passed=True,
        study=str(destination),
        oldRunCount=len(old_runs),
        retainedReportMembers=len(retained),
        addedDiagnosticSource=diagnostic_source,
        receiverLabel=tf["receiverLabel"],
    )
except BaseException as error:
    proof.update(passed=False, error=str(error))
    raise
finally:
    s.close()
    (OUT / "laboratori-qualification.json").write_text(json.dumps(proof, indent=2))
