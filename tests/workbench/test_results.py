from __future__ import annotations

import csv
from dataclasses import replace
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/workbench"))
from isimpa_workbench.contracts import ResultQuery, ResultQueryController, ValidationError
from isimpa_workbench.results import comparison_issues, export_csv, read_csbin, read_gabe


class LegacyResults(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "receiver.gabe"
        with ZipFile(ROOT / "src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj") as archive:
            member = next(n for n in archive.namelist() if n.endswith("/Receiver 1.gabe"))
            self.path.write_bytes(archive.read(member))

    def test_original_receiver_values_and_exact_export(self):
        result = read_gabe(self.path, "run-1", receiver_id="1", position=(3, 7, 1.8))
        self.assertEqual(result.columns[0].values[0], "50 Hz")
        self.assertEqual(result.columns[1].values[0], 23.2795352935791)
        self.assertEqual(result.columns[1].quantity.unit, "dB SPL")
        destination = Path(self.tmp.name) / "exact.csv"
        export_csv(result, destination)
        with destination.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.reader(stream))
        self.assertEqual(float(rows[1][1]), result.columns[1].values[0])
        metadata = json.loads(destination.with_suffix(".csv.metadata.json").read_text())
        self.assertEqual(metadata["source_sha256"], result.integrity_sha256)
        self.assertEqual(metadata["interpolation"], "none")

    def test_nan_is_unavailable_and_remains_empty_in_csv(self):
        with ZipFile(ROOT / "src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj") as archive:
            member = next(n for n in archive.namelist() if n.endswith("/Main results.gabe"))
            self.path.write_bytes(archive.read(member))
        result = read_gabe(self.path)
        self.assertIsNone(result.columns[1].values[-1])
        self.assertIn("unavailable", result.validity)

    def test_truncated_and_unknown_versions_are_rejected(self):
        raw = self.path.read_bytes()
        for data in (raw[:10], raw[:-1], struct.pack("<i", 200) + raw[4:]):
            self.path.write_bytes(data)
            with self.assertRaises(ValidationError):
                read_gabe(self.path)

    def test_legacy_cp1252_and_integer_table(self):
        dataset = read_gabe(ROOT / "src/python_bindings/tests/retrocompat_test.gabe")
        self.assertIn("é", dataset.columns[0].values[1])
        self.assertEqual(list(dataset.columns[1].values), [0, 19999966, 0, 2, 32, 20000000])

    def test_original_surface_receiver_spatial_and_time_axes(self):
        dataset = read_csbin(ROOT / "src/python_bindings/tests/rs_cut.csbin")
        self.assertEqual(len(dataset.faces), 1248)
        self.assertEqual(dataset.faces[0].receiver_id, "920")
        self.assertEqual(dataset.faces[0].receiver_name, "Récepteur coupe")
        self.assertGreater(len(dataset.nodes), 0)
        self.assertGreater(dataset.time_step_s, 0)

    def test_query_generation_rejects_old_run_and_old_dataset(self):
        result = read_gabe(self.path, "run-1")
        controller = ResultQueryController()
        old = controller.set(ResultQuery(run_id="run-1", dataset_id=result.dataset_id))
        current = controller.set(ResultQuery(run_id="run-2", dataset_id="other"))
        self.assertFalse(controller.accept(old, result))
        self.assertFalse(controller.accept(current, result))
        self.assertTrue(controller.accept(current, replace(result, run_id="run-2", dataset_id="other")))

    def test_comparison_refuses_unknown_meaning_even_with_same_names(self):
        result = read_gabe(self.path, "run-1")
        issues = comparison_issues(result, result)
        self.assertTrue(any("correspondence" in item for item in issues))
        self.assertTrue(any("Unknown" in item for item in issues))


if __name__ == "__main__":
    unittest.main()
