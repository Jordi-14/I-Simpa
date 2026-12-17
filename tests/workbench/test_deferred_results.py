"""Archived results load through public inspection paths and remain portable."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_native_studies import call, create, material, run, ROOT
from isimpa_workbench.native_service import NativeService


class DeferredResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        folder = Path(cls.directory.name)
        service = NativeService(
            folder / "original", ROOT / "build/legacy/src/spps/spps"
        )
        try:
            project = material(service, create(service), "20%")
            project, job = run(service, project, 0.5)
            cls.run_id = job["runId"]
            cls.descriptors = call(service, "result.list", {"runId": cls.run_id})
            cls.rows = {
                d["datasetId"]: service.datasets[d["datasetId"]]["rows"]
                for d in cls.descriptors
            }
            asset = call(service, "project.save", {}, project["context"])["asset"]
            cls.file = folder / "Deferred.isimpa"
            cls.file.write_bytes(service.assets[asset["assetId"]].read_bytes())
        finally:
            service.close()

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.service = NativeService(
            Path(self.temp.name), ROOT / "build/legacy/src/spps/spps"
        )
        self.addCleanup(self.service.close)

    def open(self):
        asset = self.service.asset(self.file, "project_original")
        return call(self.service, "project.open", {"assetId": asset["assetId"]})

    def test_open_keeps_jobs_without_decoding_and_list_loads_once(self):
        with patch.object(
            self.service, "read_results", wraps=self.service.read_results
        ) as reader:
            project = self.open()
            self.assertEqual(reader.call_count, 0)
            self.assertTrue(self.service.jobs[self.run_id]["results_pending"])
            self.assertEqual(
                call(self.service, "job.get", {"jobId": self.run_id})["state"],
                "succeeded",
            )
            self.assertEqual(reader.call_count, 0)
            descriptors = call(
                self.service, "result.list", {"runId": self.run_id}, project["context"]
            )
            call(
                self.service, "result.list", {"runId": self.run_id}, project["context"]
            )
            self.assertEqual(reader.call_count, 1)
            self.assertEqual({d["datasetId"] for d in descriptors}, set(self.rows))
            for dataset_id, values in self.rows.items():
                self.assertEqual(self.service.datasets[dataset_id]["rows"], values)

    def test_open_constructs_one_consistent_project_snapshot(self):
        with patch.object(
            self.service, "snapshot", wraps=self.service.snapshot
        ) as snapshots:
            project = self.open()
            self.assertEqual(snapshots.call_count, 1)
        self.assertEqual(
            project, self.service.snapshot(project["context"]["documentId"])
        )

    def test_cached_dataset_identity_loads_its_run(self):
        self.open()
        descriptor = self.descriptors[0]
        record = self.service.datasets[descriptor["datasetId"]]
        self.assertEqual(record["rows"], self.rows[descriptor["datasetId"]])
        self.assertFalse(self.service.jobs[self.run_id]["results_pending"])

    def test_save_before_inspection_preserves_exact_values(self):
        project = self.open()
        with patch.object(
            self.service, "read_results", wraps=self.service.read_results
        ) as reader:
            saved = call(self.service, "project.save", {}, project["context"])
            self.assertEqual(reader.call_count, 0)
        project = call(
            self.service, "project.open", {"assetId": saved["asset"]["assetId"]}
        )
        descriptors = call(
            self.service, "result.list", {"runId": self.run_id}, project["context"]
        )
        for descriptor in descriptors:
            identity = descriptor["datasetId"]
            self.assertEqual(
                self.service.datasets[identity]["rows"], self.rows[identity]
            )

    def test_failed_decoding_remains_atomic_and_can_be_retried(self):
        self.open()
        job = self.service.jobs[self.run_id]
        with patch.object(
            self.service, "_read_results", side_effect=ValueError("bad result")
        ):
            with self.assertRaisesRegex(ValueError, "bad result"):
                self.service.ensure_results(job)
        self.assertTrue(job["results_pending"])
        self.assertFalse(self.service.datasets)
        self.service.ensure_results(job)
        self.assertFalse(job["results_pending"])
