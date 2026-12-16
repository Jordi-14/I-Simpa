"""Whole physical enclosure preflight for standalone and acoustic preparation."""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from isimpa_workbench.authoring import new_project
from isimpa_workbench.contracts import EntityKind, ValidationError
from isimpa_workbench.fresh_preparation import export_config
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.native_mesh_only import prepare
from isimpa_workbench.native_project_overview import physical_enclosure
from isimpa_workbench.native_regions import regions
from isimpa_workbench.native_surface_state import set_enabled, validate_physical_enclosure
from isimpa_workbench.native_workspace import retained

ROOT = Path(__file__).resolve().parents[2]
QA = ROOT / 'tests/workbench/fixtures/projects'
OPEN = QA / 'open-boundary-mesh.isimpa'
CLOSED = QA / 'four-regions.isimpa'
MESHER = ROOT / 'build/legacy/src/tetgen/tetgen'
ENGINE = ROOT / 'build/legacy/src/spps/spps'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class MeshEnclosureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.service = SimpleNamespace(storage=self.folder, mesher=MESHER)

    @unittest.skipUnless(OPEN.is_file(), 'Saved post-review defect fixture required')
    def test_open_room_with_closed_hall_and_fitting_islands_refuses_before_tetgen(self):
        d = ProjectDocument.open(OPEN)
        original = d.project_xml()
        geometry = d.geometry()
        prior_capture = retained(d, 'standalone-mesh', None)
        source_hash = digest(OPEN)
        g, enclosed, status, _ = physical_enclosure(d)
        self.assertEqual(status, 'open')
        self.assertAlmostEqual(sum(p['volume'] for p in enclosed), 144)
        self.assertEqual(len(regions(d)), 4)
        with patch('isimpa_workbench.native_mesh_only.subprocess.run') as native:
            with self.assertRaisesRegex(ValidationError, 'Close the active physical enclosure'):
                prepare(self.service, d)
            native.assert_not_called()
        self.assertFalse((self.folder / 'meshes').exists())
        self.assertEqual(d.project_xml(), original)
        self.assertEqual(d.geometry(), geometry)
        self.assertEqual(retained(d, 'standalone-mesh', None), prior_capture)
        self.assertEqual(digest(OPEN), source_hash)

    @unittest.skipUnless(OPEN.is_file(), 'Saved post-review defect fixture required')
    def test_acoustic_source_scope_cannot_hide_a_different_opened_room(self):
        d = ProjectDocument.open(OPEN)
        hall = next(e for e in d.entities(EntityKind.SOURCE) if e.label == 'Hall source')
        with self.assertRaisesRegex(ValidationError, 'Close the active physical enclosure'):
            export_config(d, source_ids={hall.ref.entity_id})

    @unittest.skipUnless(OPEN.is_file(), 'Saved post-review defect fixture required')
    def test_old_partial_mesh_stays_readable_with_current_enclosure_warning(self):
        from isimpa_workbench.native_service import NativeService
        from test_native_studies import call
        s = NativeService(self.folder / 'service', ENGINE, MESHER)
        self.addCleanup(s.close)
        asset = s.asset(OPEN, 'project_original')
        p = call(s, 'project.open', {'assetId': asset['assetId']})
        doc = s.documents[p['context']['documentId']]
        capture = retained(doc, 'standalone-mesh', None)
        prior_jobs = set(s.jobs)
        report = call(s, 'workspace.query', {'area': 'mesh'}, p['context'])
        self.assertEqual(report['title'], 'Captured mesh')
        self.assertIsNotNone(report['geometry'])
        self.assertTrue(any('not a complete mesh of the current open physical enclosure' in n for n in report['notices']))
        self.assertEqual(retained(doc, 'standalone-mesh', None), capture)
        self.assertEqual(set(s.jobs), prior_jobs, 'Inspecting old cells must not start an acoustic run')

    @unittest.skipUnless(MESHER.is_file(), 'Native TetGen required')
    def test_actor_free_closed_box_generates_complete_native_mesh(self):
        d = new_project(self.folder / 'box', 'Actor-free room', [10, 8, 3])
        self.assertFalse(d.entities(EntityKind.SOURCE))
        self.assertFalse(d.entities(EntityKind.POINT_RECEIVER))
        before = d.geometry()
        prepare(self.service, d)
        mesh = retained(d, 'standalone-mesh', None)
        self.assertGreater(mesh['summary']['tetrahedra'], 0)
        self.assertAlmostEqual(mesh['summary']['volumeM3'], 240, places=5)
        self.assertEqual(mesh['summary']['acousticSolversLaunched'], 0)
        self.assertEqual(d.geometry(), before)

    @unittest.skipUnless(MESHER.is_file() and CLOSED.is_file(), 'Native TetGen and closed four-region fixture required')
    def test_two_rooms_internal_panel_and_all_four_regions_still_mesh_and_undo(self):
        d = ProjectDocument.open(CLOSED)
        source_hash = digest(CLOSED)
        geometry = d.geometry()
        definitions = {r['id']: ET.tostring(r['node']) for r in regions(d)}
        self.assertEqual(len(definitions), 4)
        self.assertEqual(len(validate_physical_enclosure(d)[1]), 2)
        prior = retained(d, 'standalone-mesh', None)
        for disable_panel in (False, True):
            if disable_panel:
                panel = next(e for e in d.entities(EntityKind.SURFACE) if e.label == 'Reflector panel')
                set_enabled(d, [panel.ref.entity_id], False)
            prepare(self.service, d)
            mesh = retained(d, 'standalone-mesh', None)
            self.assertAlmostEqual(mesh['summary']['volumeM3'], 384, places=5)
            self.assertGreater(mesh['summary']['tetrahedra'], 0)
            self.assertEqual(d.geometry(), geometry)
            self.assertEqual({r['id']: ET.tostring(r['node']) for r in regions(d)}, definitions)
            d.commands.undo()
            self.assertEqual(retained(d, 'standalone-mesh', None), prior)
            if disable_panel:
                d.commands.undo()
        self.assertEqual(digest(CLOSED), source_hash)

    def test_known_valid_imports_keep_the_existing_panel_and_enclosure_classification(self):
        controls = [
            ROOT.parent / 'Native workflow review/Native authoring/Laboratori.isimpa',
            ROOT / 'build/native-web/public-projects/elmia-hall.proj',
            ROOT / 'build/native-web/public-projects/teaching-room.proj',
            ROOT / 'src/workbench-web/qa/downloads/native-studies/AE Theatre - MAN NORM NEW - imported EASE inputs.isimpa',
        ]
        exercised = 0
        for path in controls:
            if not path.is_file():
                continue
            with self.subTest(path=path.name):
                sha = digest(path)
                d = ProjectDocument.open(path)
                geometry = d.geometry()
                g, enclosed = validate_physical_enclosure(d)
                self.assertTrue(enclosed)
                self.assertEqual(g, geometry)
                self.assertEqual(digest(path), sha)
                exercised += 1
        if not exercised:
            self.skipTest('Historical import control corpus unavailable')
