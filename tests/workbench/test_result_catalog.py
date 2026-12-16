from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/workbench"))
from isimpa_workbench.contracts import ValidationError
from isimpa_workbench.results import ResultCatalog, export_csv, read_gabe, validate_csv_export


class RecordedResultIntegrity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.raw = self.directory / "R.gabe"
        with ZipFile(ROOT / "src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj") as archive:
            name = next(n for n in archive.namelist() if n.endswith("/Receiver 1.gabe"))
            self.raw.write_bytes(archive.read(name))
        self.config = self.directory / "config.xml"
        self.config.write_text('<configuration><recepteursp><recepteur_ponctuel name="R" id="11" x="1" y="2" z="3"/></recepteursp></configuration>')
        self.snapshot = self.directory / "snapshot.json"
        self.snapshot.write_text(json.dumps({"schema_version": 1, "run_id": "captured-run", "artifacts": [
            {"relative_path": "config.xml", "sha256": self.digest(self.config)}]}))
        self.outputs = self.directory / "outputs.json"
        self.outputs.write_text(json.dumps({"run_id": "captured-run", "artifacts": [
            {"relative_path": "R.gabe", "sha256": self.digest(self.raw)}]}))

    @staticmethod
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def test_new_output_provenance_requires_both_matching_integrity_records(self):
        catalog = ResultCatalog(self.directory)
        entry, = catalog.entries
        self.assertEqual((entry.run_id, entry.provenance, entry.integrity),
                         ("captured-run", "captured", "verified"))
        self.assertEqual(catalog.load(entry.dataset_id).position, (1, 2, 3))
        self.outputs.unlink()
        self.assertEqual(catalog.load(entry.dataset_id).validity, "unverifiable")

    def test_reindexing_never_adopts_changed_spatial_context(self):
        catalog = ResultCatalog(self.directory)
        entry, = catalog.entries
        self.config.write_text(self.config.read_text().replace('x="1"', 'x="999"'))
        catalog.add_run(self.directory)
        loaded = catalog.load(entry.dataset_id)
        self.assertEqual(loaded.position, (1, 2, 3))
        self.assertEqual(loaded.validity, "modified")

    def test_raw_output_change_before_first_catalog_is_detected_against_manifest(self):
        self.raw.write_bytes(self.raw.read_bytes() + b"changed")
        entry, = ResultCatalog(self.directory).entries
        self.assertEqual(entry.integrity, "modified")

    def test_sidecar_replace_failure_restores_both_previous_export_files(self):
        data = read_gabe(self.raw)
        destination = self.directory / "exact.csv"
        export_csv(data, destination)
        sidecar = destination.with_suffix(".csv.metadata.json")
        previous = destination.read_bytes(), sidecar.read_bytes()
        from isimpa_workbench import results
        real_replace = results.os.replace
        calls = 0
        def interrupt(source, target):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("interrupted metadata rename")
            return real_replace(source, target)
        with patch.object(results.os, "replace", side_effect=interrupt):
            with self.assertRaises(OSError):
                export_csv(replace(data, run_id="changed"), destination)
        self.assertEqual((destination.read_bytes(), sidecar.read_bytes()), previous)
        self.assertEqual(validate_csv_export(destination)["run_id"], data.run_id)

    def test_external_csv_change_invalidates_its_metadata(self):
        destination = export_csv(read_gabe(self.raw), self.directory / "exact.csv")
        destination.write_bytes(destination.read_bytes() + b"modified")
        with self.assertRaises(ValidationError):
            validate_csv_export(destination)

    def test_source_changed_after_loading_cannot_be_exported_as_current_evidence(self):
        dataset = read_gabe(self.raw)
        self.raw.write_bytes(self.raw.read_bytes() + b"modified")
        with self.assertRaises(ValidationError):
            export_csv(dataset, self.directory / "exact.csv")


if __name__ == "__main__":
    unittest.main()
