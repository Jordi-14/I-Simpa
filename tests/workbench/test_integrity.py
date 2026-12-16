"""Adversarial checks for scientific context and evidence-preserving I/O."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from isimpa_workbench.contracts import (Quantity, ResultColumn, ResultDataset,
                                       ResultQuery, ResultQueryController,
                                       ValidationError)
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.results import (ResultCatalog, comparison_issues,
                                      export_csv, read_gabe)


def gabe(label="SPL (dB)", values=(30.0, 40.0)):
    payload = struct.pack("<" + str(len(values)) + "f", *values)
    return (struct.pack("<iiiiB3x", 2, 20, 280, 1, 0) +
            struct.pack("<H2xiqq255sx", 50, len(values), len(payload), 4,
                        label.encode("utf-8")) + struct.pack("<i", 6) + payload)


class EvidenceIntegrity(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.raw = self.directory / "R.gabe"
        self.raw.write_bytes(gabe())

    def test_query_never_accepts_a_different_receiver(self):
        data = read_gabe(self.raw, "run", receiver_id="receiver-A")
        controller = ResultQueryController()
        generation = controller.set(ResultQuery(run_id="run", receiver_id="receiver-B"))
        self.assertFalse(controller.accept(generation, data))
        self.assertIsNone(controller.dataset)

    def test_equal_length_numeric_axes_are_not_correspondence(self):
        axis = Quantity("time", "Time", "s", "run start", weighting="none",
                        source_basis="all", receiver_domain="point", bandwidth="not applicable",
                        temporal_convention="sample center", derivation="raw", aggregation="none")
        pressure = Quantity("pressure", "Pressure", "Pa", "absolute", weighting="Z",
                            source_basis="all", receiver_domain="point", bandwidth="broadband",
                            temporal_convention="sample center", derivation="raw", aggregation="none")
        left = ResultDataset("left", "baseline", self.raw,
                             (ResultColumn("Time (s)", (0.0, 1.0), axis),
                              ResultColumn("Pressure (Pa)", (0.2, 0.4), pressure)),
                             "baseline-hash", receiver_id="receiver-A", position=(1.0, 2.0, 3.0))
        right = replace(left, dataset_id="right", run_id="candidate", receiver_id="receiver-B",
                        columns=(ResultColumn("Time (s)", (0.0, 2.0), axis), left.columns[1]))
        issues = comparison_issues(left, right, {"receiver-A": "receiver-B"})
        self.assertTrue(issues, "Different sample-time axes must prevent pointwise differences")

    def test_interrupted_export_preserves_matching_csv_and_metadata(self):
        first = read_gabe(self.raw, "baseline")
        destination = self.directory / "result.csv"
        export_csv(first, destination)
        sidecar = destination.with_suffix(".csv.metadata.json")
        old_csv, old_metadata = destination.read_bytes(), sidecar.read_bytes()
        second = replace(first, run_id="different-run", dataset_id="different-dataset")
        with patch("isimpa_workbench.results.os.replace", side_effect=OSError("interrupted replace")):
            with self.assertRaises(OSError):
                export_csv(second, destination)
        self.assertEqual(destination.read_bytes(), old_csv)
        self.assertEqual(sidecar.read_bytes(), old_metadata,
                         "A failed CSV export must not relabel the previous CSV with another run")

    def test_numerical_export_cannot_overwrite_its_raw_evidence(self):
        data = read_gabe(self.raw, "run")
        original = self.raw.read_bytes()
        with self.assertRaises(ValidationError):
            export_csv(data, self.raw)
        self.assertEqual(self.raw.read_bytes(), original)

    def test_A_weighting_alone_does_not_establish_a_pressure_reference(self):
        self.raw.write_bytes(gabe("Lw dB(A)"))
        data = read_gabe(self.raw)
        self.assertNotEqual(data.columns[0].quantity.reference, "20 µPa",
                            "A-weighted sound power is not sound pressure")

    def project_with_history(self):
        path = self.directory / "historical.proj"
        config = b'<configuration><recepteursp><recepteur_ponctuel name="R" id="11" x="1" y="2" z="3"/></recepteursp></configuration>'
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("instance/projet_config.xml", b'<projet appversion="1.4.0"><Scene eid="2"/><Core eid="0"/><Report eid="1"/></projet>')
            archive.writestr("instance/report/run/config.xml", config)
            archive.writestr("instance/report/run/R.gabe", gabe())
        return ProjectDocument.open(path)

    def test_modified_cached_configuration_cannot_rewrite_historical_receiver_context(self):
        document = self.project_with_history()
        cache = self.directory / "cache"
        first = ResultCatalog.from_document(document, cache)
        entry, = first.entries
        self.assertEqual(entry.position, (1.0, 2.0, 3.0))
        config_path = entry.path.parent / "config.xml"
        root = ET.fromstring(config_path.read_bytes())
        root.find("recepteursp/recepteur_ponctuel").set("x", "999")
        config_path.write_bytes(ET.tostring(root, encoding="utf-8"))
        refreshed = ResultCatalog.from_document(document, cache)
        restored, = refreshed.entries
        self.assertTrue(restored.position is None or restored.position == (1.0, 2.0, 3.0),
                        "Cached context changes must not be accepted as original receiver coordinates")
        if restored.position is None:
            self.assertNotEqual(restored.integrity, "verified")

    def test_unrelated_cached_output_is_not_added_to_historical_evidence(self):
        document = self.project_with_history()
        cache = self.directory / "cache"
        first = ResultCatalog.from_document(document, cache)
        entry, = first.entries
        extra = entry.path.parent / "unrelated.gabe"
        extra.write_bytes(gabe(values=(999.0, 1000.0)))
        second = ResultCatalog.from_document(document, cache)
        self.assertEqual({item.path.name for item in second.entries}, {"R.gabe"})


if __name__ == "__main__":
    unittest.main()
