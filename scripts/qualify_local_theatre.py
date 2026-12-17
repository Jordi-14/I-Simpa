#!/usr/bin/env python3
"""Bounded, serial native theatre repeatability study; never dispatches CI."""

from pathlib import Path
import argparse, hashlib, html, json, math, os, statistics, sys, time, uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/workbench"))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.sampling_reliability import summarize, paired_treatment
from isimpa_workbench.acoustic_analysis import analyse


def call(service, op, args, context=None):
    packet = {
        "protocol": "isimpa.workbench/1",
        "kind": "command",
        "sessionId": service.session_id,
        "requestId": str(uuid.uuid4()),
        "op": op,
        "args": args,
    }
    if context:
        packet["context"] = context
    reply = service.command(packet)
    if reply["status"] != "ok":
        raise RuntimeError(json.dumps(reply["error"]))
    return reply["result"]


def observations(service, job):
    samples = {}
    points = {}
    unavailable = []
    for descriptor in call(service, "result.list", {"runId": job["runId"]}):
        if descriptor["kind"] == "unavailable":
            unavailable.append(descriptor["reason"])
            continue
        record = service.datasets[descriptor["datasetId"]]
        if descriptor["kind"] not in ("energy_time", "scalar_band"):
            continue
        bands = descriptor["bandAxis"]["bands"]
        column = next(i for i, b in enumerate(bands) if b["nominalHz"] == 1000)
        receiver = descriptor["receiverId"]
        reference = descriptor["quantity"].get("referenceValue") or 4e-10
        scale = 4e-10 / reference
        if descriptor["kind"] == "energy_time":
            energy = [r[column] for r in record["rows"]]
            samples["point:" + receiver] = (
                sum(energy) * scale if all(v is not None for v in energy) else None
            )
            analysis = analyse(energy, record["step"], record["mode"])
            points[receiver] = {
                "name": descriptor.get("receiverLabel", receiver),
                "metrics": analysis["metrics"],
                "schroederDb": analysis["schroederDb"],
                "stepS": record["step"],
                "positiveBins": analysis["positiveBins"],
                "lastNonzeroS": analysis["lastNonzeroS"],
                "warnings": analysis["warnings"],
            }
        else:
            identities = descriptor.get("sampleIds")
            if identities is None:
                raise RuntimeError("A surface dataset needs stable captured sample IDs")
            for identity, row in zip(identities, record["rows"]):
                samples["map:" + receiver + ":" + identity] = (
                    None if row[column] is None else row[column] * scale
                )
    return samples, points, unavailable


def run(service, p, count, seed, duration):
    cap = next(
        c
        for c in call(service, "engine.list", {}, p["context"])
        if c["methodId"] == "spps"
    )
    props = {
        v["spec"]["key"]: v["value"]
        for e in p["entities"]
        if e["ref"] == cap["methodEntity"]
        for v in e["properties"]
    }
    overrides = {
        "nbparticules": count,
        "random_seed": seed,
        "duree_simulation": duration,
        "pasdetemps": 0.005,
        "computation_method": "1",
        "trans_epsilon": 8,
        "nbparticules_rendu": 0,
    }
    settings = [
        {"key": s["key"], "value": overrides.get(s["key"], props[s["key"]])}
        for s in cap["settings"]
    ]
    p = call(
        service,
        "method.configure",
        {
            "method": cap["methodEntity"],
            "settings": settings,
            "requestedBandIds": ["band-1000"],
        },
        p["context"],
    )
    cap = next(
        c
        for c in call(service, "engine.list", {}, p["context"])
        if c["methodId"] == "spps"
    )
    request = {
        "requestId": str(uuid.uuid4()),
        "context": p["context"],
        "requestedBandIds": ["band-1000"],
        "methods": [
            {
                "configurationId": "native-spps",
                "capabilityId": cap["capabilityId"],
                "capabilityVersion": cap["capabilityVersion"],
                "outputIds": ["receiver_echograms", "surface_levels"],
                **p["calculationScope"],
                "settings": settings,
            }
        ],
    }
    started = time.monotonic()
    job = call(service, "job.submit", {"request": request}, p["context"])
    deadline = time.monotonic() + 300
    while job["state"] not in ("succeeded", "failed", "cancelled", "interrupted"):
        if time.monotonic() > deadline:
            call(service, "job.cancel", {"jobId": job["jobId"]})
            raise TimeoutError("Bounded theatre run exceeded five minutes")
        time.sleep(0.25)
        job = call(service, "job.get", {"jobId": job["jobId"]})
    if job["state"] != "succeeded":
        raise RuntimeError(json.dumps(job))
    samples, points, unavailable = observations(service, job)
    result = {
        "scenarioId": p["context"]["scenarioId"],
        "particles": count,
        "seed": seed,
        "durationS": duration,
        "runId": job["runId"],
        "seconds": time.monotonic() - started,
        "samples": samples,
        "points": points,
        "unavailableDatasets": unavailable,
        "settings": settings,
    }
    return service.snapshot(p["context"]["documentId"]), result


def render(record):
    names = record["scenarioNames"]
    reliability = record["sampling"]
    esc = lambda x: html.escape(str(x))
    number = lambda v: "Unavailable" if v is None else f"{v:.3g}"
    domains = record.get("samplingByDomain", {"all": reliability})
    rows = "".join(
        "<tr>"
        + "".join(
            "<td>" + esc(x) + "</td>"
            for x in [
                domain,
                names[g["scenarioId"]],
                g["particles"],
                len(g["seeds"]),
                number(g["p95SeedStdDevDb"]),
                number(g["p95RefinementChangeDb"]),
                g["zeroObservations"],
                g["missingObservations"],
                "Within configured check"
                if g["meetsConfiguredSamplingCheck"]
                else "Further review",
            ]
        )
        + "</tr>"
        for domain, diagnostics in domains.items()
        for g in diagnostics["groups"]
    )
    pairs = "".join(
        "<tr>"
        + "".join(
            "<td>" + esc(x) + "</td>"
            for x in [
                g["particles"],
                g["pairedSeeds"],
                number(g["medianDifferenceDb"]),
                number(g["p95IntervalHalfWidthDb"]),
                g["resolvedSigns"],
                g["matchedPositiveSamples"],
                g["excludedSamples"],
            ]
        )
        + "</tr>"
        for g in record["treatment"]["groups"]
    )
    points = ""
    for case in record["cases"]:
        if (
            case["particles"] != max(r["particles"] for r in record["cases"])
            or case["seed"] != record["seeds"][0]
        ):
            continue
        for rid, point in case["points"].items():
            metrics = " · ".join(
                m["label"]
                + " "
                + (
                    number(m["value"]) + " " + m["unit"]
                    if m["value"] is not None
                    else "unavailable: " + str(m["reason"])
                )
                for m in point["metrics"]
                if m["id"] in ("total_spl", "edt", "t20", "t30", "c50", "c80")
            )
            data = [
                (i * point["stepS"], v)
                for i, v in enumerate(point["schroederDb"])
                if v is not None and v >= -70
            ]
            path = " ".join(
                ("M" if i == 0 else "L")
                + f"{45 + t / case['durationS'] * 650:.2f},{30 - v / 70 * 190:.2f}"
                for i, (t, v) in enumerate(data)
            )
            points += (
                f'<article><h3>{esc(names[case["scenarioId"]])} · {esc(point["name"])}</h3><svg viewBox="0 0 740 260" role="img" aria-label="Captured Schroeder decay"><path d="M45 25V220H695" fill="none" stroke="#9caebb"/>'
                + "".join(
                    f'<path d="M45 {30 + i / 7 * 190}H695" stroke="#e8edf2"/><text x="8" y="{35 + i / 7 * 190}">{-i * 10}</text>'
                    for i in range(8)
                )
                + f'<path d="{path}" fill="none" stroke="#2678bb" stroke-width="2"/><text x="45" y="245">0 s</text><text x="650" y="245">{case["durationS"]} s</text></svg><p>{esc(metrics)}</p></article>'
            )
    window = ""
    for control in record.get("durationControls", []):
        short = next(
            c
            for c in record["cases"]
            if c["scenarioId"] == control["scenarioId"]
            and c["particles"] == control["particles"]
            and c["seed"] == control["seed"]
        )
        for rid, point in control["points"].items():
            previous = short["points"][rid]
            level = lambda p: next(
                m["value"] for m in p["metrics"] if m["id"] == "total_spl"
            )
            a, b = level(previous), level(point)
            delta = b - a if a is not None and b is not None else None
            window += (
                "<tr>"
                + "".join(
                    "<td>" + esc(x) + "</td>"
                    for x in [
                        names[control["scenarioId"]],
                        point["name"],
                        short["durationS"],
                        control["durationS"],
                        number(delta),
                        point["lastNonzeroS"],
                    ]
                )
                + "</tr>"
            )
    if window:
        window = (
            "<h2>Longer-window control</h2><p>One seed at the highest count per scenario. This checks window sensitivity separately from particle refinement.</p><table><tr><th>Scenario</th><th>Receiver</th><th>Short · s</th><th>Long · s</th><th>Δ Total SPL · dB</th><th>Last sampled arrival · s</th></tr>"
            + window
            + "</table>"
        )
    return (
        '<!doctype html><meta charset="utf-8"><title>Example Theatre · local beta qualification</title><style>body{font:15px/1.6 system-ui;color:#243b50;max-width:1100px;margin:35px auto;padding:0 20px}table{border-collapse:collapse;width:100%;margin:20px 0}td,th{padding:9px;text-align:left;border-bottom:1px solid #dfe6ee}th{background:#f1f5f8}svg{width:100%;max-width:740px}article{break-inside:avoid;border-top:1px solid #dfe6ee;padding:14px 0}h1{font-size:27px}.note{background:#fff8df;padding:14px}@media print{body{margin:0}table{font-size:11px}}</style><h1>Example Theatre · local beta qualification</h1><p>Real fresh-mesh SPPS, Energetic mode, 1 kHz, serial runs. Original study bytes remain protected.</p><p class="note">Configured sampling checks use p95 seed standard deviation ≤ 0.5 dB and p95 refinement change ≤ 0.5 dB, with three distinct seeds and no missing or zero observations. These are declared project checks, not an international accuracy standard. An unresolved interval does not establish a treatment benefit.</p><h2>Particle-count refinement</h2><table><tr><th>Receiver domain</th><th>Scenario</th><th>Particles</th><th>Seeds</th><th>p95 seed σ · dB</th><th>p95 refinement · dB</th><th>Zeros</th><th>Missing</th><th>Outcome</th></tr>'
        + rows
        + "</table><h2>Paired treatment difference</h2><p>"
        + esc(record["treatment"]["scope"])
        + "</p><table><tr><th>Particles</th><th>Pairs</th><th>Median Δ · dB</th><th>p95 half-width · dB</th><th>Resolved signs</th><th>Matched</th><th>Excluded</th></tr>"
        + pairs
        + "</table>"
        + window
        + "<h2>Actual receiver decays</h2><p>Highest particle count, first declared seed. No synthetic tail, extrapolated curve or substituted RT is shown.</p>"
        + points
        + "<p>Complete inputs, raw diagnostics and run identities are retained in qualification.json and the saved .isimpa study. Physical devices, clean-machine installation and representative-user acceptance remain separate.</p>"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--particles", type=int, nargs="+", default=[10000, 40000, 160000]
    )
    parser.add_argument("--seeds", type=int, nargs="+", default=[101, 202, 303])
    parser.add_argument("--duration", type=float, default=2.5)
    parser.add_argument("--window-check", action="store_true")
    a = parser.parse_args()
    if len(set(a.seeds)) < 3 or len(a.seeds) != len(set(a.seeds)):
        parser.error("Use at least three distinct seeds")
    if len(set(a.particles)) < 2 or any(n < 1 or n > 1000000 for n in a.particles):
        parser.error(
            "Use at least two counts within this local one-million-particle budget"
        )
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = a.source.resolve()
    original = hashlib.sha256(source.read_bytes()).hexdigest()
    path = out / "qualification.json"
    record = (
        json.loads(path.read_text())
        if path.exists()
        else {
            "sourceSha256": original,
            "seeds": a.seeds,
            "counts": a.particles,
            "durationS": a.duration,
            "cases": [],
        }
    )
    if (
        record["sourceSha256"] != original
        or record["seeds"] != a.seeds
        or record["counts"] != a.particles
        or record["durationS"] != a.duration
    ):
        raise ValueError("Resume settings differ from the recorded study")
    from isimpa_workbench.desktop_lock import acquire

    owner = acquire(out / "session")
    service = NativeService(
        out / "session",
        ROOT / "build/legacy/src/spps/spps",
        ROOT / "build/legacy/src/tetgen/tetgen",
        resume=True,
    )
    try:
        if service.active_document_id:
            p = service.snapshot(service.active_document_id)
        else:
            p = call(
                service,
                "project.open",
                {"assetId": service.asset(source, "project_original")["assetId"]},
            )
        scenarios = p["study"]["scenarios"][:2]
        if len(scenarios) != 2:
            raise ValueError("Use a saved reference and alternative scenario study")
        record["scenarioNames"] = {s["id"]: s["name"] for s in scenarios}
        for count in sorted(set(a.particles)):
            for seed in a.seeds:
                for scenario in scenarios:
                    if any(
                        (r["scenarioId"], r["particles"], r["seed"])
                        == (scenario["id"], count, seed)
                        for r in record["cases"]
                    ):
                        continue
                    p = call(
                        service,
                        "scenario.activate",
                        {"scenarioId": scenario["id"]},
                        p["context"],
                    )
                    print(
                        f"RUN {scenario['name']} {count} particles, seed {seed}",
                        flush=True,
                    )
                    p, case = run(service, p, count, seed, a.duration)
                    record["cases"].append(case)
                    path.write_text(
                        json.dumps(record, indent=2, allow_nan=False) + "\n"
                    )
                    print(
                        f"COMPLETE {case['runId']} {case['seconds']:.1f}s, {len(case['samples'])} observations",
                        flush=True,
                    )
        if a.window_check:
            record.setdefault("durationControls", [])
            for scenario in scenarios:
                if any(
                    c["scenarioId"] == scenario["id"]
                    for c in record["durationControls"]
                ):
                    continue
                p = call(
                    service,
                    "scenario.activate",
                    {"scenarioId": scenario["id"]},
                    p["context"],
                )
                print("WINDOW CONTROL " + scenario["name"], flush=True)
                p, control = run(
                    service, p, max(a.particles), a.seeds[0], max(5.0, a.duration * 2)
                )
                record["durationControls"].append(control)
                path.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
        record["sampling"] = summarize(record["cases"])
        record["samplingByDomain"] = {
            name: summarize(
                [
                    {
                        **case,
                        "samples": {
                            k: v
                            for k, v in case["samples"].items()
                            if k.startswith(prefix)
                        },
                    }
                    for case in record["cases"]
                ]
            )
            for name, prefix in [
                ("Point receivers", "point:"),
                ("Mapping samples", "map:"),
            ]
        }
        record["treatment"] = paired_treatment(
            record["cases"], scenarios[0]["id"], scenarios[1]["id"]
        )
        saved = call(
            service,
            "project.save",
            {"name": "Example Theatre beta study"},
            p["context"],
        )
        destination = out / "Example Theatre beta study.isimpa"
        destination.write_bytes(service.assets[saved["asset"]["assetId"]].read_bytes())
        record.update(
            savedStudy=str(destination),
            savedSha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
            sourceUnchanged=hashlib.sha256(source.read_bytes()).hexdigest() == original,
            complete=True,
        )
        path.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
        (out / "Example Theatre beta qualification.html").write_text(render(record))
        print(
            json.dumps(
                {
                    "complete": True,
                    "runs": len(record["cases"]),
                    "sourceUnchanged": record["sourceUnchanged"],
                    "study": str(destination),
                }
            ),
            flush=True,
        )
    finally:
        service.close()
        owner.close()


if __name__ == "__main__":
    main()
