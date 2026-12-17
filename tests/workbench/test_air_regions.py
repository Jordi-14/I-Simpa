"""Physical air cells, solid obstacles and actionable preparation regressions."""

from pathlib import Path
import json
import struct
import subprocess
import tempfile
import unittest
import zipfile

from isimpa_workbench.authoring import (
    new_project,
    install_geometry,
    box_polygons,
    create_entities,
)
from isimpa_workbench.contracts import EntityKind, ValidationError
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.native_air import (
    classify,
    air_spaces,
    point_space,
    set_role,
    solid_seeds,
)
from isimpa_workbench.native_model_checks import checks
from isimpa_workbench.native_surface_state import validate_enclosure
from isimpa_workbench.fresh_preparation import write_poly, convert_mesh
from isimpa_workbench.native_room import calculate
from isimpa_workbench.legacy_export import compatibility

ROOT = Path(__file__).resolve().parents[2]
MESHER = ROOT / "build/legacy/src/tetgen/tetgen"


def box(dimensions, origin, name):
    return [
        {
            **p,
            "name": name + " " + str(i),
            "points": [[v[k] + origin[k] for k in range(3)] for v in p["points"]],
        }
        for i, p in enumerate(box_polygons(dimensions))
    ]


class AirRegions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def document(self, extra=()):
        d = new_project(self.folder, "Air-region qualification")
        install_geometry(d, box([10, 8, 3], [0, 0, 0], "Room") + list(extra))
        return d

    def test_nested_closed_reflector_is_solid_and_exposed_once(self):
        d = self.document(box([2, 2, 0.2], [4, 3, 2], "Reflector"))
        original = d.geometry()
        g, parts = air_spaces(d)
        self.assertEqual(len(parts), 1)
        self.assertAlmostEqual(parts[0]["volume"], 239.2, places=5)
        self.assertAlmostEqual(parts[0]["area"], 277.6, places=5)
        self.assertAlmostEqual(parts[0]["floorArea"], 80)
        self.assertEqual(sum(s["role"] == "solid" for s in classify(d)[1]), 1)
        self.assertIsNotNone(point_space([2, 2, 1], parts))
        self.assertIsNone(point_space([5, 4, 2.1], parts))
        self.assertEqual(len(solid_seeds(d)), 1)
        self.assertFalse(compatibility(d)["compatible"])
        self.assertEqual(d.geometry(), original)
        result = calculate(d)
        self.assertAlmostEqual(
            sum(x["areaM2"] for x in result["materialAreas"]),
            parts[0]["area"],
            places=5,
        )

    def test_override_undo_and_save_reopen_keep_roles_and_ids(self):
        d = self.document(box([2, 2, 1], [4, 3, 1], "Inner room"))
        identity = next(s["id"] for s in classify(d)[1] if s["parent"])
        set_role(d, identity, "air")
        self.assertEqual(len(air_spaces(d)[1]), 2)
        self.assertAlmostEqual(sum(p["volume"] for p in air_spaces(d)[1]), 240)
        self.assertFalse(compatibility(d)["compatible"])
        path = self.folder / "Air roles.isimpa"
        d.save_copy(path)
        reopened = ProjectDocument.open(path)
        self.assertEqual(
            {p["id"] for p in air_spaces(d)[1]},
            {p["id"] for p in air_spaces(reopened)[1]},
        )
        self.assertEqual(
            next(s for s in classify(reopened)[1] if s["id"] == identity)["override"],
            "air",
        )
        with zipfile.ZipFile(path) as archive:
            self.assertIn(
                "air-region-roles-v1",
                json.loads(archive.read("manifest.json"))["requiredFeatures"],
            )
        d.commands.undo()
        self.assertEqual(len(air_spaces(d)[1]), 1)
        d.commands.redo()
        self.assertEqual(len(air_spaces(d)[1]), 2)
        set_role(d, identity, "auto")
        self.assertEqual(len(air_spaces(d)[1]), 1)

    def test_nested_cavity_retains_air_and_solid_seed_avoids_it(self):
        d = self.document(
            box([4, 4, 2], [3, 2, 0.5], "Solid") + box([2, 2, 1], [4, 3, 1], "Cavity")
        )
        _, parts = air_spaces(d)
        self.assertEqual(len(parts), 2)
        self.assertAlmostEqual(sum(p["volume"] for p in parts), 212)
        self.assertIsNotNone(point_space([5, 4, 1.5], parts))
        self.assertIsNone(point_space([3.5, 2.5, 1.5], parts))
        self.assertTrue(all(point_space(p, parts) is None for p in solid_seeds(d)))

    def test_disconnected_rooms_stay_separate(self):
        d = self.document(box([4, 4, 3], [12, 0, 0], "Hall"))
        self.assertEqual(sorted(p["volume"] for p in air_spaces(d)[1]), [48, 240])

    def test_invalid_source_is_blocked_without_disabling_a_surface_and_scope_is_respected(
        self,
    ):
        d = self.document(box([2, 2, 0.2], [4, 3, 2], "Reflector"))
        create_entities(
            d,
            "source",
            [
                {"name": "Valid", "positionM": [2, 2, 1]},
                {"name": "Inside reflector", "positionM": [5, 4, 2.1]},
            ],
        )
        source = next(e for e in d.entities(EntityKind.SOURCE) if e.label == "Valid")
        with self.assertRaisesRegex(ValidationError, "Inside reflector"):
            validate_enclosure(d)
        validate_enclosure(d, source_ids={source.ref.entity_id})
        findings = checks(d)["modelChecks"]["findings"]
        self.assertTrue(any(f["code"] == "source_outside_air" for f in findings))

    def test_leak_finding_has_selectable_owners_and_real_gap_edges(self):
        d = self.document()
        wall = next(e for e in d.entities(EntityKind.SURFACE) if "Room 2" == e.label)
        d.node_for(wall.ref.entity_id).set(
            "{urn:isimpa:workbench:1}surface_enabled", "0"
        )
        report = checks(d)
        from isimpa_workbench.wire_contract import validate

        validate(report, "WorkspaceReport")
        result = report["modelChecks"]
        self.assertEqual(result["boundaryStatus"], "open")
        issue = next(f for f in result["findings"] if f["code"] == "open_edges")
        self.assertTrue(issue["entityIds"])
        self.assertEqual(len(issue["edgesM"]), 4)

    def test_overlap_with_different_diagonals_is_detected_without_repair(self):
        d = self.document(
            [
                {
                    "name": "Panel A",
                    "points": [[1, 1, 1], [3, 1, 1], [3, 3, 1], [1, 3, 1]],
                },
                {
                    "name": "Panel B",
                    "points": [[2, 2, 1], [4, 2, 1], [4, 4, 1], [2, 4, 1]],
                },
            ]
        )
        before = d.geometry()
        result = checks(d)["modelChecks"]
        self.assertTrue(
            any(
                f["code"] == "overlapping_faces" and len(f["entityIds"]) == 2
                for f in result["findings"]
            )
        )
        self.assertEqual(d.geometry(), before)

    def test_disabling_room_wall_does_not_promote_a_reflector_to_an_air_space(self):
        d = self.document(box([2, 2, 0.2], [4, 3, 2], "Reflector"))
        wall = next(e for e in d.entities(EntityKind.SURFACE) if e.label == "Room 2")
        d.node_for(wall.ref.entity_id).set(
            "{urn:isimpa:workbench:1}surface_enabled", "0"
        )
        self.assertEqual(len(air_spaces(d)[1]), 0)
        self.assertEqual(checks(d)["modelChecks"]["boundaryStatus"], "open")

    def test_retired_explicit_roles_block_mesh_until_reviewed(self):
        from isimpa_workbench.native_workspace import store
        from isimpa_workbench.native_air import preparation_metadata

        d = self.document()
        store(d, "boundary-roles", {"retired-boundary": "air"})
        self.assertIn(
            "retired-boundary", checks(d)["modelChecks"]["retiredBoundaryRoleIds"]
        )
        with self.assertRaisesRegex(ValidationError, "no longer exists"):
            preparation_metadata(d)
        set_role(d, "retired-boundary", "auto")
        self.assertTrue(preparation_metadata(d))

    def test_settings_lookup_does_not_serialize_the_whole_project(self):
        from isimpa_workbench.native_workspace import store, retained
        from unittest.mock import patch

        d = self.document()
        store(d, "boundary-roles", {"example": "solid"})
        with patch.object(
            d,
            "archive_members",
            side_effect=AssertionError("Expensive project serialization"),
        ):
            self.assertEqual(retained(d, "boundary-roles", {}), {"example": "solid"})
            self.assertEqual(retained(d, "space-names", {}), {})

    def test_concave_mapping_uses_a_point_inside_its_domain(self):
        plan = [[0, 0], [10, 0], [10, 2], [2, 2], [2, 10], [0, 10]]
        polygons = [
            {"name": "Floor", "points": [[x, y, 0] for x, y in plan[::-1]]},
            {"name": "Ceiling", "points": [[x, y, 3] for x, y in plan]},
        ]
        for i, (a, b) in enumerate(zip(plan, plan[1:] + plan[:1])):
            polygons.append(
                {
                    "name": "Wall " + str(i),
                    "points": [[*a, 0], [*b, 0], [*b, 3], [*a, 3]],
                }
            )
        d = new_project(self.folder, "Concave room")
        install_geometry(d, polygons)
        create_entities(d, "source", [{"name": "Source", "positionM": [1, 1, 1.5]}])
        create_entities(
            d,
            "surface_receiver",
            [
                {
                    "name": "Concave mapping",
                    "polygonM": [
                        [0.5, 0.5, 1.2],
                        [9, 0.5, 1.2],
                        [1.5, 1.5, 1.2],
                        [0.5, 9, 1.2],
                    ],
                    "spacingM": 1,
                }
            ],
        )
        findings = checks(d)["modelChecks"]["findings"]
        self.assertFalse(any(f["code"] == "receiver_outside_air" for f in findings))
        validate_enclosure(d)

    def test_close_parallel_panels_are_not_reported_as_overlaps(self):
        from isimpa_workbench.legacy_geometry import Geometry, GeometryFace
        from isimpa_workbench.native_model_checks import overlaps

        g = Geometry(
            (
                (1.0, 1.0, 1.0),
                (3.0, 1.0, 1.0),
                (3.0, 3.0, 1.0),
                (1.0, 1.0, 1.0000003),
                (3.0, 1.0, 1.0000003),
                (3.0, 3.0, 1.0000003),
            ),
            (GeometryFace((0, 1, 2), 0, 0, "a"), GeometryFace((3, 4, 5), 1, 0, "b")),
            (),
        )
        self.assertEqual(overlaps(g), [])

    @unittest.skipUnless(MESHER.is_file(), "Native TetGen required")
    def test_tetgen_excludes_solid_cell_and_preserves_acoustic_boundary_owners(self):
        d = self.document(box([2, 2, 1], [4, 3, 1], "Reflector"))
        g = d.geometry()
        path = self.folder / "scene.poly"
        write_poly(g, path, holes=solid_seeds(d))
        p = subprocess.run(
            [str(MESHER), "-pq2", "-n", "-f", str(path)],
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        _, tetra, summary = convert_mesh(
            self.folder / "scene.1", [0] * len(g.faces), {}, g
        )
        self.assertAlmostEqual(summary["volumeM3"], 236, places=5)
        self.assertEqual(set(summary["sourceFaceIndices"]), set(range(24)))
        count, n = struct.unpack_from("<II", tetra)
        points = [struct.unpack_from("<3f", tetra, 8 + i * 12) for i in range(n)]
        for i in range(count):
            indexes = struct.unpack_from("<4i", tetra, 8 + n * 12 + i * 100)
            centre = [sum(points[j][k] for j in indexes) / 4 for k in range(3)]
            self.assertIsNotNone(point_space(centre, air_spaces(d)[1]))
