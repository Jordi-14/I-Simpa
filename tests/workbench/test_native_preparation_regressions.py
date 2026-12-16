"""Numerical regressions for sparse native bands and shared region constraints."""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import tempfile
import unittest

from isimpa_workbench.authoring import new_project, create_entities, template, additions, allocator
import copy
from isimpa_workbench.authoring_import import attach_spectrum
from isimpa_workbench.contracts import EntityKind, ValidationError
from isimpa_workbench.fresh_preparation import export_config, write_poly, convert_mesh
from isimpa_workbench.execution import _read_core_mesh
from isimpa_workbench.native_region_tools import convert
from isimpa_workbench.native_regions import augmented, CONSTRAINT_ONLY
from isimpa_workbench.native_workspace import create_region
from isimpa_workbench.model import ProjectDocument

ROOT = Path(__file__).resolve().parents[2]
MESHER = ROOT / 'build/legacy/src/tetgen/tetgen'


class NativePreparationRegressions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.doc = new_project(self.folder, 'Shared boundaries', [10, 8, 3])

    def add_box(self, a, b, name='Region'):
        create_region(self.doc, {'action': 'create-fitting', 'kind': 'box', 'name': name, 'pointsM': [a, b]})
        return next(e for e in self.doc.entities(EntityKind.FITTING_ZONE) if e.label == name)

    def mesh(self, augmented_geometry, assignments, fitting, regions, face_receivers=None):
        poly = self.folder / 'scene.poly'
        write_poly(augmented_geometry, poly)
        p = subprocess.run([str(MESHER), '-pq2', '-A', '-n', '-f', str(poly)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return convert_mesh(self.folder / 'scene.1', assignments, face_receivers or {}, augmented_geometry, fitting, regions)

    def test_sparse_source_values_and_availability_survive_each_native_method_export(self):
        d = self.doc
        source_id = create_entities(d, 'source', [{'name': 'S', 'positionM': [2, 2, 1.5]}])[0]
        create_entities(d, 'point_receiver', [{'name': 'R', 'positionM': [3, 2, 1.5]}])
        attach_spectrum(d, source_id, b'frequency_hz,lw_db\n500,75\n1000,80\n2000,75\n', 'Sparse')
        classical = copy.deepcopy(template('classical')); allocator(d)(classical)
        additions(d, [(d.root.find('Core'), classical)], label_text='Classical method')
        for method_id in ('spps', 'ctr'):
            method = next(e for e in d.entities(EntityKind.METHOD) if d.node_for(e.ref.entity_id).tag == ('tc' if method_id == 'ctr' else method_id))
            d.configure_method(method.ref, {k: k == 'bands.1000' for k in method.properties if k.startswith('bands.')})
            root, *_ = export_config(d, method_id=method_id)
            axis = root.findall('simulation/freq_enum/bfreq')
            rows = root.findall('sources/source/bfreq')
            self.assertEqual(len(axis), 27)
            self.assertEqual([(int(n.get('freq')), float(n.get('db'))) for n in rows], [(500, 75), (1000, 80), (2000, 75)])
            self.assertEqual(next(i for i, n in enumerate(axis) if n.get('freq') == '1000'), 13)
            d.configure_method(method.ref, {'bands.125': True})
            with self.assertRaisesRegex(ValidationError, 'lacks selected bands'):
                export_config(d, method_id=method_id)

    def test_detached_scene_boundary_reuses_acoustic_triangles_after_convert_and_undo(self):
        d = self.doc
        original = d.geometry()
        create_region(d, {'action': 'create-fitting', 'kind': 'scene', 'name': 'Scene',
                          'ids': [e.ref.entity_id for e in d.entities(EntityKind.SURFACE)], 'pointsM': [[5, 4, 1.5]]})
        region = next(e for e in d.entities(EntityKind.FITTING_ZONE) if e.label == 'Scene')
        convert(d, region.ref.entity_id, 'detach-region')
        convert(d, region.ref.entity_id, 'region-to-volume')
        d.commands.undo()
        g, assignments, fitting, rs = augmented(d, [0] * len(original.faces))
        self.assertEqual(g, original)
        self.assertEqual(len(fitting), 12)
        self.assertTrue(all(i == int(d.entity(region.ref.entity_id).native_key) for i in fitting))
        self.assertEqual(d.geometry(), original)

    @unittest.skipUnless(MESHER.is_file(), 'Native TetGen required')
    def test_room_coincident_cuboid_reuses_boundary_even_with_other_diagonals(self):
        original = self.doc.geometry()
        region = self.add_box([0, 0, 0], [10, 8, 3])
        convert(self.doc, region.ref.entity_id, 'detach-region')
        node = self.doc.node_for(region.ref.entity_id)
        key = '{urn:isimpa:workbench:1}region_triangles'
        source = json.loads(node.get(key)); alternative = []
        for first, second in zip(source[::2], source[1::2]):
            a, b, c = first; d = second[2]
            alternative.extend(((a, b, d), (b, c, d)))
        node.set(key, json.dumps(alternative))
        self.assertNotEqual(alternative, source)
        g, assignments, fitting, rs = augmented(self.doc, [0] * 12)
        self.assertEqual(len(g.faces), 12)
        _, _, summary = self.mesh(g, assignments, fitting, rs)
        self.assertAlmostEqual(summary['volumeM3'], 240, places=6)
        self.assertEqual(self.doc.geometry(), original)

    @unittest.skipUnless(MESHER.is_file(), 'Native TetGen required')
    def test_boundary_attached_and_interior_fittings_remain_real_mesh_partitions(self):
        original = self.doc.geometry()
        for a, b, name in (([0, 1, .2], [2, 3, 2], 'Attached'), ([5, 4, .2], [7, 6, 2], 'Interior')):
            self.add_box(a, b, name)
        g, assignments, fitting, rs = augmented(self.doc, [0] * 12)
        self.assertEqual(len(g.faces), 34)
        _, tetra, summary = self.mesh(g, assignments, fitting, rs)
        count, nodes = struct.unpack_from('<II', tetra)
        ids = {struct.unpack_from('<5i', tetra, 8 + nodes * 12 + i * 100)[4] for i in range(count)}
        self.assertTrue({r['id'] for r in rs} <= ids)
        self.assertIn(0, ids)
        self.assertAlmostEqual(summary['volumeM3'], 240, places=6)
        self.assertEqual(self.doc.geometry(), original)

    @unittest.skipUnless(MESHER.is_file(), 'Native TetGen required')
    def test_boundary_refinement_keeps_original_material_and_receiver_markers(self):
        self.add_box([0, 1, .2], [2, 3, 2])
        g, assignments, fitting, rs = augmented(self.doc, [100 + i for i in range(12)])
        receivers = {i: 200 + i for i in range(12)}
        core, _, summary = self.mesh(g, assignments, fitting, rs, receivers)
        mesh = _read_core_mesh(core)
        for origin, offset in zip(summary['sourceFaceIndices'], mesh.offsets):
            material, receiver = struct.unpack_from('<Ii', core, offset + 12)
            self.assertEqual(material, assignments[origin])
            self.assertEqual(receiver, receivers.get(origin, -1))
        self.assertTrue(all(i in summary['sourceFaceIndices'] for i in range(12)))

    @unittest.skipUnless(MESHER.is_file(), 'Native TetGen required')
    def test_detached_acoustic_volume_has_tetra_ids_and_no_opaque_virtual_walls(self):
        d = self.doc
        region = self.add_box([2, 2, .2], [4, 4, 2])
        convert(d, region.ref.entity_id, 'region-to-volume')
        g, assignments, fitting, rs = augmented(d, [0] * 12)
        self.assertEqual(fitting.count(CONSTRAINT_ONLY), 12)
        _, tetra, summary = self.mesh(g, assignments, fitting, rs)
        self.assertEqual(len(set(summary['sourceFaceIndices'])), 12)
        self.assertTrue(all(i < 12 for i in summary['sourceFaceIndices']))
        count, nodes = struct.unpack_from('<II', tetra)
        ids = {struct.unpack_from('<5i', tetra, 8 + nodes * 12 + i * 100)[4] for i in range(count)}
        self.assertIn(rs[0]['id'], ids)
        self.assertIn(0, ids)

    @unittest.skipUnless(MESHER.is_file(), 'Native TetGen required')
    def test_reported_failed_copy_keeps_every_region_and_meshes_without_duplicate_hall_facets(self):
        fixture = ROOT / 'tests/workbench/fixtures/projects/failed-scene-fitting.isimpa'
        if not fixture.is_file():
            self.skipTest('Full UI audit fixture is local evidence')
        before = hashlib.sha256(fixture.read_bytes()).hexdigest()
        d = ProjectDocument.open(fixture)
        original = d.geometry()
        g, assignments, fitting, rs = augmented(d, [0] * len(original.faces))
        self.assertEqual(len(rs), 4)
        self.assertEqual(len(g.faces), 50)
        self.mesh(g, assignments, fitting, rs)
        self.assertEqual(d.geometry(), original)
        self.assertEqual(hashlib.sha256(fixture.read_bytes()).hexdigest(), before)
