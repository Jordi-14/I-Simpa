from pathlib import Path
import copy, json, math, sys, tempfile, time, unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src/workbench")]
from isimpa_workbench.early_kernel import calculate
from isimpa_workbench.native_service import NativeService
from test_native_studies import call, definition
from test_coherent_direct import processing
from types import SimpleNamespace as NS
from unittest.mock import patch
from isimpa_workbench.early_geometry import patches, coefficient, validate_settings
from isimpa_workbench.contracts import ValidationError


def physical_patches(triangles, ids=None, material_by_id=None, options=None):
    ids = ids or ["wall"] * len(triangles)
    materials = [
        NS(
            native_key="1",
            label="Rigid",
            ref=NS(entity_id="m1"),
            properties={"1000.absorb": NS(value=0.0)},
        ),
        NS(
            native_key="2",
            label="Absorber",
            ref=NS(entity_id="m2"),
            properties={"1000.absorb": NS(value=0.75)},
        ),
    ]
    g = NS(
        vertices=[p for t in triangles for p in t],
        faces=[
            NS(vertices=(3 * i, 3 * i + 1, 3 * i + 2), entity_id=eid)
            for i, eid in enumerate(ids)
        ],
    )

    class Doc:
        def materials(self):
            return materials

        def entity(self, eid):
            return NS(
                label=eid,
                properties={"idmat": NS(value=(material_by_id or {}).get(eid, "1"))},
            )

        def node_for(self, eid):
            return {"{urn:isimpa:workbench:1}group_path": "Reflectors"}

    with patch("isimpa_workbench.native_surface_state.active_geometry", return_value=g):
        return patches(
            Doc(), {"frequenciesHz": [250, 1000]}, options or fixture()["earlySettings"]
        )[0]


class PhysicalGeometry(unittest.TestCase):
    def test_retessellation_winding_and_coincident_faces_do_not_duplicate_paths(self):
        q = [[0, -10, -10], [0, 10, -10], [0, 10, 10], [0, -10, 10]]
        simple = [[q[i] for i in t] for t in [(0, 1, 2), (0, 2, 3)]]
        refined = [[q[i], q[(i + 1) % 4], [0, 0, 0]] for i in range(4)]
        configurations = [simple, refined, [t[::-1] for t in refined], simple + simple]
        found = []
        for triangles in configurations:
            d = fixture()
            d["patches"] = physical_patches(triangles)
            d["trianglesM"] = triangles
            self.assertEqual(len(d["patches"]), 1)
            r, b = calculate(d)
            self.assertEqual(sum(p["order"] == 1 for p in b["paths"]), 1)
            found.append((d["patches"][0]["id"], r["reflected_total_pa2"]))
        self.assertEqual(len({p[0] for p in found}), 1)
        for _, power in found:
            np.testing.assert_allclose(power, found[0][1], rtol=1e-12)

    def test_coplanar_face_ownership_survives_union_and_disconnected_patches(self):
        a = [[[0, -2, -2], [0, 0, -2], [0, 0, 2]], [[0, -2, -2], [0, 0, 2], [0, -2, 2]]]
        b = [[[0, 0, -2], [0, 2, -2], [0, 2, 2]], [[0, 0, -2], [0, 2, 2], [0, 0, 2]]]
        far = [
            [[0, 10, 10], [0, 12, 10], [0, 12, 12]],
            [[0, 10, 10], [0, 12, 12], [0, 10, 12]],
        ]
        p = physical_patches(a + b + far, ["a", "a", "b", "b", "c", "c"])
        self.assertEqual(len(p), 2)
        near = next(x for x in p if len(x["faces"]) == 4)
        self.assertEqual({f["id"] for f in near["faces"]}, {"a", "b"})
        self.assertAlmostEqual(near["areaM2"], 16)

    def test_conflicting_coincident_boundaries_fail_but_touching_materials_work(self):
        a = [[[0, -2, -2], [0, 0, -2], [0, 0, 2]]]
        opt = {**fixture()["earlySettings"], "boundaryModel": "absorption-zero-phase"}
        with self.assertRaisesRegex(ValidationError, "Overlapping coplanar"):
            physical_patches(a + a, ["a", "b"], {"b": "2"}, opt)
        adjacent = [[[0, 0, -2], [0, 2, -2], [0, 0, 2]]]
        self.assertEqual(
            len(physical_patches(a + adjacent, ["a", "b"], {"b": "2"}, opt)), 2
        )

    def test_exact_complex_csv_passivity_and_side_ambiguity(self):
        opt = fixture()["earlySettings"]
        csv = "frequency_hz,real,imaginary\n250,0,0.5\n1000,-1,0\n"
        response = dict(
            materialId="m",
            side="front",
            name="Measured",
            csv=csv,
            rows=[[250, 0, 0.5], [1000, -1, 0]],
        )
        opt["responses"] = [response]
        validate_settings(opt)
        material = NS(label="M", ref=NS(entity_id="m"))
        c, provenance = coefficient(material, "front", [250, 1000], opt)
        self.assertEqual(c, [[0, 0.5], [-1, 0]])
        self.assertEqual(provenance["model"], "complex-pressure")
        self.assertEqual(
            coefficient(material, "rear", [250, 1000], opt)[0], [[1, 0], [1, 0]]
        )
        with self.assertRaisesRegex(ValidationError, "lacks a selected frequency"):
            coefficient(material, "front", [500], opt)
        opt["responses"].append({**response, "side": "both"})
        with self.assertRaisesRegex(ValidationError, "overlapping side"):
            coefficient(material, "front", [250], opt)
        opt["responses"] = [
            {
                **response,
                "csv": csv.replace("0,0.5", "0,1.1"),
                "rows": [[250, 0, 1.1], [1000, -1, 0]],
            }
        ]
        with self.assertRaisesRegex(ValidationError, "passive"):
            validate_settings(opt)


def plane(holes=()):
    q = [[-10, -10], [10, -10], [10, 10], [-10, 10]]
    faces = [
        dict(
            id="wall",
            name="Wall",
            group="Reflectors",
            material="Rigid",
            index=i,
            uv=[q[j] for j in t],
            points=[[0, *q[j]] for j in t],
        )
        for i, t in enumerate([(0, 1, 2), (0, 2, 3)])
    ]
    return dict(
        id="patch-wall",
        normal=[1, 0, 0],
        distance=0.0,
        u=[0, 1, 0],
        v=[0, 0, 1],
        front=[[1, 0], [1, 0]],
        rear=[[1, 0], [1, 0]],
        rings=[q, *holes],
        faces=faces,
        areaM2=400,
        provenance=[{"model": "rigid"}],
    )


def fixture():
    patch = plane()
    return dict(
        sources=[
            dict(
                id="source",
                name="S",
                positionM=[2, 0, 1.5],
                emissionDelayS=0.0,
                signalIndex=0,
                processing=processing("a"),
            )
        ],
        signals=[dict(id="a", name="A")],
        positionsM=[[2, 3, 1.5]],
        frequenciesHz=[250, 1000],
        settings=dict(airAbsorption=False, occlusion=True),
        earlySettings=dict(
            boundaryModel="rigid",
            assumptionConfirmed=True,
            maxPathMs=250.0,
            responses=[],
        ),
        soundSpeedMs=340.0,
        atmosphere=[20, 50, 101325],
        receivers=[
            dict(
                id="receiver",
                name="R",
                kind="point",
                count=1,
                start=0,
                group="Listeners",
            )
        ],
        patches=[patch],
        surfaceContext=patch["faces"],
        trianglesM=[f["points"] for f in patch["faces"]],
    )


class Kernel(unittest.TestCase):
    def test_rigid_plane_independent_mirror_solution(self):
        import cmath

        data = fixture()
        r, b = calculate(data)
        paths = [p for p in b["paths"] if p["order"] == 1]
        self.assertEqual(len(paths), 1)
        p = paths[0]
        self.assertAlmostEqual(p["lengthM"], 5, places=10)
        np.testing.assert_allclose(p["pointsM"][1], [0, 1.5, 1.5], atol=1e-10)
        self.assertAlmostEqual(p["arrivalS"], 5 / 340, places=12)
        expected = np.array(
            [
                0.04 * cmath.exp(-2j * math.pi * f * 5 / 340)
                for f in data["frequenciesHz"]
            ]
        )
        actual = (
            r["reflected_pressure_real"][0, 0] + 1j * r["reflected_pressure_imag"][0, 0]
        )
        np.testing.assert_allclose(actual, expected, rtol=1e-10, atol=1e-12)
        direct = np.array(
            [
                0.2 / 3 * cmath.exp(-2j * math.pi * f * 3 / 340)
                for f in data["frequenciesHz"]
            ]
        )
        np.testing.assert_allclose(
            r["early_total_pa2"][0], abs(expected + direct) ** 2, rtol=1e-10
        )

    def test_complex_coefficient_and_two_sides(self):
        d = fixture()
        d["patches"][0]["front"] = [[0, 0.5], [0, 0.5]]
        r, p = calculate(d)
        expected = (
            0.02 * np.exp(-2j * np.pi * np.array(d["frequenciesHz"]) * 5 / 340) * 1j
        )
        np.testing.assert_allclose(
            r["reflected_pressure_real"][0, 0]
            + 1j * r["reflected_pressure_imag"][0, 0],
            expected,
            atol=1e-12,
        )
        d["sources"][0]["positionM"][0] = -2
        d["positionsM"][0][0] = -2
        d["patches"][0]["rear"] = [[-1, 0], [-1, 0]]
        r, p = calculate(d)
        np.testing.assert_allclose(
            r["reflected_pressure_real"][0, 0]
            + 1j * r["reflected_pressure_imag"][0, 0],
            -0.04 * np.exp(-2j * np.pi * np.array(d["frequenciesHz"]) * 5 / 340),
            atol=1e-12,
        )

    def test_hole_finite_panel_opposite_side_and_time_limit(self):
        for mode in ["hole", "finite", "opposite", "limit"]:
            d = fixture()
            if mode == "hole":
                d["patches"][0]["rings"].append([[1, 1], [2, 1], [2, 2], [1, 2]])
            if mode == "finite":
                d["patches"][0]["rings"] = [[[4, 4], [5, 4], [5, 5], [4, 5]]]
            if mode == "opposite":
                d["positionsM"][0][0] = -2
            if mode == "limit":
                d["earlySettings"]["maxPathMs"] = 10
            r, b = calculate(d)
            self.assertFalse(any(p["order"] == 1 for p in b["paths"]), mode)
            self.assertTrue(np.all(r["reflected_total_pa2"] == 0))

    def test_blocker_on_each_physical_leg(self):
        for y in [0.75, 2.25]:
            d = fixture()
            d["trianglesM"].append(
                [[0.8, y - 0.2, 1], [1.2, y - 0.2, 1], [1, y + 0.2, 2]]
            )
            r, b = calculate(d)
            self.assertEqual(sum(p["order"] == 1 for p in b["paths"]), 0)
            self.assertGreater(b["diagnostics"]["blockedLeg"], 0)

    def test_source_delay_and_independent_inputs(self):
        d = fixture()
        d["sources"][0]["processing"]["delayMs"] = 2
        d["sources"][0]["emissionDelayS"] = 0.001
        r, p = calculate(d)
        reflection = next(p for p in p["paths"] if p["order"] == 1)
        self.assertAlmostEqual(reflection["arrivalS"], 5 / 340 + 0.003, places=12)
        other = copy.deepcopy(d["sources"][0])
        other.update(id="source2", signalIndex=1)
        other["processing"]["signalId"] = "b"
        d["signals"].append(dict(id="b", name="B"))
        d["sources"].append(other)
        both, p = calculate(d)
        np.testing.assert_allclose(
            both["early_total_pa2"], 2 * r["early_total_pa2"], rtol=1e-12
        )

    def test_coherent_polarity_cancels_direct_reflected_and_combined_fields(self):
        d = fixture()
        second = copy.deepcopy(d["sources"][0])
        second["id"] = "inverse"
        second["processing"]["polarity"] = -1
        d["sources"].append(second)
        r, b = calculate(d)
        for component in ("direct", "reflected", "early"):
            np.testing.assert_allclose(r[component + "_total_pa2"], 0, atol=1e-20)
        self.assertEqual(len(b["paths"]), 4)

    def test_exact_outer_edge_is_excluded_explicitly(self):
        d = fixture()
        d["patches"][0]["rings"] = [[[0, 0], [1.5, 0], [1.5, 3], [0, 3]]]
        r, b = calculate(d)
        self.assertEqual(b["diagnostics"]["boundaryAmbiguous"], 1)
        self.assertFalse(any(p["order"] == 1 for p in b["paths"]))


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.s = NativeService(
            Path(self.folder.name), ROOT / "build/legacy/src/spps/spps", resume=True
        )
        self.p = call(
            self.s,
            "project.new",
            dict(name="Early lifecycle", geometry="box", dimensionsM=[10, 8, 3]),
        )
        for kind, objects in [
            ("source", [dict(name="S", positionM=[2, 2, 1.5])]),
            ("point_receiver", [dict(name="R", positionM=[7, 5, 1.2])]),
        ]:
            self.p = call(
                self.s,
                "entity.create",
                dict(kind=kind, objects=objects),
                self.p["context"],
            )
        self.eid = next(
            e["ref"]["entityId"]
            for e in self.p["entities"]
            if e["ref"]["kind"] == "source"
        )
        self.apply(
            "source-processing",
            ids=[self.eid],
            text=json.dumps(
                {"sources": [{"id": self.eid, "processing": processing()}]}
            ),
        )
        self.apply("early-settings", text=json.dumps(fixture()["earlySettings"]))

    def apply(self, action, **kw):
        self.p = call(
            self.s, "workspace.apply", dict(action=action, **kw), self.p["context"]
        )
        return self.p

    def complete(self, j):
        deadline = time.time() + 40
        while time.time() < deadline:
            j = call(self.s, "job.get", dict(jobId=j["jobId"]))
            if j["state"] in ("failed", "succeeded", "cancelled"):
                break
            time.sleep(0.04)
        self.assertEqual(j["state"], "succeeded", j)
        return j

    def tearDown(self):
        self.s.close()
        self.folder.cleanup()

    def test_capability_cache_refreshes_after_edits_and_scope_changes(self):
        from isimpa_workbench.native_direct import input_data

        with patch(
            "isimpa_workbench.native_direct.input_data", wraps=input_data
        ) as prepare:
            a = call(self.s, "engine.list", {}, self.p["context"])
            prepared = prepare.call_count
            self.assertGreater(prepared, 0)
            b = call(self.s, "engine.list", {}, self.p["context"])
            self.assertEqual(a, b)
            self.assertEqual(prepare.call_count, prepared)
            self.apply(
                "early-settings",
                text=json.dumps({**fixture()["earlySettings"], "maxPathMs": 50}),
            )
            c = call(self.s, "engine.list", {}, self.p["context"])
            self.assertGreater(prepare.call_count, prepared)
            self.assertNotEqual(
                next(x for x in a if x["methodId"] == "coherent_early")[
                    "capabilityVersion"
                ],
                next(x for x in c if x["methodId"] == "coherent_early")[
                    "capabilityVersion"
                ],
            )
            narrowed = call(
                self.s,
                "engine.list",
                dict(scope={"sourceIds": [self.eid], "receiverIds": []}),
                self.p["context"],
            )
            self.assertEqual(
                next(x for x in narrowed if x["methodId"] == "coherent_early")[
                    "availability"
                ],
                "unavailable",
            )

    def test_corrupted_path_rejected_and_frozen_retry_ignores_live_settings(self):
        from isimpa_workbench.contracts import JobState

        j = call(
            self.s, "workspace.run", dict(method="coherent_early"), self.p["context"]
        )
        deadline = time.time() + 40
        while (
            time.time() < deadline
            and self.s.supervisor.state(j["jobId"]) != JobState.SUCCEEDED
        ):
            time.sleep(0.04)
        self.assertEqual(self.s.supervisor.state(j["jobId"]), JobState.SUCCEEDED)
        output = self.s.jobs[j["jobId"]]["directory"] / "early-paths.json"
        output.write_bytes(output.read_bytes() + b"corrupted-path-control")
        failed = call(self.s, "job.get", dict(jobId=j["jobId"]))
        self.assertEqual(failed["state"], "failed")
        self.assertFalse(failed["datasetIds"])
        self.assertIn("checksum", failed["message"].lower())
        self.assertFalse(
            any(
                e["descriptor"]["runId"] == j["runId"] for e in self.s.datasets.values()
            )
        )
        self.apply(
            "early-settings",
            text=json.dumps({**fixture()["earlySettings"], "maxPathMs": 5}),
        )
        retried = self.complete(
            call(
                self.s,
                "job.retry",
                dict(jobId=j["jobId"], mode="captured"),
                self.p["context"],
            )
        )
        self.assertEqual(retried["capture"]["inputHash"], j["capture"]["inputHash"])
        ds = call(
            self.s, "result.list", dict(runId=retried["runId"]), self.p["context"]
        )
        self.assertEqual(
            next(d["pathCount"] for d in ds if d["kind"] == "saved_paths"), 7
        )
        self.s.close()
        self.s = NativeService(
            Path(self.folder.name), ROOT / "build/legacy/src/spps/spps", resume=True
        )
        self.assertFalse(self.s.recovery_warnings, self.s.recovery_warnings)
        self.assertEqual(self.s.jobs[j["jobId"]]["dto"]["state"], "failed")
        self.assertEqual(self.s.jobs[retried["jobId"]]["dto"]["state"], "succeeded")
        # Damage after acceptance must retain a failed historical run too.
        output = self.s.jobs[retried["jobId"]]["directory"] / "early-paths.json"
        output.write_bytes(output.read_bytes() + b"damaged-between-sessions")
        self.s.close()
        self.s = NativeService(
            Path(self.folder.name), ROOT / "build/legacy/src/spps/spps", resume=True
        )
        self.assertFalse(self.s.recovery_warnings, self.s.recovery_warnings)
        restored = self.s.jobs[retried["jobId"]]["dto"]
        self.assertEqual(restored["state"], "failed")
        self.assertEqual(restored["failureCode"], "reader_invalid")
        self.assertFalse(restored["datasetIds"])

    def test_cancel_and_boundary_settings_undo_redo(self):
        original = self.p["earlySettings"]
        changed = {**original, "maxPathMs": 40}
        self.apply("early-settings", text=json.dumps(changed))
        self.p = call(self.s, "project.undo", {}, self.p["context"])
        self.assertEqual(self.p["earlySettings"], original)
        self.p = call(self.s, "project.redo", {}, self.p["context"])
        self.assertEqual(self.p["earlySettings"], changed)
        j = call(
            self.s, "workspace.run", dict(method="coherent_early"), self.p["context"]
        )
        j = call(self.s, "job.cancel", dict(jobId=j["jobId"]))
        deadline = time.time() + 10
        while time.time() < deadline and j["state"] not in ("cancelled", "succeeded"):
            time.sleep(0.04)
            j = call(self.s, "job.get", dict(jobId=j["jobId"]))
        self.assertEqual(j["state"], "cancelled", j)
        self.assertFalse(j["datasetIds"])


class Integration(unittest.TestCase):
    def test_job_components_paths_and_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            s = NativeService(
                Path(folder), ROOT / "build/legacy/src/spps/spps", resume=True
            )
            try:
                p = call(
                    s,
                    "project.new",
                    dict(name="Early test", geometry="box", dimensionsM=[10, 8, 3]),
                )
                for kind, objects in [
                    ("source", [dict(name="S", positionM=[2, 2, 1.5])]),
                    ("point_receiver", [dict(name="R", positionM=[7, 5, 1.2])]),
                    (
                        "surface_receiver",
                        [
                            dict(
                                name="Map",
                                polygonM=[[1, 1, 1.2], [9, 1, 1.2], [8, 7, 1.2]],
                                spacingM=1,
                            )
                        ],
                    ),
                ]:
                    p = call(
                        s,
                        "entity.create",
                        dict(kind=kind, objects=objects),
                        p["context"],
                    )
                eid = next(
                    e["ref"]["entityId"]
                    for e in p["entities"]
                    if e["ref"]["kind"] == "source"
                )
                p = call(
                    s,
                    "workspace.apply",
                    dict(
                        action="source-processing",
                        ids=[eid],
                        text=json.dumps(
                            {"sources": [{"id": eid, "processing": processing()}]}
                        ),
                    ),
                    p["context"],
                )
                p = call(
                    s,
                    "workspace.apply",
                    dict(
                        action="early-settings",
                        text=json.dumps(
                            dict(
                                boundaryModel="rigid",
                                assumptionConfirmed=True,
                                maxPathMs=250.0,
                                responses=[],
                            )
                        ),
                    ),
                    p["context"],
                )
                j = call(
                    s, "workspace.run", dict(method="coherent_early"), p["context"]
                )
                deadline = time.time() + 40
                while time.time() < deadline:
                    j = call(s, "job.get", dict(jobId=j["jobId"]))
                    if j["state"] in ("failed", "succeeded"):
                        break
                    time.sleep(0.04)
                self.assertEqual(j["state"], "succeeded", j["message"])
                ds = call(s, "result.list", dict(runId=j["runId"]), p["context"])
                paths = next(d for d in ds if d["kind"] == "saved_paths")
                self.assertEqual(paths["pathCount"], 7)
                self.assertTrue(
                    any(
                        d["quantity"]["quantityId"] == "early.early.total.pa2"
                        for d in ds
                    )
                )
                data = s.datasets[paths["datasetId"]]["bundle"]
                self.assertEqual(
                    len({p["patchId"] for p in data["paths"] if p["order"] == 1}), 6
                )
                saved = call(s, "project.save", {}, p["context"])
                opened = call(
                    s, "project.open", dict(assetId=saved["asset"]["assetId"])
                )
                restored = call(
                    s, "result.list", dict(runId=j["runId"]), opened["context"]
                )
                self.assertEqual(
                    [d["datasetId"] for d in ds], [d["datasetId"] for d in restored]
                )
            finally:
                s.close()


if __name__ == "__main__":
    unittest.main()
