#!/usr/bin/env python3
"""Recalculate one retained theatre case using only the packaged authority."""

from pathlib import Path
import argparse, hashlib, importlib.util, json, math, os, subprocess, sys

ROOT = Path(__file__).resolve().parents[1]


def driver(a, resources):
    import isimpa_workbench
    from isimpa_workbench.native_service import NativeService

    assert Path(isimpa_workbench.__file__).resolve().is_relative_to(resources)
    spec = importlib.util.spec_from_file_location(
        "theatre_qualification", ROOT / "scripts/qualify_local_theatre.py"
    )
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    reference = json.loads(a.reference.read_text())
    case = next(
        c
        for c in reference["cases"]
        if reference["scenarioNames"][c["scenarioId"]] == "Baseline"
        and c["particles"] == 160000
        and c["seed"] == reference["seeds"][0]
    )
    source_hash = hashlib.sha256(a.source.read_bytes()).hexdigest()
    s = NativeService(
        a.output / "session",
        resources / "engines/spps/spps",
        resources / "engines/tetgen/tetgen",
    )
    try:
        p = helper.call(
            s,
            "project.open",
            {"assetId": s.asset(a.source, "project_original")["assetId"]},
        )
        p = helper.call(
            s, "scenario.activate", {"scenarioId": case["scenarioId"]}, p["context"]
        )
        p, observed = helper.run(
            s, p, case["particles"], case["seed"], case["durationS"]
        )
        assert set(case["samples"]) == set(observed["samples"])
        differences = []
        exact = True
        for key, x in case["samples"].items():
            y = observed["samples"][key]
            exact &= x == y
            if x is None or y is None:
                assert x is None and y is None
            elif x == 0 or y == 0:
                assert x == y
            else:
                differences.append(abs(10 * math.log10(y / x)))
        maximum = max(differences, default=0)
        assert maximum <= 0.02, (
            "Packaged recalculation differed by more than the predeclared 0.02 dB control tolerance"
        )
        proof = {
            "passed": True,
            "packageSourceCommit": json.loads(
                (resources / "bundle-manifest.json").read_text()
            )["sourceCommit"],
            "backendModule": str(Path(isimpa_workbench.__file__).resolve()),
            "runId": observed["runId"],
            "referenceRunId": case["runId"],
            "particles": case["particles"],
            "seed": case["seed"],
            "durationS": case["durationS"],
            "samples": len(observed["samples"]),
            "exactSampleValues": exact,
            "maximumLevelDifferenceDb": maximum,
            "controlToleranceDb": 0.02,
            "sourceUnchanged": hashlib.sha256(a.source.read_bytes()).hexdigest()
            == source_hash,
        }
        (a.output / "verification.json").write_text(json.dumps(proof, indent=2) + "\n")
        print(json.dumps(proof, indent=2))
    finally:
        s.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--app", type=Path, required=True)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--driver", action="store_true")
    a = p.parse_args()
    for key in ("app", "source", "reference", "output"):
        setattr(a, key, getattr(a, key).resolve())
    a.output.mkdir(parents=True, exist_ok=True)
    resources = a.app / "Contents/Resources"
    if a.driver:
        return driver(a, resources)
    runtime = resources / "runtime/Python.framework/Versions/3.14"
    env = {
        **os.environ,
        "PYTHONHOME": str(runtime),
        "PYTHONPATH": os.pathsep.join(
            [str(resources / "service"), str(resources / "python-deps")]
        ),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    env.pop("ISIMPA_DESKTOP_TOKEN", None)
    subprocess.run(
        [
            str(runtime / "bin/python3.14"),
            "-B",
            str(Path(__file__).resolve()),
            "--driver",
            "--app",
            str(a.app),
            "--source",
            str(a.source),
            "--reference",
            str(a.reference),
            "--output",
            str(a.output),
        ],
        env=env,
        check=True,
        timeout=300,
    )


if __name__ == "__main__":
    main()
