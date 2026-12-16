"""Observed process failures, frozen contexts and real legacy-engine bindings."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/workbench"))

from isimpa_workbench.contracts import (ArtifactRecord, EntityKind, JobState,
                                      ProcessStage, RunSnapshot, ValidationError)
from isimpa_workbench.execution import (JobSupervisor, original_engine_status,
                                       prepare_run, verify_snapshot)
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.results import read_csbin, read_gabe


TUTORIAL = ROOT / "src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj"
ENGINE = ROOT / "build/legacy/src/ctr/classicalTheory"
SPPS = ROOT / "build/legacy/src/spps/spps"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture(root: Path, processes: list[tuple[JobState, str, tuple[str, ...]]],
            expected: tuple[str, ...] = ("result.txt",), value: str = "frozen"
            ) -> tuple[RunSnapshot, tuple[ProcessStage, ...]]:
    """Controlled real child processes, captured exactly as run input artifacts."""
    run_id = str(uuid.uuid4())
    directory = root.resolve() / run_id
    directory.mkdir()
    executable = directory / ("python.exe" if sys.platform == "win32" else "python")
    shutil.copy2(sys.executable, executable)
    if sys.platform=='darwin':
        # Freeze the locally signed fixture bytes, as the shipped app does for
        # its native tools; avoid revalidating copied Developer-ID launchers.
        subprocess.run(['codesign','--force','--sign','-',str(executable)],check=True,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    (directory / "input.txt").write_text(value)
    stages = []
    for index, (state, script, outputs) in enumerate(processes):
        path = directory / f"stage-{index}.py"
        path.write_text("from pathlib import Path\nimport os, sys, time\n" + script)
        stages.append(ProcessStage(state, (str(executable), str(path)), outputs))
    artifacts = tuple(ArtifactRecord(path.name, digest(path), path.stat().st_size)
                      for path in sorted(directory.iterdir()))
    snapshot = RunSnapshot(run_id, "fixture-project", "fixture-scenario", directory,
                           "fixture", executable, digest(executable), artifacts,
                           expected, "2026-11-27T00:00:00+00:00")
    return snapshot, tuple(stages)


class ObservedExecution(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.storage = Path(self.temporary.name)
        self.jobs = JobSupervisor()
        self.addCleanup(self.jobs.close)

    def run_fixture(self, processes, expected=("result.txt",)):
        snapshot, stages = fixture(self.storage, processes, expected)
        self.jobs.submit(snapshot, stages)
        state = self.jobs.wait(snapshot.run_id, 10)
        self.assertIsNotNone(state, "Fixture child process did not terminate")
        return snapshot, state

    def test_meshing_failure_stops_engine_path(self):
        snapshot, state = self.run_fixture([
            (JobState.MESHING, "print('invalid geometry', file=sys.stderr)\nsys.exit(7)\n", ("mesh.mbin",)),
            (JobState.RUNNING, "Path('result.txt').write_text('must never run')\n", ("result.txt",)),
        ])
        self.assertEqual(state, JobState.FAILED)
        self.assertFalse((snapshot.directory / "result.txt").exists())
        self.assertIn("invalid geometry", (snapshot.directory / "logs/00-meshing.stderr.log").read_text())
        events = self.jobs.drain_events()
        self.assertNotIn(JobState.RUNNING, [event.state for event in events])
        self.assertNotIn(JobState.SUCCEEDED, [event.state for event in events])

    def test_engine_failure_cannot_succeed_with_partial_output(self):
        snapshot, state = self.run_fixture([
            (JobState.RUNNING, "Path('result.txt').write_text('partial')\nsys.exit(9)\n", ("result.txt",))])
        self.assertEqual(state, JobState.FAILED)
        self.assertEqual((snapshot.directory / "result.txt").read_text(), "partial")
        self.assertFalse((snapshot.directory / "outputs.json").exists())

    def test_exit_zero_without_expected_output_is_failure(self):
        _, state = self.run_fixture([(JobState.RUNNING, "print('no output written')\n", ("result.txt",))])
        self.assertEqual(state, JobState.FAILED)

    def test_empty_final_output_cannot_succeed_without_stage_output_declaration(self):
        _, state = self.run_fixture([(JobState.RUNNING, "Path('result.txt').touch()\n", ())])
        self.assertEqual(state, JobState.FAILED)

    def test_nonempty_corrupt_acoustic_output_is_failure(self):
        _, state = self.run_fixture([
            (JobState.RUNNING, "Path('result.gabe').write_bytes(b'not an acoustic table')\n", ("result.gabe",))],
            ("result.gabe",))
        self.assertEqual(state, JobState.FAILED)

    def test_tampered_frozen_input_prevents_launch(self):
        snapshot, stages = fixture(self.storage, [
            (JobState.RUNNING, "Path('result.txt').write_text('must never run')\n", ("result.txt",))])
        (snapshot.directory / "input.txt").write_text("tampered")
        self.jobs.submit(snapshot, stages)
        self.assertEqual(self.jobs.wait(snapshot.run_id, 10), JobState.FAILED)
        self.assertFalse((snapshot.directory / "result.txt").exists())

    def test_engine_mutating_its_input_is_detected(self):
        _, state = self.run_fixture([(JobState.RUNNING,
            "Path('input.txt').write_text('changed')\nPath('result.txt').write_text('partial')\n", ("result.txt",))])
        self.assertEqual(state, JobState.FAILED)

    def test_existing_output_is_not_accepted_as_new_evidence(self):
        snapshot, stages = fixture(self.storage, [(JobState.RUNNING, "pass\n", ("result.txt",))])
        (snapshot.directory / "result.txt").write_text("stale")
        self.jobs.submit(snapshot, stages)
        self.assertEqual(self.jobs.wait(snapshot.run_id, 10), JobState.FAILED)

    def test_cancellation_terminates_active_process_and_allows_fresh_run(self):
        snapshot, stages = fixture(self.storage, [(JobState.RUNNING,
            "Path('started').write_text('yes')\ntime.sleep(20)\nPath('result.txt').write_text('too late')\n",
            ("result.txt",))])
        self.jobs.submit(snapshot, stages)
        deadline = time.monotonic() + 5
        while not (snapshot.directory / "started").exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertTrue((snapshot.directory / "started").exists())
        self.jobs.cancel(snapshot.run_id)
        self.assertEqual(self.jobs.wait(snapshot.run_id, 5), JobState.CANCELLED)
        self.assertFalse((snapshot.directory / "result.txt").exists())
        _, next_state = self.run_fixture([(JobState.RUNNING,
            "Path('result.txt').write_text('new run')\n", ("result.txt",))])
        self.assertEqual(next_state, JobState.SUCCEEDED)
        with self.assertRaises(ValidationError):
            self.jobs.submit(snapshot, stages)

    def test_queued_cancellation_does_not_launch_child(self):
        first, stages = fixture(self.storage, [(JobState.RUNNING,
            "time.sleep(0.3)\nPath('result.txt').write_text('first')\n", ("result.txt",))])
        second, second_stages = fixture(self.storage, [(JobState.RUNNING,
            "Path('result.txt').write_text('must never run')\n", ("result.txt",))])
        self.jobs.submit(first, stages)
        self.jobs.submit(second, second_stages)
        self.jobs.cancel(second.run_id)
        self.assertEqual(self.jobs.wait(second.run_id, 1), JobState.CANCELLED)
        self.assertEqual(self.jobs.wait(first.run_id, 10), JobState.SUCCEEDED)
        self.assertFalse((second.directory / "result.txt").exists())

    def test_queue_uses_independent_inputs_working_directories_and_one_active_process(self):
        snapshots = []
        script = "time.sleep(0.1)\nPath('result.txt').write_text(Path('input.txt').read_text() + ':' + str(Path.cwd()))\n"
        for value in ("study A", "study B"):
            snapshot, stages = fixture(self.storage, [(JobState.RUNNING, script, ("result.txt",))], value=value)
            self.jobs.submit(snapshot, stages)
            snapshots.append(snapshot)
        for snapshot, value in zip(snapshots, ("study A", "study B")):
            self.assertEqual(self.jobs.wait(snapshot.run_id, 10), JobState.SUCCEEDED)
            self.assertEqual((snapshot.directory / "result.txt").read_text(), value + ":" + str(snapshot.directory))
        events = self.jobs.drain_events()
        first_succeeded = next(i for i, event in enumerate(events)
                               if event.run_id == snapshots[0].run_id and event.state == JobState.SUCCEEDED)
        second_running = next(i for i, event in enumerate(events)
                              if event.run_id == snapshots[1].run_id and event.state == JobState.RUNNING)
        self.assertLess(first_succeeded, second_running)

    def test_restart_marks_persisted_active_state_interrupted(self):
        directory = self.storage / "crashed-run"
        directory.mkdir()
        (directory / "job.json").write_text(json.dumps({"run_id": "crashed-run", "state": "running"}))
        (directory / "partial-output.txt").write_text("retained")
        with JobSupervisor(self.storage) as restarted:
            self.assertEqual(restarted.state("crashed-run"), JobState.INTERRUPTED)
            self.assertEqual(restarted.wait("crashed-run", 0), JobState.INTERRUPTED)
        self.assertEqual((directory / "partial-output.txt").read_text(), "retained")

    def test_artifact_path_cannot_escape_run(self):
        snapshot, stages = fixture(self.storage, [(JobState.RUNNING, "pass\n", ())])
        snapshot = replace(snapshot, artifacts=snapshot.artifacts + (ArtifactRecord("../outside", "x", 1),))
        self.jobs.submit(snapshot, stages)
        self.assertEqual(self.jobs.wait(snapshot.run_id, 10), JobState.FAILED)


@unittest.skipUnless(ENGINE.is_file(), "Build the real legacy classicalTheory engine first")
class RealLegacyBindings(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.storage = Path(self.temporary.name)
        self.document = ProjectDocument.open(TUTORIAL)

    def prepare(self):
        return prepare_run(self.document, "ctr", ENGINE, self.storage)

    def test_native_ctr_material_assignment_undo_and_frozen_inputs(self):
        surfaces = self.document.entities(EntityKind.SURFACE)
        baseline, baseline_stages = self.prepare()
        material = next(m for m in self.document.materials() if m.native_key == "25")
        ceiling = next(e for e in surfaces if e.label == "Ceiling")
        self.document.assign_material([ceiling.ref.entity_id], material.ref.entity_id)
        edited, edited_stages = self.prepare()
        with JobSupervisor() as jobs:
            for snapshot, stages in ((baseline, baseline_stages), (edited, edited_stages)):
                jobs.submit(snapshot, stages)
            # Change the live project after queueing both frozen configurations.
            self.document.commands.undo()
            self.assertEqual(str(self.document.entity(ceiling.ref.entity_id).properties["idmat"].value), "21")
            self.assertEqual(jobs.wait(baseline.run_id, 30), JobState.SUCCEEDED)
            self.assertEqual(jobs.wait(edited.run_id, 30), JobState.SUCCEEDED)
        verify_snapshot(baseline)
        verify_snapshot(edited)
        old = read_gabe(baseline.directory / "Main results.gabe", run_id=baseline.run_id)
        new = read_gabe(edited.directory / "Main results.gabe", run_id=edited.run_id)
        # Less ceiling absorption increases the original solver's decay time.
        self.assertGreater(new.columns[2].values[0], old.columns[2].values[0])
        self.assertNotEqual(digest(edited.directory / "mesh.cbin"), digest(baseline.directory / "mesh.cbin"))
        self.assertEqual(digest(edited.directory / "tetramesh.mbin"), digest(baseline.directory / "tetramesh.mbin"))
        self.assertEqual(len(json.loads((edited.directory / "outputs.json").read_text())["artifacts"]), 87)
        identities = json.loads((edited.directory / "entity-map.json").read_text())
        for receiver in self.document.entities(EntityKind.SURFACE_RECEIVER):
            self.assertEqual(identities["surface_receivers"][receiver.native_key], receiver.ref.entity_id)

    def test_static_library_material_absent_from_historical_recipe_is_exported(self):
        surface = self.document.entities(EntityKind.SURFACE)[0]
        material = next(m for m in self.document.materials() if m.native_key == "20")
        self.document.assign_material([surface.ref.entity_id], material.ref.entity_id)
        snapshot, _ = self.prepare()
        config = ET.parse(snapshot.directory / "config.xml").getroot()
        definition = config.find("surface_absorption_enum/type_surface[@id='20']")
        self.assertIsNotNone(definition)
        self.assertEqual(len(definition.findall("bfreq")), 27)
        self.assertEqual(float(definition.find("bfreq[@freq='1000']").attrib["absorb"]), 0.4)

    def test_current_source_coordinates_and_method_band_selection_are_frozen(self):
        source = self.document.entities(EntityKind.SOURCE)[0]
        self.document.set_property([source.ref.entity_id], "position.x", 2.0)
        method = next(entity for entity in self.document.entities(EntityKind.METHOD)
                      if self.document.node_for(entity.ref.entity_id).tag == "tc")
        self.document.set_property([method.ref.entity_id], "bands.50", False)
        snapshot, _ = self.prepare()
        config = ET.parse(snapshot.directory / "config.xml").getroot()
        self.assertEqual(float(config.find("sources/source").attrib["x"]), 2.0)
        self.assertEqual(config.find("simulation/freq_enum/bfreq[@freq='50']").attrib["docalc"], "0")
        self.document.set_property([source.ref.entity_id], "position.x", 4.0)
        self.assertEqual(float(ET.parse(snapshot.directory / "config.xml").find("sources/source").attrib["x"]), 2.0)

    def test_changed_geometry_recipe_is_refused(self):
        # Controlled corruption of the authoritative adapter projection, modelling
        # a topology replacement that cannot reuse an old tetrahedral mesh.
        geometry = self.document.geometry()
        vertices = list(geometry.vertices)
        vertices[0] = (vertices[0][0] + 1, *vertices[0][1:])
        self.document._geometry = replace(geometry, vertices=tuple(vertices))
        with self.assertRaisesRegex(ValidationError, "No verified historical mesh"):
            self.prepare()

    def test_original_executable_change_is_disclosed_and_does_not_mutate_frozen_executable(self):
        source = self.storage / "original-engine"
        shutil.copy2(ENGINE, source)
        snapshot, _ = prepare_run(self.document, "ctr", source, self.storage)
        self.assertEqual(original_engine_status(snapshot), "unchanged")
        source.write_bytes(b"changed executable identity")
        self.assertEqual(original_engine_status(snapshot), "changed")
        verify_snapshot(snapshot)

    def test_save_reopen_of_supported_source_coordinate_edit_can_prepare_again(self):
        source = self.document.entities(EntityKind.SOURCE)[0]
        self.document.set_property([source.ref.entity_id], "position.x", 2.0)
        upgraded = self.storage / "coordinate-edit.proj"
        self.document.save_copy(upgraded)
        reopened = ProjectDocument.open(upgraded)
        snapshot, _ = prepare_run(reopened, "ctr", ENGINE, self.storage)
        config = ET.parse(snapshot.directory / "config.xml").getroot()
        self.assertEqual(float(config.find("sources/source").attrib["x"]), 2.0)

    @unittest.skipUnless(SPPS.is_file(), "Build the real legacy SPPS engine first")
    def test_native_spps_smoke_uses_live_settings_and_validates_actual_outputs(self):
        method = next(entity for entity in self.document.entities(EntityKind.METHOD)
                      if self.document.node_for(entity.ref.entity_id).tag == "spps")
        for key in method.properties:
            if key.startswith("bands."):
                self.document.set_property([method.ref.entity_id], key, key == "bands.1000")
        for key, value in (("nbparticules", 1000), ("duree_simulation", 0.05), ("pasdetemps", 0.01)):
            self.document.set_property([method.ref.entity_id], key, value)
        snapshot, stages = prepare_run(self.document, "spps", SPPS, self.storage)
        with JobSupervisor() as jobs:
            jobs.submit(snapshot, stages)
            self.assertEqual(jobs.wait(snapshot.run_id, 30), JobState.SUCCEEDED)
        statistics = read_gabe(snapshot.directory / "SPPS particle statistics.gabe", snapshot.run_id)
        self.assertEqual(statistics.columns[1].label, "1000 Hz")
        self.assertEqual(statistics.columns[1].values[-1], 1000)
        point = read_gabe(snapshot.directory / "Punctual receivers/Receiver 1/Sound level.recp", snapshot.run_id)
        self.assertEqual(point.columns[1].label, "1000 Hz")
        self.assertEqual(len(point.columns[1].values), 5)
        surface = read_csbin(snapshot.directory / "Surface receiver/1000 Hz/Sound level.csbin", snapshot.run_id)
        self.assertEqual(surface.time_count, 5)
        self.assertAlmostEqual(surface.time_step_s, 0.01, places=7)
        records = json.loads((snapshot.directory / "outputs.json").read_text())["artifacts"]
        captured = {record["relative_path"] for record in records}
        self.assertTrue(set(snapshot.expected_outputs) <= captured)
        self.assertIn("Punctual receivers/Receiver 1/Advanced sound level.gap", captured)
        self.assertIn("Punctual receivers/Receiver 1/Sound level per source.recps", captured)
        self.assertIn("Intensity animation/1000 Hz/Intensity.rpi", captured)
        verify_snapshot(snapshot)


if __name__ == "__main__":
    unittest.main()
