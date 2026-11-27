"""Regression facts from unmodified, historical I-Simpa project archives."""

import importlib.util
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import zipfile


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("baseline", ROOT / "scripts/redesign_baseline.py")
BASELINE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BASELINE)
TUTORIAL = ROOT / "src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj"
INDUSTRIAL = ROOT / "src/isimpa/resources/doc/tutorial/tutorial 3/Industrial.proj"
HISTORY = "instance2/report/Classical theory of reverberation/2019-06-07_11h57m58s/"


class HistoricalCorpus(unittest.TestCase):
    def test_original_project_and_output_integrity(self):
        expected = json.loads((ROOT / BASELINE.EXPECTED).read_text(encoding="utf-8"))
        self.assertEqual(BASELINE.corpus_evidence(ROOT), expected)
        self.assertEqual(len(expected["projects"]), 10)

    def test_industrial_preserves_distinct_fitting_zone_semantics(self):
        with zipfile.ZipFile(INDUSTRIAL) as archive:
            root = ET.fromstring(archive.read("instance1/projet_config.xml"))
        zones = list(root.iter("encombrement"))
        self.assertEqual(root.attrib["appversion"], "1.1.5")
        self.assertEqual([(z.attrib["eid"], z.attrib["wxid"]) for z in zones],
                         [("54", "339"), ("56", "462")])
        self.assertEqual(len(list(root.iter("volume"))), 3)
        self.assertEqual(zones[0].find("gr").attrib["facesFile"], "7541.finfo")
        self.assertEqual(zones[1].find("position[@name='ba']/p[@name='x']").attrib["value"],
                         "13,000000")
        for zone, alpha, mean_free_path in zip(zones, ["0,250000", "0,150000"],
                                              ["0,500000", "0,300000"]):
            self.assertEqual(zone.find("prop/p[@name='useforcalculation']").attrib["value"], "1")
            self.assertEqual(zone.find("absorption/p[@name='1000']/p[@name='alpha']").attrib["value"], alpha)
            self.assertEqual(zone.find("absorption/p[@name='1000']/p[@name='lambda']").attrib["value"], mean_free_path)

    def test_archived_receiver_numerical_values_and_global_row(self):
        with zipfile.ZipFile(TUTORIAL) as archive:
            table = BASELINE.fixture_gabe(archive.read(HISTORY + "Punctual receivers/Receiver 1.gabe"))
        columns = table["columns"]
        self.assertEqual(columns[0]["values"][:4], ["50 Hz", "63 Hz", "80 Hz", "100 Hz"])
        self.assertEqual(columns[0]["values"][-1], "Global")
        self.assertEqual([col["label"] for col in columns[1:]],
                         ["Direct\rdB SPL", "Total (Sabine)\rdB SPL", "Total (Eyring)\rdB SPL"])
        self.assertAlmostEqual(columns[1]["values"][0], 23.2795352935791, places=6)
        self.assertAlmostEqual(columns[2]["values"][0], 37.12917709350586, places=6)
        self.assertAlmostEqual(columns[3]["values"][-1], 67.65353393554688, places=6)

    def test_unavailable_historical_metric_is_not_zero(self):
        with zipfile.ZipFile(TUTORIAL) as archive:
            table = BASELINE.fixture_gabe(archive.read(HISTORY + "Main results.gabe"))
        for index in (1, 2, 4, 5):
            self.assertEqual(table["columns"][index]["values"][-1],
                             {"validity": "nonfinite", "raw": "nan"})

    def test_original_engine_input_fingerprint_ignores_only_run_location(self):
        with zipfile.ZipFile(TUTORIAL) as archive:
            config = archive.read(HISTORY + "config.xml")
        root = ET.fromstring(config)
        before = BASELINE.xml_fingerprint(config, portable_engine_input=True)
        root.attrib["workingdirectory"] = "/a/relocated/run/"
        moved = ET.tostring(root, encoding="utf-8")
        self.assertEqual(BASELINE.xml_fingerprint(moved, portable_engine_input=True), before)
        # Changing an effective source level must change the input evidence.
        band = root.find("sources/source/bfreq")
        band.attrib["db"] = "0"
        self.assertNotEqual(BASELINE.xml_fingerprint(ET.tostring(root), portable_engine_input=True), before)

    def test_modern_regression_fixture_and_truncated_output(self):
        data = (ROOT / "src/python_bindings/tests/retrocompat_test.gabe").read_bytes()
        table = BASELINE.fixture_gabe(data)
        self.assertEqual(table["columns"][1]["values"], [0, 19999966, 0, 2, 32, 20000000])
        self.assertEqual(table["columns"][0]["values"][0], "Particules absorbées par l'atmosphère")
        with self.assertRaises(ValueError):
            BASELINE.fixture_gabe(data[:-1])


if __name__ == "__main__":
    unittest.main()
