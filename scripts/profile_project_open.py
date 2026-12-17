#!/usr/bin/env python3
"""Measure project intake and selected-run decoding in isolated local storage."""

import argparse
import cProfile
import hashlib
import json
from pathlib import Path
import pstats
import shutil
import sys
import tempfile
import time
import uuid
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/workbench"))
from isimpa_workbench.native_service import NativeService


def call(service, operation, arguments, context=None):
    command = {
        "protocol": "isimpa.workbench/1",
        "kind": "command",
        "sessionId": service.session_id,
        "requestId": str(uuid.uuid4()),
        "op": operation,
        "args": arguments,
    }
    if context:
        command["context"] = context
    reply = service.command(command)
    if reply["status"] != "ok":
        raise RuntimeError(reply["error"])
    return reply["result"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--plain", action="store_true", help="Measure without profiler instrumentation"
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    original = hashlib.sha256(args.source.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(
        prefix="isimpa-open-", dir=ROOT / "build"
    ) as folder:
        service = NativeService(
            Path(folder), ROOT / "build/legacy/src/spps/spps", resume=True
        )
        try:
            asset = service.asset(args.source, "project_original")
            profile = cProfile.Profile()
            with patch.object(
                service, "read_results", wraps=service.read_results
            ) as reader:
                start = time.perf_counter()
                if not args.plain:
                    profile.enable()
                project = call(service, "project.open", {"assetId": asset["assetId"]})
                if not args.plain:
                    profile.disable()
                elapsed = time.perf_counter() - start
                report = {
                    "openSeconds": elapsed,
                    "decodedRunsDuringOpen": reader.call_count,
                    "registeredRuns": len(service.jobs),
                    "entities": len(project["entities"]),
                }
                assert reader.call_count == 0
                selected = next(
                    j
                    for j in reversed(list(service.jobs.values()))
                    if j.get("results_pending")
                )
                frozen = args.output / "frozen-input" / selected["dto"]["runId"]
                if not frozen.exists():
                    frozen.parent.mkdir(exist_ok=True)
                    shutil.copytree(selected["directory"], frozen)
                report["frozenInput"] = str(frozen.resolve())
                start = time.perf_counter()
                descriptors = call(
                    service,
                    "result.list",
                    {"runId": selected["dto"]["runId"]},
                    project["context"],
                )
                report.update(
                    firstRunDecodeSeconds=time.perf_counter() - start,
                    decodedRunsAfterInspection=reader.call_count,
                    selectedRunId=selected["dto"]["runId"],
                    selectedDatasets=len(descriptors),
                )
                assert reader.call_count == 1
                first = {
                    d["datasetId"]: d.get("values", {}).get("sha256")
                    for d in descriptors
                }
                start = time.perf_counter()
                again = call(
                    service,
                    "result.list",
                    {"runId": selected["dto"]["runId"]},
                    project["context"],
                )
                report["cachedRunQuerySeconds"] = time.perf_counter() - start
                assert first == {
                    d["datasetId"]: d.get("values", {}).get("sha256") for d in again
                }
                assert reader.call_count == 1
            report.update(
                sourceSha256=original,
                sourceUnchanged=hashlib.sha256(args.source.read_bytes()).hexdigest()
                == original,
                passed=True,
                profileOverheadIncluded=not args.plain,
            )
            if not args.plain:
                profile.dump_stats(args.output / "open.pstats")
                with (args.output / "profile.txt").open("w") as stream:
                    pstats.Stats(profile, stream=stream).sort_stats(
                        "cumulative"
                    ).print_stats(30)
            (args.output / "performance.json").write_text(
                json.dumps(report, indent=2) + "\n"
            )
            print(json.dumps(report, indent=2), flush=True)
        finally:
            service.close()


if __name__ == "__main__":
    main()
