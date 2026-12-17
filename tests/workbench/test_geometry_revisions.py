"""Reviewed CAD updates preserve acoustic meaning and frozen project evidence."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_native_studies import call, packet, create, ROOT
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_geometry_tools import records, export_geometry, replace_geometry
from isimpa_workbench.geometry_revision import correspondence, physical_signature
from isimpa_workbench.contracts import EntityKind


class GeometryRevisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.service = NativeService(Path(self.temp.name), Path(self.temp.name)/'unavailable-engine')
        self.addCleanup(self.service.close)
        self.project = create(self.service)
        self.doc = self.service.documents[self.project['context']['documentId']]

    def stage(self, rows):
        data = json.dumps(rows).encode()
        asset = self.service.upload('revision.ply', data)
        with patch('isimpa_workbench.native_workspace.intake', return_value=rows):
            value = call(self.service, 'workspace.query', {'area':'geometry-preview','assetId':asset['assetId'],'format':'ply'}, self.project['context'])
        return asset, value['geometryRevision']

    def apply(self, asset, preview, decisions=(), acknowledge=False, context=None, **review_options):
        return self.service.command(packet(self.service, 'workspace.apply', {
            'action':'geometry-update','assetId':asset['assetId'],'format':'ply','sourceSha256':preview['sourceSha256'],
            'geometryReview':{'previewId':preview['previewId'],'decisions':list(decisions),'acknowledgeRemoved':acknowledge, **review_options}
        }, context or self.project['context']))

    def test_triangle_diagonals_do_not_erase_surface_identity(self):
        rows = records(self.doc)
        row = rows[0]
        a,b,c = row['trianglesM'][0]
        d = next(p for p in row['trianglesM'][1] if p not in [a,b,c])
        retessellated = {**row,'trianglesM':[[b,c,d],[b,d,a]]}
        self.assertEqual(physical_signature([row]), physical_signature([retessellated]))
        answer = correspondence(self.doc,[retessellated])[0]
        self.assertEqual(answer['status'],'unchanged')
        self.assertEqual(answer['previousIds'],[row['entityId']])
        asset, preview = self.stage([retessellated, *rows[1:]])
        reply = self.apply(asset, preview)
        self.assertEqual(reply['status'], 'ok', reply)
        self.assertEqual(records(self.doc)[0]['trianglesM'], row['trianglesM'])

    def test_unchanged_update_retains_actors_materials_and_one_undo(self):
        rows = records(self.doc)
        original_xml = self.doc.project_xml()
        original_geometry = self.doc.geometry()
        ids = sorted(self.doc._nodes)
        asset, preview = self.stage(rows)
        reply = self.apply(asset, preview)
        self.assertEqual(reply['status'],'ok',reply)
        self.assertEqual(sorted(self.doc._nodes),ids)
        self.assertEqual(self.doc.geometry().bounds,original_geometry.bounds)
        self.doc.commands.undo()
        self.assertEqual(self.doc.project_xml(),original_xml)
        self.assertEqual(self.doc.geometry(),original_geometry)
        self.doc.commands.redo()
        self.assertEqual(sorted(self.doc._nodes),ids)

    def test_staged_file_or_project_change_cannot_apply(self):
        asset, preview = self.stage(records(self.doc))
        before = self.doc.project_xml()
        self.service.assets[asset['assetId']].chmod(0o600)
        self.service.assets[asset['assetId']].write_bytes(b'changed source')
        self.assertEqual(self.apply(asset,preview)['status'],'error')
        self.assertEqual(self.doc.project_xml(),before)
        asset, preview = self.stage(records(self.doc))
        source = self.doc.entities(EntityKind.SOURCE)[0]
        self.project=call(self.service,'entity.update',{'entity':next(e['ref'] for e in self.project['entities'] if e['ref']['entityId']==source.ref.entity_id),'changes':[{'key':'position.x','value':3}]},self.project['context'])
        self.assertEqual(self.apply(asset,preview,context=self.project['context'])['status'],'error')

    def test_removed_surface_needs_explicit_review_and_old_xml_is_retained(self):
        rows=records(self.doc)
        asset,preview=self.stage(rows[:-1])
        before=self.doc.project_xml()
        self.assertEqual(self.apply(asset,preview)['status'],'error')
        self.assertEqual(self.doc.project_xml(),before)
        reply=self.apply(asset,preview,acknowledge=True)
        self.assertEqual(reply['status'],'ok',reply)
        reports=[v for k,v in self.doc._extension_assets.items() if 'geometry-revisions/' in k and k.endswith('.json')]
        self.assertEqual(len(reports),1)
        report=json.loads(reports[0]);self.assertEqual(report['removed'],[rows[-1]['entityId']])
        self.assertEqual(len(report['previousGeometry']),6)

    def test_project_save_reopen_keeps_update_report_and_required_feature(self):
        asset,preview=self.stage(records(self.doc))
        reply=self.apply(asset,preview);self.assertEqual(reply['status'],'ok',reply)
        self.project=reply['result']
        saved=call(self.service,'project.save',{},self.project['context'])
        reopened=call(self.service,'project.open',{'assetId':saved['asset']['assetId']})
        doc=self.service.documents[reopened['context']['documentId']]
        self.assertTrue(any('geometry-revisions/' in k for k in doc.archive_members()))
        import zipfile
        with zipfile.ZipFile(self.service.assets[saved['asset']['assetId']]) as archive:
            self.assertIn('reviewed-cad-revisions-v1',json.loads(archive.read('manifest.json'))['requiredFeatures'])

    def test_split_retains_properties_membership_and_selection_sets(self):
        rows = records(self.doc)
        parent = rows[0]
        key = self.doc.base_prefix + 'workbench/settings/selection-sets.json'
        self.doc._extension_assets[key] = json.dumps([{'name': 'Wall', 'ids': [parent['entityId']]}]).encode()
        children = [{**parent, 'name': 'Part ' + str(index), 'points': triangle, 'trianglesM': [triangle]}
                    for index, triangle in enumerate(parent['trianglesM'])]
        asset, preview = self.stage([*children, *rows[1:]])
        self.assertEqual([row['status'] for row in preview['rows'][:2]], ['split', 'split'])
        decisions = [{'index': row['index'], 'previousIds': row['previousIds'], 'confirmed': True}
                     for row in preview['rows'] if row['needsReview']]
        reply = self.apply(asset, preview, decisions)
        self.assertEqual(reply['status'], 'ok', reply)
        ids = [row['entityId'] for row in records(self.doc)[:2]]
        self.assertEqual(json.loads(self.doc.archive_members()[key])[0]['ids'], ids)
        self.assertEqual(len(set(entity.native_key for entity in self.doc.entities(EntityKind.SURFACE))), 7)
        self.doc.commands.undo()
        self.assertEqual(json.loads(self.doc.archive_members()[key])[0]['ids'], [parent['entityId']])

    def test_merge_conflicting_settings_requires_explicit_parent_and_material(self):
        rows = records(self.doc)
        children = [{**rows[0], 'name': 'Part ' + str(index), 'points': triangle, 'trianglesM': [triangle]}
                    for index, triangle in enumerate(rows[0]['trianglesM'])]
        replace_geometry(self.doc, [*children, *rows[1:]], [{'index': i, 'previousIds': [rows[0]['entityId']]} for i in range(2)])
        parents = records(self.doc)[:2]
        self.doc.node_for(parents[1]['entityId']).set('{urn:isimpa:workbench:1}custom_acoustic_property', 'preserve me')
        self.doc.node_for(parents[1]['entityId']).find("p[@name='idmat']").set('value', self.doc.materials()[1].native_key)
        self.project = call(self.service, 'project.get', {}, self.project['context'])
        asset, preview = self.stage(rows)
        merged = preview['rows'][0]
        self.assertEqual(merged['status'], 'merge')
        decision = {'index': 0, 'previousIds': merged['previousIds'], 'confirmed': True}
        self.assertEqual(self.apply(asset, preview, [decision])['status'], 'error')
        material = self.doc.materials()[0]
        decision.update(propertyParentId=parents[1]['entityId'], materialId=material.ref.entity_id)
        reply = self.apply(asset, preview, [decision])
        self.assertEqual(reply['status'], 'ok', reply)
        self.assertEqual(self.doc.node_for(records(self.doc)[0]['entityId']).get('{urn:isimpa:workbench:1}custom_acoustic_property'), 'preserve me')

    def test_new_panel_cannot_inherit_nearby_wall(self):
        rows = records(self.doc)
        panel = copy.deepcopy(rows[0])
        panel['points'] = [[value + .0002 if axis == 2 else value for axis, value in enumerate(point)] for point in panel['points']]
        panel['trianglesM'] = [[point, panel['points'][1], panel['points'][2]] for point in panel['points'][:1]]
        panel['handle'] = ''
        answer = correspondence(self.doc, [*rows, panel])[-1]
        self.assertEqual(answer['status'], 'new')
        self.assertEqual(answer['previousIds'], [])

    def test_recycled_handle_does_not_override_physical_boundary(self):
        rows = records(self.doc)
        for index, row in enumerate(rows):
            node = self.doc.node_for(row['entityId'])
            node.set('{urn:isimpa:workbench:1}cad_source_model', 'same-model')
            node.set('{urn:isimpa:workbench:1}cad_handle', str(index))
        incoming = {**rows[0], 'sourceModelId': 'same-model', 'handle': '1'}
        answer = correspondence(self.doc, [incoming])[0]
        self.assertEqual(answer['status'], 'ambiguous')
        self.assertEqual(answer['previousIds'], [])
        incoming['sourceModelId'] = 'another-model'
        incoming['trianglesM'] = [[[value + 1 for value in point] for point in triangle] for triangle in incoming['trianglesM']]
        answer = correspondence(self.doc, [incoming])[0]
        self.assertEqual(answer['status'], 'new')

    def test_failed_registration_rolls_back_without_using_registration_again(self):
        asset, preview = self.stage(records(self.doc))
        before = self.doc.project_xml()
        members = self.doc.archive_members()
        ids = sorted(self.doc._nodes)
        with patch('isimpa_workbench.native_geometry_tools.register', side_effect=RuntimeError('injected adapter failure')):
            reply = self.apply(asset, preview)
        self.assertEqual(reply['status'], 'error', reply)
        self.assertEqual(self.doc.project_xml(), before)
        self.assertEqual(self.doc.archive_members(), members)
        self.assertEqual(sorted(self.doc._nodes), ids)
        self.assertEqual(self.apply(asset, preview)['status'], 'ok')

    def test_removed_binding_can_remain_explicitly_unresolved_then_be_repaired(self):
        rows = records(self.doc)
        self.project = call(self.service, 'workspace.apply', {'action': 'create-scene-receiver', 'ids': [rows[0]['entityId']], 'name': 'Bound receiver'}, self.project['context'])
        receiver = next(entity for entity in self.doc.entities(EntityKind.SURFACE_RECEIVER) if entity.label == 'Bound receiver')
        asset, preview = self.stage(rows[1:])
        self.assertEqual(len(preview['references']), 1)
        self.assertEqual(self.apply(asset, preview, acknowledge=True)['status'], 'error')
        decision = {'id': preview['references'][0]['id'], 'mode': 'unresolved', 'incomingIndexes': []}
        reply = self.apply(asset, preview, acknowledge=True, references=[decision])
        self.assertEqual(reply['status'], 'ok', reply)
        marker = '{urn:isimpa:workbench:1}geometry_reference_unresolved'
        self.assertTrue(self.doc.node_for(receiver.ref.entity_id).get(marker))
        from isimpa_workbench.legacy_export import compatibility
        self.assertTrue(any('Unresolved' in reason for reason in compatibility(self.doc)['blockers']))
        repaired = call(self.service, 'workspace.apply', {'action': 'bind-receiver', 'ids': [receiver.ref.entity_id, rows[1]['entityId']]}, reply['result']['context'])
        self.assertFalse(self.doc.node_for(receiver.ref.entity_id).get(marker))
        call(self.service, 'project.undo', {}, repaired['context'])
        self.assertTrue(self.doc.node_for(receiver.ref.entity_id).get(marker))

    def test_receiving_area_coordinates_change_only_after_explicit_review(self):
        from test_cad_layout import dxf
        from isimpa_workbench.cad_layout import apply_layout, parse_layout
        apply_layout(self.doc, dxf())
        receiver = next(entity for entity in self.doc.entities(EntityKind.SURFACE_RECEIVER) if entity.label == 'FRONT_01')
        rows = records(self.doc)
        data = dxf().replace(b'1.2', b'1.5')
        rows[0]['cadLayout'] = parse_layout(data)
        self.project = call(self.service, 'project.get', {}, self.project['context'])
        asset, preview = self.stage(rows)
        self.assertEqual(preview['receivingAreas'][0]['status'], 'changed')
        reply = self.apply(asset, preview, updateReceivingAreas=True)
        self.assertEqual(reply['status'], 'ok', reply)
        key = '{urn:isimpa:workbench:1}mapping_polygon'
        self.assertEqual({point[2] for point in json.loads(self.doc.node_for(receiver.ref.entity_id).get(key))}, {1.5})
        self.doc.commands.undo()
        self.assertEqual({point[2] for point in json.loads(self.doc.node_for(receiver.ref.entity_id).get(key))}, {1.2})

    def test_duplicate_incoming_boundaries_require_explicit_correspondence(self):
        row = records(self.doc)[0]
        answers = correspondence(self.doc, [row, copy.deepcopy(row)])
        self.assertTrue(all(answer['status'] == 'ambiguous' and answer['needsReview'] for answer in answers))

    def test_new_faces_remain_unassigned_until_a_material_is_chosen(self):
        rows = records(self.doc)
        panel = copy.deepcopy(rows[0])
        panel['name'] = 'New panel'
        panel['handle'] = ''
        panel['trianglesM'] = [[[value + .1 if axis == 2 else value for axis, value in enumerate(point)] for point in triangle] for triangle in panel['trianglesM']]
        panel['points'] = panel['trianglesM'][0]
        asset, preview = self.stage([*rows, panel])
        reply = self.apply(asset, preview)
        self.assertEqual(reply['status'], 'ok', reply)
        new = next(entity for entity in reply['result']['entities'] if entity['label'] == 'New panel')
        value = next(value for value in new['properties'] if value['spec']['key'] == 'idmat')
        self.assertEqual(value['state'], 'missing')
        self.assertIsNone(value['value'])
        from isimpa_workbench.legacy_export import compatibility
        self.assertTrue(any('New panel' in reason for reason in compatibility(self.doc)['blockers']))

    def test_manual_correspondence_changes_can_rebind_an_initially_unchanged_receiver(self):
        rows = records(self.doc)
        self.project = call(self.service, 'workspace.apply', {'action': 'create-scene-receiver', 'ids': [rows[0]['entityId']], 'name': 'Bound receiver'}, self.project['context'])
        asset, preview = self.stage(rows)
        self.assertEqual(preview['rows'][0]['status'], 'unchanged')
        self.assertEqual(len(preview['references']), 1)
        material = self.doc.materials()[0]
        decision = {'index': 0, 'previousIds': [], 'confirmed': True, 'materialId': material.ref.entity_id}
        binding = {'id': preview['references'][0]['id'], 'mode': 'rebind', 'incomingIndexes': [0]}
        reply = self.apply(asset, preview, [decision], acknowledge=True, references=[binding])
        self.assertEqual(reply['status'], 'ok', reply)
        receiver = next(entity for entity in reply['result']['entities'] if entity['label'] == 'Bound receiver')
        self.assertNotIn(rows[0]['entityId'], receiver['boundSurfaceIds'])
        self.assertEqual(len(receiver['boundSurfaceIds']), 1)
