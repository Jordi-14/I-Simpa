from pathlib import Path
import hashlib
import tempfile
import unittest
import sys
import uuid
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src/workbench'))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.contracts import ValidationError
from isimpa_workbench.wire_contract import validate, ProtocolError
ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / 'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj'

class NativeAdapter(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.s = NativeService(Path(self.temp.name), ROOT / 'build/legacy/src/spps/spps')
        self.addCleanup(self.s.close)
        self.original = hashlib.sha256(PROJECT.read_bytes()).hexdigest()
        a = self.s.upload(PROJECT.name, PROJECT.read_bytes())
        self.p = self.call('project.open', {'assetId': a['assetId']})

    def packet(self, op, args, context=None):
        c = {'protocol': 'isimpa.workbench/1', 'kind': 'command', 'sessionId': self.s.session_id, 'requestId': str(uuid.uuid4()), 'op': op, 'args': args}
        if context:
            c['context'] = context
        return c

    def call(self, op, args, context=None):
        r = self.s.command(self.packet(op, args, context))
        self.assertEqual(r['status'], 'ok', r)
        validate(r, 'Reply')
        return r['result']

    def targets(self):
        ceiling = next((e for e in self.p['entities'] if e['label'] == 'Ceiling' and e['ref']['kind'] == 'surface'))
        floor = next((e for e in self.p['entities'] if e['label'] == 'Floor' and e['ref']['kind'] == 'surface'))
        mid = next((v['value'] for v in floor['properties'] if v['spec']['key'] == 'idmat'))
        material = next((e for e in self.p['entities'] if e['ref']['entityId'] == mid))
        return {'surfaces': [ceiling['ref']], 'material': material['ref'], 'side': 'front'}

    def test_actual_snapshot_and_buffers(self):
        self.assertEqual(len(self.p['geometry']['surfaces']), 3)
        self.assertEqual(self.p['geometry']['triangles']['shape'], [12, 3])
        self.assertEqual({e['nativeScope'] for e in self.p['entities'] if e['ref']['kind'] == 'surface'}, {'face_group'})

    def test_capability_cache_drops_obsolete_revisions_without_losing_undo(self):
        project=self.p
        for duration in [1.1,1.2,1.3]:
            self.call('engine.list',{},project['context'])
            method=next(e['ref'] for e in project['entities'] if e['ref']['kind']=='method')
            project=self.call('property.set',{'entities':[method],'propertyKey':'duree_simulation','value':duration},project['context'])
            self.call('engine.list',{},project['context'])
            self.assertTrue(all(k[1]==project['context']['revision'] for k in self.s.probes if k[0]==project['context']['documentId']))
        project=self.call('project.undo',{},project['context'])
        capabilities=self.call('engine.list',{},project['context'])
        self.assertTrue(capabilities)
        self.assertEqual(self.s.method(self.s.documents[project['context']['documentId']]).properties['duree_simulation'].value,1.2)

    def test_live_working_copy_recovers_applied_inputs(self):
        with tempfile.TemporaryDirectory() as t:
            storage=Path(t);service=NativeService(storage,ROOT/'build/legacy/src/spps/spps',resume=True)
            def call(op,args,context=None):
                c={'protocol':'isimpa.workbench/1','kind':'command','sessionId':service.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args}
                if context:c['context']=context
                reply=service.command(c);self.assertEqual(reply['status'],'ok',reply);return reply['result']
            asset=service.upload(PROJECT.name,PROJECT.read_bytes());p=call('project.open',{'assetId':asset['assetId']})
            method=service.method(service.documents[p['context']['documentId']])
            p=call('property.set',{'entities':[next(e['ref'] for e in p['entities'] if e['ref']['entityId']==method.ref.entity_id)],'propertyKey':'duree_simulation','value':2.5},p['context'])
            service.close();restored=NativeService(storage,ROOT/'build/legacy/src/spps/spps',resume=True)
            try:
                self.assertEqual(len(restored.documents),1);doc=next(iter(restored.documents.values()))
                self.assertEqual(restored.method(doc).properties['duree_simulation'].value,2.5)
                self.assertEqual(doc.project_id,p['context']['projectId'])
            finally:restored.close()

    def test_wire_material_copy_and_acoustic_edit_resolve_native_references(self):
        p=self.call('material.clone',{'material':self.targets()['material'],'name':'Wire copy'},self.p['context'])
        ref=p['selection'][0]
        p=self.call('entity.update',{'entity':ref,'changes':[{'key':'1000.absorb','value':.42}]},p['context'])
        e=next(e for e in p['entities'] if e['ref']==ref)
        self.assertEqual(next(v['value'] for v in e['properties'] if v['spec']['key']=='1000.absorb'),.42)
        forged={**ref,'kind':'source'}
        reply=self.s.command(self.packet('entity.update',{'entity':forged,'changes':[{'key':'1000.absorb','value':.2}]},p['context']))
        self.assertEqual(reply['status'],'error')

    def test_duplicate_edit_not_applied_twice(self):
        c = self.packet('material.assign', self.targets(), self.p['context'])
        a = self.s.command(c)
        b = self.s.command(c)
        self.assertEqual(a, b)
        self.assertEqual(self.s.revisions[self.p['context']['documentId']], 1)

    def test_reused_id_with_different_payload_rejected(self):
        c = self.packet('material.assign', self.targets(), self.p['context'])
        self.s.command(c)
        c['args']['side'] = 'rear'
        with self.assertRaises(ProtocolError):
            self.s.command(c)

    def test_stale_edit_fails_but_snapshot_can_refresh(self):
        self.call('material.assign', self.targets(), self.p['context'])
        r = self.s.command(self.packet('project.undo', {}, self.p['context']))
        self.assertEqual(r['error']['code'], 'stale_context')
        fresh = self.call('project.get', {}, self.p['context'])
        self.assertEqual(fresh['context']['revision'], 1)

    def test_foreign_selection_rejected_without_change(self):
        ref = self.targets()['surfaces'][0].copy()
        ref['projectId'] = 'foreign'
        r = self.s.command(self.packet('selection.set', {'expectedSelectionRevision': 0, 'entities': [ref]}, self.p['context']))
        self.assertEqual(r['status'], 'error')
        self.assertEqual(self.s.documents[self.p['context']['documentId']].selection.items, ())

    def test_method_configuration_is_atomic_and_undoable(self):
        doc = self.s.documents[self.p['context']['documentId']]
        method = self.s.method(doc)
        before = doc.project_xml()
        with self.assertRaises(ValidationError):
            doc.configure_method(method.ref, {'duree_simulation': 0.2, 'nbparticules': 'not a number'})
        self.assertEqual(doc.project_xml(), before)
        doc.configure_method(method.ref, {'duree_simulation': 0.2, 'nbparticules': 5000})
        self.assertEqual(doc.commands.undo_label, 'Configure native calculation')
        doc.commands.undo()
        self.assertEqual(doc.project_xml(), before)

    def test_save_cannot_escape_managed_destination_or_touch_original(self):
        with self.assertRaises(ProtocolError):
            self.s.command(self.packet('project.save_copy', {'destinationToken': '../escape', 'format': 'legacy_proj'}, self.p['context']))
        self.assertEqual(hashlib.sha256(PROJECT.read_bytes()).hexdigest(), self.original)
if __name__ == '__main__':
    unittest.main()
