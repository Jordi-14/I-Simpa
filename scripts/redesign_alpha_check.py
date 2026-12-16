#!/usr/bin/env python3
"""Exercise the real open/edit/undo/run/read/save/reopen integration gate."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/workbench"))
from isimpa_workbench.contracts import EntityKind, JobState, ResultQuery, ResultQueryController, ValueState
from isimpa_workbench.execution import JobSupervisor, prepare_run, verify_snapshot
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.results import ResultCatalog, export_csv, validate_csv_export


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=ROOT / "build/legacy/src/ctr/classicalTheory")
    parser.add_argument("--output", type=Path, default=ROOT / "build/alpha-gate")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="alpha-", dir=args.output)).resolve()
    source = ROOT / "src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj"
    original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    evidence = {"schema": 1, "date_utc": datetime.now(timezone.utc).isoformat(),
                "source_project": str(source.relative_to(ROOT)), "steps": [], "status": "pass",
                "scope": "internal integration alpha; verified historical geometry/mesh recipe"}

    def check(label, condition, details=None):
        evidence["steps"].append({"step": label, "status": "pass" if condition else "fail", "details": details})
        if not condition:
            evidence["status"] = "fail"
            raise AssertionError(label)

    try:
        doc = ProjectDocument.open(source)
        ids = {entity.ref for entity in doc.entities()}
        check("Open real existing project", bool(ids), len(ids))
        surfaces = doc.entities(EntityKind.SURFACE)[:2]
        refs = [entity.ref for entity in surfaces]
        doc.selection.set(refs)
        check("Select real surface groups through shared authority", doc.selection.items == tuple(refs))
        before = [entity.properties["idmat"].value for entity in surfaces]
        check("Mixed selection is explicit", doc.mixed_value(refs, "idmat").state == ValueState.MIXED)
        baseline, baseline_stages = prepare_run(doc, "ctr", args.engine, directory / "runs")
        material = str(before[0])
        doc.assign_material(refs, material)
        check("Atomic material assignment", all(doc.entity(ref).properties["idmat"].value == material for ref in refs), doc.commands.undo_label)
        doc.commands.undo()
        check("Undo entire assignment", [doc.entity(ref).properties["idmat"].value for ref in refs] == before)
        doc.commands.redo()
        treatment, treatment_stages = prepare_run(doc, "ctr", args.engine, directory / "runs")
        # The baseline was captured before editing and must stay unchanged.
        verify_snapshot(baseline)
        check("Frozen baseline survives later project edit", True)
        with JobSupervisor() as supervisor:
            supervisor.submit(baseline, baseline_stages)
            supervisor.submit(treatment, treatment_stages)
            baseline_state = supervisor.wait(baseline.run_id, 120)
            treatment_state = supervisor.wait(treatment.run_id, 120)
            check("Existing native engine completes both isolated runs",
                  baseline_state == treatment_state == JobState.SUCCEEDED)
            evidence["observed_events"] = [{"run_id": event.run_id, "state": event.state.value,
                                            "message": event.message} for event in supervisor.drain_events()]
        catalog = ResultCatalog(directory / "runs")
        base_entry = next(entry for entry in catalog.entries if entry.run_id == baseline.run_id and entry.label == "Receiver 1.gabe")
        treatment_entry = next(entry for entry in catalog.entries if entry.run_id == treatment.run_id and entry.label == "Receiver 1.gabe")
        base_data, treatment_data = catalog.load(base_entry.dataset_id), catalog.load(treatment_entry.dataset_id)
        check("Read actual numerical receiver result", treatment_data.columns[1].quantity.unit == "dB SPL",
              {"native_receiver_id": treatment_data.receiver_id, "position_m": treatment_data.position})
        check("Edited material reaches effective engine inputs and results",
              base_data.columns[2].values != treatment_data.columns[2].values,
              {"baseline_first_band_sabine_dB_SPL": base_data.columns[2].values[0],
               "treatment_first_band_sabine_dB_SPL": treatment_data.columns[2].values[0]})
        controller = ResultQueryController()
        generation = controller.set(ResultQuery(run_id=treatment.run_id, dataset_id=treatment_data.dataset_id,
                                                 receiver_id=treatment_data.receiver_id))
        check("Shared query accepts matching actual receiver", controller.accept(generation, treatment_data))
        export = export_csv(treatment_data, directory / "receiver.csv")
        check("Exact numerical export with integrity-bound semantics", validate_csv_export(export)["source_sha256"] == treatment_data.integrity_sha256)
        recovery = directory / "recovery.proj"
        doc.write_recovery(recovery)
        check("Recovery retains unsaved edits", doc.dirty and ProjectDocument.open(recovery).dirty)
        upgraded = directory / "upgraded.proj"
        doc.save_copy(upgraded)
        reopened = ProjectDocument.open(upgraded, resource_path=directory / "missing-installation")
        check("Save upgraded copy and reopen with stable identity", {entity.ref for entity in reopened.entities()} == ids)
        check("Saved material meaning survives missing external library",
              [reopened.entity(ref).properties["idmat"].value for ref in refs] == [material, material] and
              bool(reopened.materials()))
        check("Imported original remains byte-for-byte intact", hashlib.sha256(source.read_bytes()).hexdigest() == original_hash)
        evidence["runs"] = [{"run_id": snapshot.run_id, "directory": str(snapshot.directory),
                             "engine_sha256": snapshot.executable_sha256,
                             "frozen_artifact_count": len(snapshot.artifacts),
                             "expected_output_count": len(snapshot.expected_outputs)}
                            for snapshot in (baseline, treatment)]
    except Exception as error:
        evidence["status"] = "fail"
        evidence["error"] = str(error)
    (directory / "evidence.json").write_text(json.dumps(evidence, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    print(json.dumps(evidence, indent=2, ensure_ascii=False))
    print(f"Evidence: {directory / 'evidence.json'}")
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
