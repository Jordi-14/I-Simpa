"""Independent calibrated Green-function and full application controls."""

from pathlib import Path
import sys, unittest, math, tempfile, json, time, numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src/workbench")]
from isimpa_workbench.direct_kernel import calculate, visibility, air_db_m
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.source_processing import validate
from test_native_studies import call


def processing(signal="a", **changes):
    return {
        "model": "ideal_point",
        "referenceSplDb": 80.0,
        "referenceDistanceM": 1.0,
        "idealAssumptionConfirmed": True,
        "gainDb": 0.0,
        "delayMs": 0.0,
        "polarity": 1,
        "signalId": signal,
        "signalName": signal,
        **changes,
    }


def fixture(n=1):
    return {
        "frequenciesHz": [250, 500, 750, 1000],
        "positionsM": [[1, 0, 0], [2, 0, 0]],
        "soundSpeedMs": 340.0,
        "settings": {"airAbsorption": False, "occlusion": True},
        "atmosphere": [20, 50, 101325],
        "trianglesM": [],
        "signals": [{"id": "a", "name": "A"}],
        "sources": [
            {
                "id": str(i),
                "positionM": [0, 0, 0],
                "processing": processing(),
                "emissionDelayS": 0.0,
                "signalIndex": 0,
            }
            for i in range(n)
        ],
    }


class Kernel(unittest.TestCase):
    def test_close_frequency_samples_keep_distinct_identities(self):
        from isimpa_workbench.native_direct import axis
        from isimpa_workbench.wire_contract import validate

        value = axis([1000.0, 1000.000001])
        validate(value, "BandAxis")
        self.assertNotEqual(value["bands"][0]["id"], value["bands"][1]["id"])

    def test_air_reference_and_published_rounded_values(self):
        # Independent rounded ISO 9613-1 20°C/50% RH control (dB/km).
        for f, expected in [(1000, 4.66), (4000, 29.67), (8000, 105.29)]:
            self.assertAlmostEqual(
                air_db_m(f, 20, 50, 101325) * 1000, expected, delta=0.03
            )
        d = fixture()
        d["settings"]["airAbsorption"] = True
        r = calculate(d)
        np.testing.assert_allclose(
            np.hypot(r["pressure_real"][0, 0], r["pressure_imag"][0, 0]),
            0.2,
            rtol=1e-12,
        )

    def test_separated_pair_against_scalar_complex_oracle(self):
        import cmath

        d = fixture(2)
        d["sources"][1]["positionM"] = [0, 1.3, 0]
        d["sources"][1]["processing"]["delayMs"] = 0.7
        d["sources"][1]["processing"]["gainDb"] = -2.3
        d["positionsM"] = [[x, 5, 1.2] for x in np.linspace(-4, 4, 31)]
        r = calculate(d)
        for i, point in enumerate(d["positionsM"]):
            for k, f in enumerate(d["frequenciesHz"]):
                expected = 0j
                for source in d["sources"]:
                    distance = math.dist(point, source["positionM"])
                    p = source["processing"]
                    expected += (
                        0.2
                        / distance
                        * 10 ** (p["gainDb"] / 20)
                        * cmath.exp(
                            -2j * math.pi * f * (distance / 340 + p["delayMs"] / 1000)
                        )
                    )
                self.assertAlmostEqual(
                    abs(
                        complex(
                            r["pressure_real"][0, i, k], r["pressure_imag"][0, i, k]
                        )
                        - expected
                    ),
                    0,
                    delta=1e-12,
                )

    def test_calibration_distance_phase(self):
        d = fixture()
        r = calculate(d)
        p = r["pressure_real"] + 1j * r["pressure_imag"]
        np.testing.assert_allclose(np.abs(p[0, 0]), 0.2, rtol=1e-12)
        np.testing.assert_allclose(np.abs(p[0, 1]), 0.1, rtol=1e-12)
        np.testing.assert_allclose(
            p[0, 0],
            0.2 * np.exp(-1j * 2 * np.pi * np.array(d["frequenciesHz"]) / 340),
            rtol=1e-12,
        )

    def test_coherent_and_independent_pairs(self):
        a = calculate(fixture())["total_pa2"]
        d = fixture(2)
        np.testing.assert_allclose(calculate(d)["total_pa2"], a * 4, rtol=1e-12)
        d["signals"].append({"id": "b", "name": "B"})
        d["sources"][1]["signalIndex"] = 1
        np.testing.assert_allclose(calculate(d)["total_pa2"], a * 2, rtol=1e-12)

    def test_polarity_cancellation_and_phase_mask(self):
        d = fixture(2)
        d["sources"][1]["processing"]["polarity"] = -1
        r = calculate(d)
        np.testing.assert_allclose(r["total_pa2"], 0, atol=1e-28)
        self.assertFalse(r["phase_valid"].any())

    def test_delay_notches_and_gain(self):
        d = fixture(2)
        d["sources"][1]["processing"]["delayMs"] = 2
        r = calculate(d)
        self.assertLess(r["total_pa2"][0, 0], 1e-27)
        self.assertLess(r["total_pa2"][0, 2], 1e-27)
        self.assertAlmostEqual(r["total_pa2"][0, 1], 0.16, places=12)
        d = fixture()
        d["sources"][0]["processing"]["gainDb"] = 6.020599913279624
        np.testing.assert_allclose(
            calculate(d)["total_pa2"], calculate(fixture())["total_pa2"] * 4, rtol=1e-12
        )

    def test_opaque_visibility_and_endpoint_ownership(self):
        tri = [[[0.5, -1, -1], [0.5, 1, -1], [0.5, 0, 1]]]
        self.assertEqual(
            visibility(np.array([0, 0, 0]), [[1, 0, 0], [0.2, 0, 0]], tri).tolist(),
            [False, True],
        )
        self.assertEqual(
            visibility(np.array([0, 0, 0]), [[0.5, 0, 0]], tri).tolist(), [True]
        )

    def test_reference_travel_once_and_missing_frequency(self):
        d = fixture()
        d["positionsM"] = [[2, 0, 0]]
        p = processing(
            model="complex_point",
            phaseIncludesReferenceTravel=True,
            response=[
                [
                    f,
                    0.2 * math.cos(-2 * math.pi * f / 340),
                    0.2 * math.sin(-2 * math.pi * f / 340),
                ]
                for f in d["frequenciesHz"]
            ],
        )
        d["sources"][0]["processing"] = p
        r = calculate(d)
        np.testing.assert_allclose(
            r["pressure_real"][0, 0] + 1j * r["pressure_imag"][0, 0],
            0.1 * np.exp(-1j * 2 * np.pi * np.asarray(d["frequenciesHz"]) * 2 / 340),
            rtol=1e-12,
        )
        p["response"] = p["response"][:1]
        with self.assertRaisesRegex(ValueError, "lacks"):
            calculate(d)


class Integration(unittest.TestCase):
    def test_corrupt_output_is_not_adopted_and_frozen_retry_succeeds(self):
        from isimpa_workbench.contracts import JobState

        self.edit()
        j = call(
            self.s, "workspace.run", {"method": "coherent_direct"}, self.p["context"]
        )
        deadline = time.time() + 40
        while (
            time.time() < deadline
            and self.s.supervisor.state(j["jobId"]) != JobState.SUCCEEDED
        ):
            time.sleep(0.04)
        self.assertEqual(self.s.supervisor.state(j["jobId"]), JobState.SUCCEEDED)
        output = self.s.jobs[j["jobId"]]["directory"] / "direct-results.npz"
        output.write_bytes(output.read_bytes() + b"corrupt-output-control")
        failed = call(self.s, "job.get", {"jobId": j["jobId"]})
        self.assertEqual(failed["state"], "failed")
        self.assertEqual(failed["failureCode"], "reader_invalid")
        self.assertFalse(failed["datasetIds"])
        self.assertIn("checksum", failed["message"].lower())
        replay = self.run_job(
            call(
                self.s,
                "job.retry",
                {"jobId": j["jobId"], "mode": "captured"},
                self.p["context"],
            )
        )
        self.assertEqual(replay["parentJobId"], j["jobId"])

    def test_controller_loss_recovers_verified_direct_runner(self):
        import subprocess, os

        self.s.close()
        storage = Path(self.folder.name) / "owner-loss"
        script = Path(self.folder.name) / "owner.py"
        script.write_text(
            """from pathlib import Path
import os,sys,time,json
sys.path[:0]=%r
from isimpa_workbench.native_service import NativeService
from test_native_studies import call
from test_coherent_direct import processing
s=NativeService(Path(%r),Path(%r),resume=True)
p=call(s,'project.new',{'name':'Controller loss','geometry':'empty'})
for kind,objects in [('source',[{'name':'S','positionM':[0,0,0]}]),('point_receiver',[{'name':'R','positionM':[1,0,0]}])]:p=call(s,'entity.create',{'kind':kind,'objects':objects},p['context'])
eid=next(e['ref']['entityId']for e in p['entities']if e['ref']['kind']=='source')
p=call(s,'workspace.apply',{'action':'source-processing','ids':[eid],'text':json.dumps({'sources':[{'id':eid,'processing':processing()}]})},p['context'])
j=call(s,'workspace.run',{'method':'coherent_direct'},p['context'])
directory=s.jobs[j['jobId']]['directory'];deadline=time.time()+15
while time.time()<deadline and not list((directory/'logs').glob('*-process.json')):time.sleep(.01)
os._exit(0 if list((directory/'logs').glob('*-process.json'))else 99)
"""
            % (
                [str(ROOT / "src/workbench"), str(ROOT / "tests/workbench")],
                str(storage),
                str(ROOT / "build/legacy/src/spps/spps"),
            )
        )
        result = subprocess.run(
            [sys.executable, "-B", str(script)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.s = NativeService(
            storage, ROOT / "build/legacy/src/spps/spps", resume=True
        )
        self.assertFalse(self.s.recovery_warnings, self.s.recovery_warnings)
        self.assertEqual(len(self.s.jobs), 1)
        jid = next(iter(self.s.jobs))
        deadline = time.time() + 30
        while time.time() < deadline:
            j = call(self.s, "job.get", {"jobId": jid})
            if j["state"] in ("succeeded", "failed", "interrupted"):
                break
            time.sleep(0.04)
        self.assertEqual(j["state"], "succeeded", j)
        self.assertTrue(j["datasetIds"])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.s = NativeService(
            Path(self.folder.name), ROOT / "build/legacy/src/spps/spps", resume=True
        )
        self.p = call(
            self.s,
            "project.new",
            {"name": "Channel test", "geometry": "box", "dimensionsM": [12, 9, 4]},
        )
        for kind, objects in [
            ("source", [{"name": "S", "positionM": [2, 2, 2]}]),
            ("point_receiver", [{"name": "R", "positionM": [6, 4, 1.2]}]),
        ]:
            self.p = call(
                self.s,
                "entity.create",
                {"kind": kind, "objects": objects},
                self.p["context"],
            )
        self.id = next(
            e["ref"]["entityId"]
            for e in self.p["entities"]
            if e["ref"]["kind"] == "source"
        )

    def tearDown(self):
        self.s.close()
        self.folder.cleanup()

    def edit(self, **changes):
        self.p = call(
            self.s,
            "workspace.apply",
            {
                "action": "source-processing",
                "ids": [self.id],
                "text": json.dumps(
                    {"sources": [{"id": self.id, "processing": processing(**changes)}]}
                ),
            },
            self.p["context"],
        )
        return self.p

    def run_job(self, job=None):
        job = job or call(
            self.s, "workspace.run", {"method": "coherent_direct"}, self.p["context"]
        )
        deadline = time.time() + 40
        while time.time() < deadline:
            job = call(self.s, "job.get", {"jobId": job["jobId"]})
            if job["state"] in ("succeeded", "failed", "cancelled"):
                break
            time.sleep(0.04)
        self.assertEqual(job["state"], "succeeded", job)
        return job

    def test_processing_energy_export_scenarios_and_view_persistence(self):
        from isimpa_workbench.fresh_preparation import export_config, spectrum

        doc = self.s.documents[self.p["context"]["documentId"]]
        before = spectrum(doc, doc.entity(self.id))
        self.edit(gainDb=6, delayMs=12.5, polarity=-1)
        after = spectrum(doc, doc.entity(self.id))
        self.assertTrue(all(abs(after[k] - before[k] - 6) < 1e-10 for k in before))
        config, *_ = export_config(doc)
        self.assertAlmostEqual(
            float(config.find("sources/source").get("delay")), 0.0125
        )
        base = self.p
        self.p = call(
            self.s, "scenario.duplicate", {"name": "Alternative"}, self.p["context"]
        )
        self.edit(gainDb=-3)
        self.p = call(
            self.s,
            "scenario.activate",
            {"scenarioId": base["context"]["scenarioId"]},
            self.p["context"],
        )
        self.assertEqual(
            next(
                e["sourceProcessing"]["gainDb"]
                for e in self.p["entities"]
                if e["ref"]["entityId"] == self.id
            ),
            6,
        )
        self.p = call(
            self.s,
            "workspace.apply",
            {
                "action": "direct-settings",
                "text": json.dumps(
                    {
                        "frequenciesHz": [250, 500, 750],
                        "airAbsorption": False,
                        "occlusion": True,
                    }
                ),
            },
            self.p["context"],
        )
        j = self.run_job()
        ds = call(self.s, "result.list", {"runId": j["runId"]}, self.p["context"])
        d = next(d for d in ds if d["kind"] == "complex_transfer")
        view = {
            "datasetId": d["datasetId"],
            "overlayDatasetId": None,
            "unwrap": True,
            "name": "Saved phase",
        }
        self.p = call(
            self.s,
            "workspace.apply",
            {"action": "direct-view", "text": json.dumps(view)},
            self.p["context"],
        )
        asset = call(self.s, "project.save", {}, self.p["context"])["asset"]
        opened = call(self.s, "project.open", {"assetId": asset["assetId"]})
        self.assertEqual(opened["directView"], view)
        self.assertEqual(opened["directSettings"]["frequenciesHz"], [250, 500, 750])
        self.assertEqual(len(opened["study"]["scenarios"]), 2)

    def test_frozen_retry_ignores_live_edits_and_recovery(self):
        self.edit()
        a = self.run_job()
        self.p = call(
            self.s,
            "scenario.duplicate",
            {"name": "Changed live scenario"},
            self.p["context"],
        )
        self.edit(gainDb=20)
        b = self.run_job(
            call(
                self.s,
                "job.retry",
                {"jobId": a["jobId"], "mode": "captured"},
                self.p["context"],
            )
        )
        self.assertEqual(a["capture"]["inputHash"], b["capture"]["inputHash"])
        self.assertEqual(a["capture"]["context"], b["capture"]["context"])
        self.assertEqual(a["capture"]["scenarioName"], b["capture"]["scenarioName"])
        self.assertEqual(b["parentJobId"], a["jobId"])
        self.s.close()
        self.s = NativeService(
            Path(self.folder.name), ROOT / "build/legacy/src/spps/spps", resume=True
        )
        self.assertFalse(self.s.recovery_warnings, self.s.recovery_warnings)
        self.assertEqual(self.s.jobs[a["jobId"]]["dto"]["state"], "succeeded")
        self.assertEqual(self.s.jobs[b["jobId"]]["dto"]["state"], "succeeded")

    def test_cancel_and_invalid_inputs(self):
        from test_native_studies import packet

        self.edit()
        j = call(
            self.s, "workspace.run", {"method": "coherent_direct"}, self.p["context"]
        )
        j = call(self.s, "job.cancel", {"jobId": j["jobId"]})
        deadline = time.time() + 8
        while j["state"] not in ("cancelled", "succeeded") and time.time() < deadline:
            time.sleep(0.03)
            j = call(self.s, "job.get", {"jobId": j["jobId"]})
        self.assertEqual(j["state"], "cancelled")
        self.assertFalse(j["datasetIds"])
        for value in [
            processing(gainDb=float("nan")),
            processing(polarity=0),
            processing(idealAssumptionConfirmed=False),
        ]:
            with self.assertRaises(Exception):
                validate(value)
        reply = self.s.command(
            packet(
                self.s,
                "workspace.apply",
                {
                    "action": "direct-settings",
                    "text": json.dumps(
                        {
                            "frequenciesHz": [1000, 100],
                            "airAbsorption": False,
                            "occlusion": False,
                        }
                    ),
                },
                self.p["context"],
            )
        )
        self.assertEqual(reply["status"], "error")

    def test_complex_import_retains_csv_and_unknown_phase_rejected(self):
        from isimpa_workbench.source_processing import parse_response

        csv = "frequency_hz,real_pa,imag_pa\r\n250,0.2,0\r\n500,0,-0.2\r\n"
        p = processing(
            model="complex_point",
            response=parse_response(csv),
            responseCsv=csv,
            responseName="measured.csv",
            phaseIncludesReferenceTravel=True,
        )
        self.edit(**{k: v for k, v in p.items() if k not in ("signalId", "signalName")})
        saved = call(self.s, "project.save", {}, self.p["context"])
        opened = call(self.s, "project.open", {"assetId": saved["asset"]["assetId"]})
        value = next(
            e["sourceProcessing"]
            for e in opened["entities"]
            if e["ref"]["entityId"] == self.id
        )
        self.assertEqual(value["responseCsv"], csv)
        self.assertEqual(len(value["responseSha256"]), 64)
        p.pop("phaseIncludesReferenceTravel")
        with self.assertRaisesRegex(Exception, "Declare whether"):
            validate(p)

    def test_frozen_calculation_transfer_and_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            s = NativeService(Path(folder), ROOT / "build/legacy/src/spps/spps")
            try:
                p = call(
                    s,
                    "project.new",
                    {
                        "name": "Coherent test",
                        "geometry": "box",
                        "dimensionsM": [12, 9, 4],
                    },
                )
                for kind, objects in [
                    ("source", [{"name": "S", "positionM": [2, 2, 2]}]),
                    ("point_receiver", [{"name": "R", "positionM": [6, 4, 1.2]}]),
                    (
                        "surface_receiver",
                        [
                            {
                                "name": "Map",
                                "polygonM": [[1, 1, 1.2], [11, 1, 1.2], [10, 8, 1.2]],
                                "spacingM": 1,
                            }
                        ],
                    ),
                ]:
                    p = call(
                        s,
                        "entity.create",
                        {"kind": kind, "objects": objects},
                        p["context"],
                    )
                source = next(e for e in p["entities"] if e["ref"]["kind"] == "source")
                eid = source["ref"]["entityId"]
                p = call(
                    s,
                    "workspace.apply",
                    {
                        "action": "source-processing",
                        "ids": [eid],
                        "text": json.dumps(
                            {"sources": [{"id": eid, "processing": processing()}]}
                        ),
                    },
                    p["context"],
                )
                job = call(
                    s, "workspace.run", {"method": "coherent_direct"}, p["context"]
                )
                deadline = time.time() + 40
                while time.time() < deadline:
                    job = call(s, "job.get", {"jobId": job["jobId"]})
                    if job["state"] in ("succeeded", "failed"):
                        break
                    time.sleep(0.05)
                self.assertEqual(job["state"], "succeeded", job)
                ds = call(s, "result.list", {"runId": job["runId"]}, p["context"])
                self.assertTrue(any(d["kind"] == "complex_transfer" for d in ds))
                self.assertTrue(
                    any(
                        d.get("sampling", {}).get("estimatorId")
                        == "coherent-direct-point-grid-v1"
                        for d in ds
                    )
                )
                saved = call(s, "project.save", {}, p["context"])
                opened = call(s, "project.open", {"assetId": saved["asset"]["assetId"]})
                restored = call(
                    s, "result.list", {"runId": job["runId"]}, opened["context"]
                )
                self.assertEqual(
                    [d["datasetId"] for d in ds], [d["datasetId"] for d in restored]
                )
            finally:
                s.close()


if __name__ == "__main__":
    unittest.main()
