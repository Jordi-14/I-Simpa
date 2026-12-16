"""Native feature connections: numeric, geometry and persistence regressions."""
"""Coverage for previously unconnected native library and geometry workflows."""
import copy, json, math, struct, tempfile, unittest
from pathlib import Path
from test_native_studies import call, create, ROOT
from test_referenced_directivity import asset
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_geometry_tools import records, replace_geometry
from isimpa_workbench.legacy_geometry import read_face_group
from isimpa_workbench.native_planar import triangulate
from isimpa_workbench.mapping_polygon import clip_native_triangles
from isimpa_workbench.model import NS
from isimpa_workbench.contracts import ValidationError

class PlanarCoverage(unittest.TestCase):

    def test_hole_has_no_covered_centroid_and_preserves_area(self):
        p = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]]
        hole = [[1, 1, 0], [2, 1, 0], [2, 2, 0], [1, 2, 0]]
        ts = triangulate(p, [hole])
        area = lambda t: abs(sum((a[0] * b[1] - b[0] * a[1] for a, b in zip(t, t[1:] + t[:1])))) / 2
        self.assertAlmostEqual(sum((area(list(t)) for t in ts)), 15)
        for t in ts:
            x, y = [sum((v[k] for v in t)) / 3 for k in (0, 1)]
            self.assertFalse(1 < x < 2 and 1 < y < 2)
        with self.assertRaises(ValidationError):
            triangulate(p, [[[3, 3, 0], [5, 3, 0], [5, 5, 0], [3, 5, 0]]])

    def test_clipped_cells_retain_original_sample_identity(self):
        ts = [[[0, 0, 0], [4, 0, 0], [4, 4, 0]], [[0, 0, 0], [4, 4, 0], [0, 4, 0]]]
        out = clip_native_triangles(ts, [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]], [[[1, 1, 0], [2, 1, 0], [2, 2, 0], [1, 2, 0]]])
        self.assertEqual({i for i, t in out}, {0, 1})

    def test_poly_holes_require_explicit_seeds(self):
        from isimpa_workbench.native_geometry_tools import decode, flattened
        from isimpa_workbench.native_room import area
        for hole, expected in [(False, 16), (True, 15)]:
            faces = flattened(decode(poly_nested_facet(hole), 'poly'))
            self.assertAlmostEqual(sum((area(row['points']) for row in faces)), expected)

def poly_nested_facet(hole):
    return ('8 3 0 0\n1 0 0 0\n2 4 0 0\n3 4 4 0\n4 0 4 0\n5 1 1 0\n6 2 1 0\n7 2 2 0\n8 1 2 0\n1 0\n2 ' + str(int(hole)) + '\n4 1 2 3 4\n4 5 6 7 8\n' + ('1 1.5 1.5 0\n' if hole else '') + '0\n0\n').encode()

class NativeCompletion(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.s = NativeService(Path(self.tmp.name), ROOT / 'build/legacy/src/spps/spps')
        self.addCleanup(self.s.close)
        self.p = create(self.s)

    def apply(self, action, **kw):
        self.p = call(self.s, 'workspace.apply', {'action': action, **kw}, self.p['context'])
        return self.p

    def query(self, area, **kw):
        return call(self.s, 'workspace.query', {'area': area, **kw}, self.p['context'])

    def test_shared_library_assignment_edit_undo_and_modern_reopen(self):
        source = next((e for e in self.p['entities'] if e['ref']['kind'] == 'source'))
        eid = source['ref']['entityId']
        self.apply('library-create', name='Reusable PA curve', format='spectrum', text=json.dumps({'1000': 90, '2000': 80}))
        r = next((r for r in self.query('libraries')['rows'] if r['label'] == 'Reusable PA curve'))
        self.apply('spectrum-assign', ids=[eid], name=r['id'])
        before = next((v['value'] for e in self.p['entities'] if e['ref'] == source['ref'] for v in e['properties'] if v['spec']['key'] == 'spectrum.cumul.lw'))
        self.apply('library-update', ids=[r['id']], name='Reusable PA curve', text=json.dumps({'1000': 80, '2000': 90}))
        e = next((e for e in self.p['entities'] if e['ref'] == source['ref']))
        props = {v['spec']['key']: v['value'] for v in e['properties']}
        self.assertAlmostEqual(props['spectrum.cumul.lw'], before)
        self.assertAlmostEqual(props['spectrum.2000.lw'] - props['spectrum.1000.lw'], 10)
        self.p = call(self.s, 'project.undo', {}, self.p['context'])
        e = next((e for e in self.p['entities'] if e['ref'] == source['ref']))
        props = {v['spec']['key']: v['value'] for v in e['properties']}
        self.assertAlmostEqual(props['spectrum.1000.lw'] - props['spectrum.2000.lw'], 10)
        saved = call(self.s, 'project.save', {}, self.p['context'])
        self.p = call(self.s, 'project.open', {'assetId': saved['asset']['assetId']})
        new = next((r for r in self.query('libraries')['rows'] if r['label'] == 'Reusable PA curve'))
        self.assertEqual(r['id'], new['id'])
        self.assertEqual(new['values'][3], 1)

    def test_reusable_directivity_keeps_shared_bytes_after_copy_undo(self):
        a = self.s.upload('pattern.txt', asset())
        self.apply('library-import', format='directivity', name='Native pattern', assetId=a['assetId'])
        r = next((r for r in self.query('libraries')['rows'] if r['label'] == 'Native pattern'))
        source = next((e for e in self.p['entities'] if e['ref']['kind'] == 'source'))
        self.apply('directivity-assign', ids=[source['ref']['entityId']], name=r['id'])
        self.apply('library-copy', ids=[r['id']], name='Pattern copy')
        self.p = call(self.s, 'project.undo', {}, self.p['context'])
        q = self.query('library-export', id=r['id'])
        self.assertEqual(self.s.assets[q['asset']['assetId']].read_bytes(), asset())
        with self.assertRaises(Exception):
            self.apply('library-remove', ids=[r['id']])

    def test_arbitrary_axis_rotates_position_and_aim_together(self):
        source = next((e for e in self.p['entities'] if e['ref']['kind'] == 'source'))
        p = {v['spec']['key']: v['value'] for v in source['properties']}
        self.apply('rotate', ids=[source['ref']['entityId']], axis=[1, 0, 0], vectorM=[0, 0, 0], angleDeg=90)
        new = next((e for e in self.p['entities'] if e['ref'] == source['ref']))
        q = {v['spec']['key']: v['value'] for v in new['properties']}
        self.assertAlmostEqual(q['position.y'], -p['position.z'])
        self.assertAlmostEqual(q['position.z'], p['position.y'])
        self.assertAlmostEqual(q['v'], -p['w'])
        self.assertAlmostEqual(q['w'], p['v'])

    def test_partial_reference_follows_retriangulation_without_broadening(self):
        doc = self.s.documents[self.p['context']['documentId']]
        row = next((r for r in records(doc) if len(r['trianglesM']) == 2))
        eid = row['entityId']
        self.apply('create-scene-receiver', ids=[eid], name='Partial monitoring')
        receiver = next((e for e in self.p['entities'] if e['label'] == 'Partial monitoring'))
        node = doc.node_for(receiver['ref']['entityId']).find('gr')
        faces = [f for f in doc.geometry().faces if f.entity_id == eid]
        oldtriangle = [doc.geometry().vertices[v] for v in faces[0].vertices]
        pair = (faces[0].group_index, faces[0].face_index)
        path = doc.base_prefix + node.get('facesFile')
        doc._extension_assets[path] = struct.pack('<Iii', 1, *pair)
        corners = list(dict.fromkeys((tuple(p) for t in row['trianglesM'] for p in t)))
        shared = set(map(tuple, row['trianglesM'][0])) & set(map(tuple, row['trianglesM'][1]))
        other = [p for p in corners if p not in shared]
        u, v = list(shared)
        row['trianglesM'] = [[other[0], u, other[1]], [other[0], other[1], v]]
        rows = [row if r['entityId'] == eid else r for r in records(doc)]
        replace_geometry(doc, rows, [{'index': i, 'previousIds': [r['entityId']]} for i, r in enumerate(rows)])
        pairs = read_face_group(doc.working_member(node.get('facesFile')))
        g = doc.geometry()
        selected = [f for f in g.faces if (f.group_index, f.face_index) in pairs]
        self.assertGreater(len(selected), 1)
        from isimpa_workbench.native_room import area
        self.assertAlmostEqual(sum((area([g.vertices[v] for v in f.vertices]) for f in selected)), area(oldtriangle), places=5)

    def test_polygon_holes_persist_and_block_lossy_legacy_export(self):
        e = next((e for e in self.p['entities'] if e['ref']['kind'] == 'surface_receiver'))
        self.apply('set-mapping-polygon', ids=[e['ref']['entityId']], pointsM=[[1, 1, 1.2], [9, 1, 1.2], [9, 7, 1.2], [1, 7, 1.2]], holesM=[[[2, 2, 1.2], [3, 2, 1.2], [3, 3, 1.2], [2, 3, 1.2]]])
        e = next((x for x in self.p['entities'] if x['ref'] == e['ref']))
        self.assertEqual(len(e['mappingHolesM']), 1)
        from isimpa_workbench.legacy_export import compatibility
        self.assertTrue(any(('holes' in b for b in compatibility(self.s.documents[self.p['context']['documentId']])['blockers'])))

    def test_disabled_boundary_requires_confirmation_and_prevents_false_closed_volume(self):
        doc = self.s.documents[self.p['context']['documentId']]
        surface = next((e for e in self.p['entities'] if e['ref']['kind'] == 'surface'))
        eid = surface['ref']['entityId']
        before = doc.project_xml()
        with self.assertRaises(Exception):
            self.apply('disable-surfaces', ids=[eid])
        self.assertEqual(doc.project_xml(), before)
        self.apply('disable-surfaces', ids=[eid], confirmOpen=True)
        self.assertEqual(len(self.query('spaces')['rows']), 0)
        from isimpa_workbench.native_surface_state import validate_enclosure
        with self.assertRaises(ValidationError):
            validate_enclosure(doc)
        self.p = call(self.s, 'project.undo', {}, self.p['context'])
        self.assertEqual(len(self.query('spaces')['rows']), 1)

    def test_named_space_identity_survives_reordering_and_save(self):
        spaces = self.query('spaces')
        self.assertEqual(len(spaces['rows']), 1)
        identity = spaces['rows'][0]['id']
        self.apply('rename-space', ids=[identity], name='Theatre')
        doc = self.s.documents[self.p['context']['documentId']]
        rows = list(reversed(records(doc)))
        replace_geometry(doc, rows, [{'index': i, 'previousIds': [r['entityId']]} for i, r in enumerate(rows)])
        self.p = self.s.snapshot(self.p['context']['documentId'])
        r = self.query('spaces')
        self.assertEqual(r['rows'][0]['id'], identity)
        self.assertEqual(r['rows'][0]['label'], 'Theatre')

    def test_classical_maps_are_real_distinct_quantities_with_safe_comparisons(self):
        import time
        from test_native_studies import material
        self.p = call(self.s, 'entity.create', {'kind': 'surface_receiver', 'objects': [{'name': 'Rectangle with void', 'group': 'Stalls', 'polygonM': [[1, 1, 1.2], [9, 1, 1.2], [9, 7, 1.2], [1, 7, 1.2]], 'spacingM': 0.5}]}, self.p['context'])
        receiver = next((e for e in self.p['entities'] if e['label'] == 'Rectangle with void'))
        self.apply('set-mapping-polygon', ids=[receiver['ref']['entityId']], pointsM=receiver['mappingPolygonM'], holesM=[[[4, 3, 1.2], [5, 3, 1.2], [5, 4, 1.2], [4, 4, 1.2]]])
        self.p = material(self.s, self.p, '20%')
        job = call(self.s, 'workspace.run', {'method': 'ctr'}, self.p['context'])
        deadline = time.time() + 40
        while time.time() < deadline:
            job = call(self.s, 'job.get', {'jobId': job['jobId']})
            if job['state'] in ('succeeded', 'failed'):
                break
            time.sleep(0.05)
        self.assertEqual(job['state'], 'succeeded', job)
        data = call(self.s, 'result.list', {'runId': job['runId']})
        ready = [d for d in data if d['kind'] == 'scalar_band' and d['receiverDomain']=='surface_samples']
        self.assertTrue(all(d['kind']!='unavailable' for d in data),data)
        self.assertEqual({d['quantity']['quantityId'] for d in ready}, {'native.ctr.direct_intensity', 'native.ctr.sabine_intensity', 'native.ctr.eyring_intensity'})
        for d in ready:
            self.assertTrue(any((v is not None and v > 0 for row in self.s.datasets[d['datasetId']]['rows'] for v in row)))
            if d['receiverId'] == receiver['ref']['entityId']:
                from isimpa_workbench.native_analysis import _array
                from isimpa_workbench.native_room import area
                xyz = _array(self.s, d['sampleGeometry']['positions'])
                indices = _array(self.s, d['sampleGeometry']['triangles'])
                self.assertAlmostEqual(sum((area([xyz[indices[i + j] * 3:indices[i + j] * 3 + 3] for j in range(3)]) for i in range(0, len(indices), 3))), 47, places=4)
        self.p = self.s.snapshot(self.s.active_document_id)
        spec = {'id': 'classical-comparison', 'name': 'Classical self comparison', 'referenceRunId': job['runId'], 'alternativeRunId': job['runId'], 'kind': 'maps', 'metric': 'total_spl', 'frequencySelection': {'kind': 'single', 'hz': 1000}, 'groups': None, 'referenceReceiverId': None, 'alternativeReceiverId': None, 'pairing': 'matched', 'view': 'side', 'relative': False, 'legend': {'mode': 'auto', 'min': 0, 'max': 100, 'differenceLimit': 6}, 'quantityId': 'native.ctr.sabine_intensity'}
        result = call(self.s, 'comparison.query', {'definition': spec}, self.p['context'])
        self.assertTrue(result['differenceAvailable'], result)
        self.assertTrue(all((d['dataset']['quantity']['quantityId'] == 'native.ctr.sabine_intensity' for d in result['referenceMap']['surfaces'])))
        self.assertIn('Steady-field', result['windowLabel'])

class ParameterDefinitions(unittest.TestCase):

    def test_custom_windows_fit_stage_and_strength_use_energy_integrals(self):
        from isimpa_workbench.acoustic_analysis import analyse
        rate = 6 * math.log(10)
        dt = 0.001
        values = [math.exp(-rate * i * dt) for i in range(3000)]
        r = analyse(values, dt, 'Energetic', options={'clarityMs': [30], 'definitionMs': [80], 'rtIntervalsDb': [[-10, -40]], 'stageReference': True, 'strengthReferencePa2': sum(values) / 10})
        m = {p['id']: p for p in r['metrics']}
        self.assertAlmostEqual(m['rt_10_40']['value'], 1, places=4)
        self.assertAlmostEqual(m['c_30']['value'], 10 * math.log10(math.exp(rate * 0.03) - 1), places=4)
        self.assertAlmostEqual(m['d_80']['value'], 100 * (1 - math.exp(-rate * 0.08)), places=4)
        self.assertAlmostEqual(m['g']['value'], 10)
        self.assertAlmostEqual(m['stearly']['value'], 10 * math.log10((math.exp(-rate * 0.02) - math.exp(-rate * 0.1)) / (1 - math.exp(-rate * 0.01))), places=4)

    def test_custom_options_do_not_bypass_missing_or_truncated_response_guards(self):
        from isimpa_workbench.acoustic_analysis import analyse
        result = analyse([1, None, 0.2] + [0] * 100, 0.001, options={'clarityMs': [30], 'definitionMs': [80], 'rtIntervalsDb': [[-10, -40]], 'stageReference': True})
        self.assertTrue(all((m['value'] is None for m in result['metrics'])))
        for options in [{'rtIntervalsDb': [[-40, -10]]}, {'clarityMs': [float('nan')]}, {'strengthReferencePa2': 0}]:
            with self.assertRaises(ValidationError):
                analyse([1, 0.5] + [0] * 100, 0.001, options=options)
if __name__ == '__main__':
    unittest.main()
