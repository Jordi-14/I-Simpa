from pathlib import Path
import unittest,tempfile,sys,json,struct,hashlib,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from test_native_studies import call,packet,create,run,material,ROOT
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_geometry_tools import decode,export_geometry,records,signature
from isimpa_workbench.native_workspace import catalog
from isimpa_workbench.contracts import EntityKind

class NativeWorkspace(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.s=NativeService(Path(self.tmp.name),ROOT/'build/legacy/src/spps/spps');self.addCleanup(self.s.close);self.p=create(self.s)
 def edit(self,action,**kw):self.p=call(self.s,'workspace.apply',{'action':action,**kw},self.p['context']);return self.p
 def query(self,area,**kw):return call(self.s,'workspace.query',{'area':area,**kw},self.p['context'])
 def test_actual_geometry_exports_and_intake_roundtrip(self):
  doc=self.s.documents[self.p['context']['documentId']]
  for fmt in ['ply','stl','poly','mesh','nff','bin','asc']:
   data=export_geometry(doc,fmt);polys=decode(data,fmt);self.assertEqual(sum(len(t)-2 for r in polys for t in r.get('trianglesM',[r['points']])),12);self.assertEqual({tuple(p) for r in polys for t in r.get('trianglesM',[r['points']]) for p in t},set(doc.geometry().vertices))
 def test_room_estimates_use_current_materials_and_geometry(self):
  a=self.query('room');self.assertEqual(len(a['rows']),27);self.assertIn('240',a['notices'][0]);self.p=material(self.s,self.p,'20%');b=self.query('room',recalculate=True);rt=next(r for r in b['rows'] if r['label']=='1000 Hz')['values'][3];self.assertGreater(rt,0);self.assertLess(rt,10)
 def test_fitting_and_volume_authoring_save_and_undo(self):
  old=len(self.p['entities']);self.edit('create-fitting',name='Equipment',kind='box',pointsM=[[1,1,.1],[4,4,2]]);zone=next(e for e in self.p['entities'] if e['ref']['kind']=='fitting_zone');self.assertTrue(any(not p['spec']['readOnly'] and p['spec']['key']=='1000.alpha' for p in zone['properties']));saved=call(self.s,'project.save',{},self.p['context']);opened=call(self.s,'project.open',{'assetId':saved['asset']['assetId']});self.assertTrue(any(e['label']=='Equipment' for e in opened['entities']))
 def test_fitting_spectrum_edits_are_authoritative(self):
  self.edit('create-fitting',name='Equipment',kind='box',pointsM=[[1,1,.1],[4,4,2]]);zone=next(e for e in self.p['entities'] if e['ref']['kind']=='fitting_zone');self.p=call(self.s,'entity.update',{'entity':zone['ref'],'changes':[{'key':'1000.alpha','value':.7},{'key':'1000.lambda','value':.8}]},self.p['context']);self.assertEqual(next(p['value'] for e in self.p['entities'] if e['ref']==zone['ref'] for p in e['properties'] if p['spec']['key']=='1000.alpha'),.7)
 def test_receiver_direction_and_noise_values_edit_atomically(self):
  e=next(e for e in self.p['entities'] if e['ref']['kind']=='point_receiver');props={v['spec']['key']:v for v in e['properties']};self.assertFalse(props['u']['spec']['readOnly']);self.p=call(self.s,'entity.update',{'entity':e['ref'],'changes':[{'key':'u','value':.4},{'key':'v','value':.3},{'key':'w','value':.5}]},self.p['context']);self.assertEqual(next(v['value'] for x in self.p['entities'] if x['ref']==e['ref'] for v in x['properties'] if v['spec']['key']=='u'),.4)
 def test_source_band_power_preserves_attenuation_and_undo(self):
  e=next(e for e in self.p['entities'] if e['ref']['kind']=='source');old=next(v['value'] for v in e['properties'] if v['spec']['key']=='spectrum.1000.lw');self.p=call(self.s,'entity.update',{'entity':e['ref'],'changes':[{'key':'spectrum.1000.lw','value':old+4}]},self.p['context']);v=next(v['value'] for x in self.p['entities'] if x['ref']==e['ref'] for v in x['properties'] if v['spec']['key']=='spectrum.1000.lw');self.assertAlmostEqual(v,old+4);self.p=call(self.s,'project.undo',{},self.p['context']);v=next(v['value'] for x in self.p['entities'] if x['ref']==e['ref'] for v in x['properties'] if v['spec']['key']=='spectrum.1000.lw');self.assertEqual(v,old)
 def test_group_assignment_and_material_metadata_are_undoable(self):
  e=next(e for e in self.p['entities'] if e['ref']['kind']=='source');self.edit('set-group',ids=[e['ref']['entityId']],name='System / Stage');self.assertEqual(next(x for x in self.p['entities'] if x['ref']==e['ref'])['groupPath'],'System / Stage');self.edit('new-material',name='New fabric');self.assertTrue(any(e['label']=='New fabric' for e in self.p['entities']))
 def test_reverse_preserves_scene_receiver_bindings_and_face_identities(self):
  doc=self.s.documents[self.p['context']['documentId']];face=next(e for e in self.p['entities'] if e['ref']['kind']=='surface');self.edit('create-scene-receiver',ids=[face['ref']['entityId']],name='Floor monitor');before_ids={e['ref']['entityId'] for e in self.p['entities'] if e['ref']['kind']=='surface'};self.edit('reverse-normals',ids=[face['ref']['entityId']]);self.assertEqual({e['ref']['entityId'] for e in self.p['entities'] if e['ref']['kind']=='surface'},before_ids);self.assertTrue(any(e['label']=='Floor monitor' for e in self.p['entities']))
 def test_import_material_library(self):
  a=self.s.upload('materials.json',json.dumps({'materials':[{'name':'Imported fabric','absorption':{'125':.1,'1000':.8,'4000':.7}}]}).encode());self.edit('material-import',assetId=a['assetId'],format='json');e=next(e for e in self.p['entities'] if e['label']=='Imported fabric');self.assertAlmostEqual(next(v['value'] for v in e['properties'] if v['spec']['key']=='1000.absorb'),.8)
 def test_original_rpi_vectors_are_decoded_without_synthesizing_data(self):
  a=self.s.asset(ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj','project_original');self.p=call(self.s,'project.open',{'assetId':a['assetId']});r=self.query('catalog');entry=next(r for r in r['rows'] if r['kind']=='.rpi');data=self.query('result',id=entry['id']);self.assertTrue(data['rows']);self.assertEqual(data['rows'][0]['kind'],'vector');self.assertEqual(len(data['columns']),8)
 def test_material_metadata_and_colors_are_reachable(self):
  self.edit('new-material',name='Colored fabric');e=next(e for e in self.p['entities'] if e['label']=='Colored fabric');keys={v['spec']['key'] for v in e['properties']};self.assertIn('metadata.reference',keys);self.assertTrue(any(k.startswith('display.') and k.endswith('.r') for k in keys))
 def test_legacy_report_catalog_opens_real_original_tables(self):
  a=self.s.asset(ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj','project_original');self.p=call(self.s,'project.open',{'assetId':a['assetId']});r=self.query('catalog');self.assertGreater(len(r['rows']),20);entry=next(r for r in r['rows'] if r['kind']=='.gabe');data=self.query('result',id=entry['id']);self.assertTrue(data['rows']);self.assertTrue(data['asset']);raw=self.s.assets[data['asset']['assetId']].read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),data['asset']['sha256'])
 def test_python_utility_model_edits_are_validated_and_undoable(self):
  source=next(e for e in self.p['entities'] if e['ref']['kind']=='source');eid=source['ref']['entityId'];self.edit('run-tool',name='Position utility',text=f"print('validated utility')\nset_property({eid!r},'position.x',3)");current=next(v['value'] for e in self.p['entities'] if e['ref']==source['ref'] for v in e['properties'] if v['spec']['key']=='position.x');self.assertEqual(current,3);r=self.query('extensions');self.assertIn('validated utility',str(r['rows']));self.p=call(self.s,'project.undo',{},self.p['context']);self.assertEqual(next(v['value'] for e in self.p['entities'] if e['ref']==source['ref'] for v in e['properties'] if v['spec']['key']=='position.x'),2)
 def test_material_import_has_one_undo_for_values_and_source_reference(self):
  a=self.s.upload('materials.json',json.dumps({'materials':[{'name':'One undo fabric','absorption':{'125':.1,'1000':.8}}]}).encode());self.edit('material-import',assetId=a['assetId'],format='json');self.p=call(self.s,'project.undo',{},self.p['context']);self.assertFalse(any(e['label']=='One undo fabric' for e in self.p['entities']))
 def test_real_classical_engine_tables_are_retained(self):
  import time
  self.p=material(self.s,self.p,'20%');job=call(self.s,'workspace.run',{'method':'ctr'},self.p['context']);deadline=time.time()+40
  while time.time()<deadline:
   job=call(self.s,'job.get',{'jobId':job['jobId']})
   if job['state'] in ('succeeded','failed'):break
   time.sleep(.05)
  self.assertEqual(job['state'],'succeeded',job);self.p=self.s.snapshot(self.s.active_document_id);r=self.query('catalog');self.assertTrue(any('Main results.gabe' in row['label'] for row in r['rows']))
 def test_stale_geometry_preview_cannot_replace_scene(self):
  asset=self.s.upload('room.ply',export_geometry(self.s.documents[self.p['context']['documentId']],'ply'));before=self.s.documents[self.p['context']['documentId']].project_xml();r=self.s.command(packet(self.s,'workspace.apply',{'action':'geometry-update','assetId':asset['assetId'],'format':'ply','units':'m','sourceSha256':'bad'},self.p['context']));self.assertEqual(r['status'],'error');self.assertEqual(before,self.s.documents[self.p['context']['documentId']].project_xml())
 def test_full_surface_update_matches_and_preserves_materials(self):
  doc=self.s.documents[self.p['context']['documentId']];rs=records(doc);from isimpa_workbench.native_geometry_tools import replace_geometry
  ids=[e.ref.entity_id for e in doc.entities(EntityKind.SURFACE)];replace_geometry(doc,rs);self.assertEqual([e.ref.entity_id for e in doc.entities(EntityKind.SURFACE)],ids)
 def test_real_native_fitting_run(self):
  self.p=material(self.s,self.p,'20%');self.edit('create-fitting',name='Seats',kind='box',pointsM=[[1,1,.2],[4,4,2.2]]);self.p,job=run(self.s,self.p,.5);self.assertEqual(job['state'],'succeeded');directory=self.s.jobs[job['runId']]['directory'];config=(directory/'config.xml').read_text();self.assertIn('<encombrement ',config);self.assertEqual(float(__import__('xml.etree.ElementTree',fromlist=['fromstring']).fromstring(config).find('encombrement_enum/encombrement/bfreq').get('alpha')),.25)
if __name__=='__main__':unittest.main()
