#!/usr/bin/env python3
"""Abruptly lose only an owned local backend during real SPPS, then recover."""

from pathlib import Path
import hashlib, json, os, re, signal, subprocess, sys, time, urllib.request, uuid

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/dependable-beta-recovery"
OUT.mkdir(parents=True, exist_ok=True)
STORAGE = OUT / ("session-" + uuid.uuid4().hex)
proof = {
    "checks": [],
    "scope": "Abrupt loss of an isolated Python backend during actual SPPS. This does not substitute for physical host/device acceptance.",
}
process = None
base = None
session = None


def start():
    global process, base, session
    log = OUT / ("service-" + uuid.uuid4().hex + ".log")
    process = subprocess.Popen(
        [
            sys.executable,
            "-u",
            str(ROOT / "scripts/run_native_web.py"),
            "--port",
            "0",
            "--storage",
            str(STORAGE),
        ],
        cwd=ROOT,
        stdout=log.open("w"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        found = re.search(r"http://127.0.0.1:\d+", log.read_text())
        if found:
            base = found.group()
            session = request("/api/v1/session")
            return
        if process.poll() is not None:
            raise RuntimeError(log.read_text())
        time.sleep(0.1)
    raise TimeoutError("Owned backend startup")


def request(path, body=None):
    headers = {"Content-Type": "application/json"}
    if session:
        headers["Authorization"] = "Bearer " + session["token"]
    req = urllib.request.Request(
        base + path,
        data=None if body is None else json.dumps(body).encode(),
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=60) as reply:
        return json.load(reply)


def call(op, args, context=None):
    c = {
        "protocol": "isimpa.workbench/1",
        "kind": "command",
        "sessionId": session["sessionId"],
        "requestId": str(uuid.uuid4()),
        "op": op,
        "args": args,
    }
    if context:
        c["context"] = context
    r = request("/api/v1/commands", c)
    if r["status"] != "ok":
        raise RuntimeError(r)
    return r["result"]


def submit(p, count, duration):
    cap = next(
        c for c in call("engine.list", {}, p["context"]) if c["methodId"] == "spps"
    )
    entity = next(e for e in p["entities"] if e["ref"] == cap["methodEntity"])
    props = {v["spec"]["key"]: v["value"] for v in entity["properties"]}
    override = {
        "nbparticules": count,
        "duree_simulation": duration,
        "pasdetemps": 0.005,
        "computation_method": "1",
        "random_seed": 12345,
    }
    settings = [
        {"key": s["key"], "value": override.get(s["key"], props[s["key"]])}
        for s in cap["settings"]
    ]
    p = call(
        "method.configure",
        {
            "method": cap["methodEntity"],
            "settings": settings,
            "requestedBandIds": ["band-1000"],
        },
        p["context"],
    )
    cap = next(
        c for c in call("engine.list", {}, p["context"]) if c["methodId"] == "spps"
    )
    req = {
        "requestId": str(uuid.uuid4()),
        "context": p["context"],
        "requestedBandIds": ["band-1000"],
        "methods": [
            {
                "configurationId": "native-spps",
                "capabilityId": cap["capabilityId"],
                "capabilityVersion": cap["capabilityVersion"],
                "outputIds": ["receiver_echograms"],
                **p["calculationScope"],
                "settings": settings,
            }
        ],
    }
    return p, call("job.submit", {"request": req}, p["context"])


def terminal(job, timeout=40):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        j = call("job.get", {"jobId": job["jobId"]})
        if j["state"] in ("succeeded", "failed", "cancelled", "interrupted"):
            return j
        time.sleep(0.1)
    raise TimeoutError("Owned job termination")


try:
    start()
    p = call(
        "project.new",
        {
            "name": "Crash recovery qualification",
            "geometry": "box",
            "dimensionsM": [10, 8, 3],
        },
    )
    p = call(
        "entity.create",
        {
            "kind": "source",
            "objects": [{"name": "Review source", "positionM": [2, 2, 1.5]}],
        },
        p["context"],
    )
    p = call(
        "entity.create",
        {
            "kind": "point_receiver",
            "objects": [{"name": "Review receiver", "positionM": [6, 5, 1.2]}],
        },
        p["context"],
    )
    material = next(
        e
        for e in p["entities"]
        if e["ref"]["kind"] == "material" and "20%" in e["label"]
    )
    p = call(
        "material.assign",
        {
            "surfaces": [
                e["ref"] for e in p["entities"] if e["ref"]["kind"] == "surface"
            ],
            "material": material["ref"],
            "side": "front",
        },
        p["context"],
    )
    p, baseline = submit(p, 5000, 0.5)
    assert terminal(baseline)["state"] == "succeeded"
    proof["checks"].append("Actual baseline SPPS completed before the fault")
    saved = call("project.save", {}, p["context"])
    original = next(
        (STORAGE / "exports/.assets").glob(saved["asset"]["sha256"] + ".isimpa")
    )
    before = hashlib.sha256(original.read_bytes()).hexdigest()
    source = next(e for e in p["entities"] if e["ref"]["kind"] == "source")
    p = call(
        "entity.update",
        {"entity": source["ref"], "changes": [{"key": "position.x", "value": 2.125}]},
        p["context"],
    )
    identities = sorted(e["ref"]["entityId"] for e in p["entities"])
    p, job = submit(p, 10000000, 8)
    deadline = time.monotonic() + 30
    status = None
    while time.monotonic() < deadline:
        candidates = list(
            (STORAGE / "runs" / job["runId"] / "logs").glob("*-runner.status.json")
        )
        if candidates:
            status = json.loads(candidates[-1].read_text())
            if status.get("nativePid") and status.get("returnCode") is None:
                break
        time.sleep(0.02)
    else:
        raise TimeoutError("Native SPPS process did not start")
    proof.update(
        faultRunId=job["runId"],
        nativePid=status["nativePid"],
        observedNativeExecution=True,
    )
    process.kill()
    process.wait(timeout=10)
    proof["checks"].append("Killed only the owned backend while actual SPPS was active")
    start()
    state = request("/api/v1/state")
    p = state["project"]
    assert sorted(e["ref"]["entityId"] for e in p["entities"]) == identities
    restored = next(e for e in p["entities"] if e["ref"] == source["ref"])
    assert (
        next(
            v["value"]
            for v in restored["properties"]
            if v["spec"]["key"] == "position.x"
        )
        == 2.125
    )
    assert p["dirty"]
    assert hashlib.sha256(original.read_bytes()).hexdigest() == before
    proof["checks"].append(
        "Recovered unsaved coordinates, all identities and the unchanged saved baseline"
    )
    recovered = call("job.get", {"jobId": job["jobId"]})
    proof["recoveredRunState"] = recovered["state"]
    if recovered["state"] not in ("succeeded", "failed", "cancelled", "interrupted"):
        call("job.cancel", {"jobId": job["jobId"]})
        recovered = terminal(job)
    assert recovered["state"] in ("succeeded", "failed", "cancelled", "interrupted")
    proof["finalRecoveredRunState"] = recovered["state"]
    proof["checks"].append(
        "Recovered run reached an observed terminal state; any continuing captured process was cancelled"
    )
    p = request("/api/v1/state")["project"]
    p, retry = submit(p, 5000, 0.5)
    assert terminal(retry)["state"] == "succeeded"
    proof["checks"].append("A fresh calculation succeeded after recovery")
    saved = call("project.save", {}, p["context"])
    p = call("project.open", {"assetId": saved["asset"]["assetId"]})
    assert sorted(e["ref"]["entityId"] for e in p["entities"]) == identities
    proof.update(
        passed=True,
        savedBaselineUnchanged=True,
        allIdentitiesRetained=True,
        unsavedInputRecovered=True,
    )
except Exception as error:
    proof.update(passed=False, error=str(error))
    raise
finally:
    if process and process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)
    (OUT / "recovery-proof.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps(proof, indent=2))
