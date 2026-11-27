#!/usr/bin/env python3
"""Rerun the shipped Tutorial 1 CTR context without changing its science."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/workbench"))
from isimpa_workbench.results import read_gabe


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path,
        default=ROOT / "build/legacy/src/ctr/classicalTheory")
    parser.add_argument("--output", type=Path, default=ROOT / "build/native-study")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="ctr-", dir=args.output)).resolve()
    project = ROOT / "src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj"
    oracle_spec = importlib.util.spec_from_file_location("baseline_oracle", ROOT / "scripts/redesign_baseline.py")
    oracle = importlib.util.module_from_spec(oracle_spec)
    oracle_spec.loader.exec_module(oracle)
    with ZipFile(project) as archive:
        config_name = next(name for name in archive.namelist()
                           if "/Classical theory of reverberation/" in name and
                           name.endswith("/config.xml"))
        prefix = config_name.removesuffix("config.xml")
        original = archive.read(config_name)
        config = ET.fromstring(original)
        config.set("workingdirectory", str(directory) + "/")
        simulation = config.find("simulation")
        # Only platform path separators and execution location are adapted.
        for key, value in simulation.attrib.items():
            if "\\" in value:
                simulation.set(key, value.replace("\\", "/"))
        for key in ("modelName", "tetrameshFileName"):
            name = simulation.attrib[key]
            (directory / name).write_bytes(archive.read(prefix + name))
        (directory / "config.xml").write_bytes(ET.tostring(config, encoding="utf-8", xml_declaration=True))
        old_tables = {name[len(prefix):]: oracle.fixture_gabe(archive.read(name))
                      for name in archive.namelist() if name.startswith(prefix) and name.endswith(".gabe")}
    started = time.monotonic()
    process = subprocess.run([str(args.engine.resolve()), str(directory / "config.xml")],
        cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    (directory / "engine.log").write_bytes(process.stdout)
    evidence = {"schema": 1, "project": str(project.relative_to(ROOT)),
        "source_commit": "929a5c8e5f590b189f29155faeff8670f3699479",
        "engine_sha256": hashlib.sha256(args.engine.read_bytes()).hexdigest(),
        "exit_code": process.returncode, "duration_seconds": time.monotonic() - started,
        "path_adaptations": ["workingdirectory", "Windows separators in simulation paths"],
        "comparisons": [], "status": "pass"}
    if process.returncode:
        evidence["status"] = "fail"
    for name, expected in old_tables.items():
        target = directory / name
        comparison = {"path": name, "status": "pass", "samples": 0, "max_absolute_error": 0.0}
        if not target.is_file():
            comparison.update(status="fail", reason="missing expected output")
        else:
            actual = read_gabe(target, "baseline")
            if len(actual.columns) != len(expected["columns"]):
                comparison.update(status="fail", reason="column count differs")
            for left, right in zip(actual.columns, expected["columns"]):
                if left.label != right["label"] or len(left.values) != right["rows"]:
                    comparison.update(status="fail", reason="labels or axes differ")
                for value, prior in zip(left.values, right["values"]):
                    comparison["samples"] += 1
                    if isinstance(prior, dict):
                        valid = value is None
                    elif isinstance(prior, (float, int)):
                        valid = value is not None and math.isclose(value, prior, rel_tol=1e-5, abs_tol=1e-4)
                        if value is not None:
                            comparison["max_absolute_error"] = max(comparison["max_absolute_error"], abs(value - prior))
                    else:
                        valid = value == prior
                    if not valid:
                        comparison.update(status="fail", reason="numerical or axis mismatch")
        if comparison["status"] != "pass":
            evidence["status"] = "fail"
        evidence["comparisons"].append(comparison)
    path = directory / "evidence.json"
    path.write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")
    print(json.dumps(evidence, indent=2))
    print(f"Evidence: {path}")
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
