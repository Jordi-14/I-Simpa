import json,tempfile,time,unittest,struct
from pathlib import Path
from test_native_studies import call,create,run,material,definition,ROOT
from isimpa_workbench.native_service import NativeService

class AcceptanceConnections(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.s=NativeService(Path(self.tmp.name),ROOT/'build/legacy/src/spps/spps');self.addCleanup(self.s.close);self.p=create(self.s)
 def test_classical_points_and_room_values_compare_with_units(self):
  self.p=material(self.s,self.p,'20%');j=call(self.s,'workspace.run',{'method':'ctr'},self.p['context']);deadline=time.time()+40
  while time.time()<deadline:
   j=call(self.s,'job.get',{'jobId':j['jobId']})
   if j['state'] in ('succeeded','failed'):break
   time.sleep(.05)
  self.assertEqual(j['state'],'succeeded',j);ds=call(self.s,'result.list',{'runId':j['runId']});point=[d for d in ds if d['kind']=='scalar_band' and d['receiverDomain']=='point'];self.assertEqual(len(point),9)
  d=next(d for d in point if d['quantity']['unit']=='s');self.assertIsNone(d['quantity']['referenceValue']);self.p=self.s.snapshot(self.s.active_document_id);spec=definition(j['runId'],j['runId']);spec.update(kind='values',quantityId=d['quantity']['quantityId']);r=call(self.s,'comparison.query',{'definition':spec},self.p['context']);self.assertTrue(r['differenceAvailable'],r);self.assertEqual(r['metrics'][0]['unit'],'s');self.assertEqual(r['metrics'][0]['difference'],0)
  out=call(self.s,'report.export',{'definition':{'id':'scalar-report','name':'Classical room values','comparison':spec,'includeInputs':True,'includeValues':True,'notes':'','htmlSha256':None}},self.p['context']);self.assertIn(b'Captured band values',self.s.assets[out['assetId']].read_bytes())
 def test_surface_derivation_has_units_and_roundtrips(self):
  self.p=material(self.s,self.p,'20%');self.p,j=run(self.s,self.p,1.5);ds=call(self.s,'result.list',{'runId':j['runId']});base=next(d for d in ds if d['kind']=='scalar_band');self.p=call(self.s,'workspace.apply',{'action':'derive-maps','ids':[base['datasetId']],'format':'c50','bandHz':1000},self.p['context']);ds=call(self.s,'result.list',{'runId':j['runId']});d=next(d for d in ds if d['kind']=='scalar_band' and d['quantity']['quantityId'].startswith('derived.'));self.assertEqual(d['quantity']['unit'],'dB');self.assertEqual(d['quantity']['spectralAggregation'],'none');self.assertIsNone(d['quantity']['referenceValue']);self.assertEqual(d['sampleIds'],base['sampleIds'])
  spec=definition(j['runId'],j['runId']);spec['quantityId']=d['quantity']['quantityId'];r=call(self.s,'comparison.query',{'definition':spec},self.p['context']);self.assertTrue(r['referenceMap']);self.assertEqual(r['referenceMap']['surfaces'][0]['dataset']['quantity']['unit'],'dB')
  saved=call(self.s,'project.save',{},self.p['context']);fresh=NativeService(Path(self.tmp.name)/'fresh',ROOT/'build/legacy/src/spps/spps')
  try:
   a=fresh.asset(self.s.assets[saved['asset']['assetId']],'project_original');p=call(fresh,'project.open',{'assetId':a['assetId']});after=call(fresh,'result.list',{'runId':j['runId']});self.assertTrue(any(x.get('quantity',{}).get('quantityId')==d['quantity']['quantityId'] for x in after))
  finally:fresh.close()

class GeometryBundles(unittest.TestCase):
 def test_node_bundle_axes_and_unsafe_members(self):
  import io,zipfile
  from isimpa_workbench.geometry_bundle import intake
  node=b'4 3 0 0\n1 0 0 0\n2 1 0 0\n3 0 1 0\n4 0 0 1\n';poly=b'0 3 0 0\n4 0\n1 0\n3 1 3 2\n1 0\n3 1 2 4\n1 0\n3 1 4 3\n1 0\n3 2 3 4\n0\n0\n';out=io.BytesIO()
  with zipfile.ZipFile(out,'w') as z:z.writestr('room.poly',poly);z.writestr('room.node',node)
  rows=intake(out.getvalue(),'zip',up='y',origin=[2,3,4]);points={tuple(p) for r in rows for tri in r.get('trianglesM',[r['points']]) for p in tri};self.assertIn((2,2,4),points);self.assertIn((2,3,5),points)
 def test_3ds_diffuse_and_uv_metadata(self):
  from isimpa_workbench.native_geometry_tools import decode
  def chunk(kind,data):return struct.pack('<HI',kind,len(data)+6)+data
  material=chunk(0xafff,chunk(0xa000,b'Blue\0')+chunk(0xa020,chunk(0x0011,b'\x00\x00\xff'))+chunk(0xa200,chunk(0xa300,b'blue.png\0')))
  verts=chunk(0x4110,struct.pack('<H9f',3,0,0,0,1,0,0,0,1,0));faces=chunk(0x4120,struct.pack('<H4H',1,0,1,2,0)+chunk(0x4130,b'Blue\0'+struct.pack('<HH',1,0)));uv=chunk(0x4140,struct.pack('<H6f',3,0,0,1,0,0,1));data=chunk(0x4d4d,chunk(0x3d3d,material+chunk(0x4000,b'Panel\0'+chunk(0x4100,verts+faces+uv))))
  r=decode(data,'3ds')[0];self.assertEqual(r['appearance']['color'],[0,0,1]);self.assertEqual(r['appearance']['uvTriangles'][0],[[0,0],[1,0],[0,1]])

class RegionConversions(unittest.TestCase):
 def test_cube_detach_rotate_convert_and_undo(self):
  with tempfile.TemporaryDirectory() as folder:
   s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    p=create(s);p=call(s,'workspace.apply',{'action':'create-fitting','name':'Movable fittings','kind':'box','pointsM':[[1,1,.1],[3,3,2]]},p['context']);e=next(e for e in p['entities'] if e['label']=='Movable fittings');identity=e['ref']['entityId'];original={q['spec']['key']:q['value'] for q in e['properties']}
    p=call(s,'workspace.apply',{'action':'detach-region','ids':[identity]},p['context']);e=next(e for e in p['entities'] if e['ref']['entityId']==identity);self.assertEqual(len(e['regionTrianglesM']),12)
    p=call(s,'workspace.apply',{'action':'rotate','ids':[identity],'vectorM':[2,2,1],'axis':[1,1,0],'angleDeg':15},p['context']);p=call(s,'workspace.apply',{'action':'region-to-volume','ids':[identity]},p['context']);e=next(e for e in p['entities'] if e['ref']['entityId']==identity);self.assertEqual(e['ref']['kind'],'volume');self.assertEqual(len(e['regionTrianglesM']),12)
    for _ in range(3):p=call(s,'project.undo',{},p['context'])
    e=next(e for e in p['entities'] if e['ref']['entityId']==identity);self.assertEqual(e['ref']['kind'],'fitting_zone');self.assertEqual({q['spec']['key']:q['value'] for q in e['properties']},original)
   finally:s.close()

class MaterialExchange(unittest.TestCase):
 def test_material_metadata_and_full_property_export_import(self):
  with tempfile.TemporaryDirectory() as folder:
   s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    p=create(s);p=call(s,'workspace.apply',{'action':'new-material','name':'Physical fabric'},p['context']);m=next(e for e in p['entities'] if e['label']=='Physical fabric');p=call(s,'workspace.apply',{'action':'material-property','ids':[m['ref']['entityId']],'name':'density','values':[850]},p['context']);p=call(s,'entity.update',{'entity':m['ref'],'changes':[{'key':'1000.diffusion','value':.65},{'key':'1000.loi','value':'2'}]},p['context']);export=call(s,'workspace.query',{'area':'library-export','id':m['ref']['entityId']},p['context']);raw=s.assets[export['asset']['assetId']].read_bytes();payload=json.loads(raw);payload['materials'][0]['name']='Reimported physical fabric';a=s.upload('materials.json',json.dumps(payload).encode());p=call(s,'workspace.apply',{'action':'material-import','assetId':a['assetId'],'format':'json'},p['context']);m=next(e for e in p['entities'] if e['label']=='Reimported physical fabric');values={v['spec']['key']:v['value'] for v in m['properties']};self.assertEqual(values['metadata.density'],850);self.assertEqual(values['1000.diffusion'],.65);self.assertEqual(str(values['1000.loi']),'2')
   finally:s.close()

class MethodAndEnvironment(unittest.TestCase):
 def test_explicit_method_instance_and_environment_presets(self):
  from isimpa_workbench.fresh_preparation import export_config
  with tempfile.TemporaryDirectory() as folder:
   s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    p=create(s);m=next(e for e in p['entities'] if e['ref']['kind']=='method');p=call(s,'workspace.apply',{'action':'duplicate-method','ids':[m['ref']['entityId']],'name':'Detailed SPPS'},p['context']);copy=next(e for e in p['entities'] if e['label']=='Detailed SPPS');cap=call(s,'engine.list',{},p['context'])[0];self.assertEqual(cap['availability'],'unavailable')
    p=call(s,'entity.update',{'entity':copy['ref'],'changes':[{'key':'nbparticules','value':12345}]},p['context']);p=call(s,'workspace.apply',{'action':'activate-method','ids':[copy['ref']['entityId']]},p['context']);doc=s.documents[p['context']['documentId']];config,*_=export_config(doc);self.assertEqual(config.find('simulation').get('nbparticules'),'12345')
    env=next(e for e in p['entities'] if any(v['spec']['key']=='temperature' for v in e['properties']));p=call(s,'entity.update',{'entity':env['ref'],'changes':[{'key':'lst_meteoeffect','value':'0'},{'key':'lst_soltype','value':'8'}]},p['context']);env=next(e for e in p['entities'] if e['ref']==env['ref']);values={v['spec']['key']:v['value'] for v in env['properties']};self.assertEqual((values['alog'],values['blin'],values['z0']),(1,.12,10))
    p=call(s,'entity.update',{'entity':env['ref'],'changes':[{'key':'disable_absatmo_computation','value':True}]},p['context']);p=call(s,'entity.update',{'entity':env['ref'],'changes':[{'key':'absatmo','value':.002}]},p['context']);room=call(s,'workspace.query',{'area':'room'},p['context']);self.assertAlmostEqual(room['rows'][0]['values'][5],4*.002*240)
   finally:s.close()

class FinalInvariants(unittest.TestCase):
 def test_vector_source_target_and_detach_are_consistent(self):
  import math
  with tempfile.TemporaryDirectory() as folder:
   s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    p=create(s);r=next(e for e in p['entities'] if e['ref']['kind']=='point_receiver');source=next(e for e in p['entities'] if e['ref']['kind']=='source');p=call(s,'entity.update',{'entity':r['ref'],'changes':[{'key':k,'value':v} for k,v in zip('uvw',[.4,.3,.5])]},p['context']);p=call(s,'entity.update',{'entity':r['ref'],'changes':[{'key':'position.x','value':7}]},p['context']);e=next(e for e in p['entities'] if e['ref']==r['ref']);values={v['spec']['key']:v['value'] for v in e['properties']};self.assertEqual([values[k] for k in 'uvw'],[.4,.3,.5])
    p=call(s,'workspace.apply',{'action':'repair-target','ids':[r['ref']['entityId']],'name':source['ref']['entityId']},p['context']);p=call(s,'entity.update',{'entity':r['ref'],'changes':[{'key':'position.y','value':4}]},p['context']);e=next(e for e in p['entities'] if e['ref']==r['ref']);v={x['spec']['key']:x['value'] for x in e['properties']};src={x['spec']['key']:x['value'] for x in source['properties']};direction=[src['position.'+a]-v['position.'+a] for a in 'xyz'];length=math.sqrt(sum(x*x for x in direction));self.assertTrue(all(abs(v[k]-d/length)<1e-8 for k,d in zip('uvw',direction)))
    p=call(s,'workspace.apply',{'action':'repair-target','ids':[r['ref']['entityId']],'name':''},p['context']);saved=call(s,'project.save',{},p['context']);self.assertTrue(saved['asset']['bytes']>0)
   finally:s.close()
 def test_geometry_can_be_imported_into_a_blank_document(self):
  from isimpa_workbench.native_geometry_tools import export_geometry
  with tempfile.TemporaryDirectory() as folder:
   service=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    project=create(service)
    data=export_geometry(service.documents[project['context']['documentId']],'mat.ply')
    project=call(service,'project.new',{'name':'Blank import','geometry':'empty'})
    asset=service.upload('room.mat.ply',data)
    preview=call(service,'workspace.query',{'area':'geometry-preview','assetId':asset['assetId'],'format':'ply'},project['context'])['geometryRevision']
    project=call(service,'workspace.apply',{
     'action':'geometry-import','assetId':asset['assetId'],'format':'ply','sourceSha256':preview['sourceSha256'],
     'geometryReview':{'previewId':preview['previewId'],'decisions':[],'acknowledgeRemoved':False}
    },project['context'])
    self.assertEqual(project['geometry']['triangles']['shape'][0],12)
   finally:service.close()

class DerivedTables(unittest.TestCase):
 def test_editable_copy_is_atomic_and_keeps_raw_engine_bytes(self):
  from isimpa_workbench.native_workspace import catalog
  with tempfile.TemporaryDirectory() as folder:
   s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    a=s.asset(ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj','project_original');p=call(s,'project.open',{'assetId':a['assetId']});rows=call(s,'workspace.query',{'area':'catalog'},p['context']);raw=next(r for r in rows['rows'] if 'Main results.gabe' in r['label']);doc=s.documents[p['context']['documentId']];before=catalog(s,doc)[raw['id']][1]
    p=call(s,'workspace.apply',{'action':'copy-table','ids':[raw['id']],'name':'Editable room table'},p['context']);rows=call(s,'workspace.query',{'area':'catalog'},p['context']);copy=next(r for r in rows['rows'] if r['label']=='Editable room table');p=call(s,'workspace.apply',{'action':'edit-table','ids':[copy['id']],'text':json.dumps([{'row':0,'column':1,'value':123.456}])},p['context']);view=call(s,'workspace.query',{'area':'result','id':copy['id']},p['context']);self.assertTrue(view['editable']);self.assertEqual(view['rows'][0]['values'][1],123.456);self.assertEqual(catalog(s,doc)[raw['id']][1],before)
    p=call(s,'project.undo',{},p['context']);view=call(s,'workspace.query',{'area':'result','id':copy['id']},p['context']);self.assertNotEqual(view['rows'][0]['values'][1],123.456)
   finally:s.close()

class StandaloneMeshing(unittest.TestCase):
 def test_no_actor_mesh_generation_and_portable_inspection(self):
  with tempfile.TemporaryDirectory() as folder:
   s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    p=call(s,'project.new',{'name':'Mesh-only room','geometry':'box','dimensionsM':[8,6,3]});p=call(s,'workspace.apply',{'action':'prepare-mesh'},p['context']);self.assertFalse(s.jobs);view=call(s,'workspace.query',{'area':'mesh'},p['context']);self.assertTrue(view['geometry']);self.assertIn('no acoustic solver',view['notices'][0]);log=call(s,'workspace.query',{'area':'mesh-log'},p['context']);self.assertTrue(log['asset']);saved=call(s,'project.save',{},p['context']);fresh=NativeService(Path(folder)/'reopen',ROOT/'build/legacy/src/spps/spps')
    try:
     a=fresh.asset(s.assets[saved['asset']['assetId']],'project_original');opened=call(fresh,'project.open',{'assetId':a['assetId']});restored=call(fresh,'workspace.query',{'area':'mesh'},opened['context']);self.assertEqual(restored['geometry']['geometryHash'],view['geometry']['geometryHash'])
    finally:fresh.close()
   finally:s.close()

class ApplicationHooks(unittest.TestCase):
 def test_hook_trust_is_session_scoped_and_inputs_are_read_only(self):
  from isimpa_workbench.native_extensions import hook,trust_set
  with tempfile.TemporaryDirectory() as folder:
   s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    p=create(s);p=call(s,'workspace.apply',{'action':'register-tool','name':'Before-run check','format':'before_run','enabled':True,'text':"print(event['kind'], project['name'])"},p['context']);hook(s,p['context']['documentId'],'before_run');self.assertIn('before_run',s.hook_logs[-1]['output']);self.assertEqual(len(trust_set(s)),1)
    saved=call(s,'project.save',{},p['context']);fresh=NativeService(Path(folder)/'fresh',ROOT/'build/legacy/src/spps/spps')
    try:
     a=fresh.asset(s.assets[saved['asset']['assetId']],'project_original');opened=call(fresh,'project.open',{'assetId':a['assetId']});self.assertFalse(opened['userTools'][0]['trusted']);hook(fresh,opened['context']['documentId'],'before_run');self.assertFalse(getattr(fresh,'hook_logs',[]))
    finally:fresh.close()
   finally:s.close()

class JobLifecycle(unittest.TestCase):
 setUp=AcceptanceConnections.setUp
 def test_captured_retry_visibility_and_reopen_preserve_evidence(self):
  import copy,hashlib
  self.p=material(self.s,self.p,'20%');self.p,parent=run(self.s,self.p,1.1);job=self.s.jobs[parent['jobId']];before={str(p.relative_to(job['directory'])):hashlib.sha256(p.read_bytes()).hexdigest() for p in job['directory'].rglob('*') if p.is_file()}
  self.p=material(self.s,self.p,'30%');active=self.s.documents[self.p['context']['documentId']].project_xml();retry=call(self.s,'job.retry',{'jobId':parent['jobId'],'mode':'captured'},self.p['context']);self.assertEqual(retry['capture']['inputHash'],parent['capture']['inputHash']);self.assertEqual(retry['parentJobId'],parent['jobId']);self.assertNotEqual(retry['jobId'],parent['jobId']);self.s.supervisor.wait(retry['jobId'],45);retry=call(self.s,'job.get',{'jobId':retry['jobId']});self.assertEqual(retry['state'],'succeeded',retry);self.assertEqual(self.s.documents[self.p['context']['documentId']].project_xml(),active)
  request=copy.deepcopy(parent['capture']['request']);request.update(requestId='current-retry-request',context=self.p['context']);cap=call(self.s,'engine.list',{},self.p['context'])[0];request['methods'][0].update(capabilityId=cap['capabilityId'],capabilityVersion=cap['capabilityVersion']);current=call(self.s,'job.retry',{'jobId':parent['jobId'],'mode':'current','request':request},self.p['context']);self.s.supervisor.wait(current['jobId'],45);self.assertEqual(call(self.s,'job.get',{'jobId':current['jobId']})['state'],'succeeded');self.assertNotEqual(current['capture']['inputHash'],parent['capture']['inputHash'])
  self.p=call(self.s,'workspace.apply',{'action':'run-visibility','ids':[retry['jobId']],'format':'archived'},self.p['context']);self.assertEqual(self.p['study']['runVisibility'][0]['state'],'archived');self.p=call(self.s,'project.undo',{},self.p['context']);self.assertEqual(self.p['study']['runVisibility'],[])
  self.p=call(self.s,'workspace.apply',{'action':'run-visibility','ids':[retry['jobId']],'format':'removed'},self.p['context']);saved=call(self.s,'project.save',{},self.p['context']);fresh=NativeService(Path(self.tmp.name)/'job-reopen',ROOT/'build/legacy/src/spps/spps')
  try:
   a=fresh.asset(self.s.assets[saved['asset']['assetId']],'project_original');opened=call(fresh,'project.open',{'assetId':a['assetId']});self.assertFalse(opened['dirty']);self.assertEqual(opened['study']['runVisibility'][0]['state'],'removed');self.assertIn(parent['jobId'],fresh.jobs);self.assertIn(retry['jobId'],fresh.jobs)
   replay=call(fresh,'job.retry',{'jobId':parent['jobId'],'mode':'captured'},opened['context']);fresh.supervisor.wait(replay['jobId'],45);self.assertEqual(call(fresh,'job.get',{'jobId':replay['jobId']})['state'],'succeeded');self.assertTrue(fresh.snapshot(opened['context']['documentId'])['dirty'])
  finally:fresh.close()
  self.assertEqual(before,{str(p.relative_to(job['directory'])):hashlib.sha256(p.read_bytes()).hexdigest() for p in job['directory'].rglob('*') if p.is_file()})

class RoomEstimateInvalidation(unittest.TestCase):
 setUp=AcceptanceConnections.setUp
 def test_manual_recalculation_ignores_actor_edits_but_detects_boundary_changes(self):
  self.p=material(self.s,self.p,'20%');first=call(self.s,'workspace.query',{'area':'room'},self.p['context']);self.assertIn('up to date',first['notices'][-1]);self.p=material(self.s,self.p,'30%');stale=call(self.s,'workspace.query',{'area':'room'},self.p['context']);self.assertIn('out of date',stale['notices'][-1]);self.assertEqual(first['rows'],stale['rows']);fresh=call(self.s,'workspace.query',{'area':'room','recalculate':True},self.p['context']);self.assertIn('up to date',fresh['notices'][-1]);self.assertNotEqual(first['rows'],fresh['rows']);source=next(e for e in self.p['entities'] if e['ref']['kind']=='source');self.p=call(self.s,'entity.update',{'entity':source['ref'],'changes':[{'key':'position.x','value':2.5}]},self.p['context']);after=call(self.s,'workspace.query',{'area':'room'},self.p['context']);self.assertIn('up to date',after['notices'][-1]);self.assertEqual(fresh['rows'],after['rows'])

class ReceiverLinkSnapshot(unittest.TestCase):
 setUp=AcceptanceConnections.setUp
 def test_target_identity_is_visible_restored_and_detached(self):
  source=next(e for e in self.p['entities'] if e['ref']['kind']=='source');receiver=next(e for e in self.p['entities'] if e['ref']['kind']=='point_receiver');rid=receiver['ref']['entityId'];self.p=call(self.s,'workspace.apply',{'action':'repair-target','ids':[rid],'name':source['ref']['entityId']},self.p['context']);self.assertEqual(next(e for e in self.p['entities'] if e['ref']['entityId']==rid)['orientationTargetId'],source['ref']['entityId']);self.p=call(self.s,'workspace.apply',{'action':'repair-target','ids':[rid],'name':''},self.p['context']);self.assertIsNone(next(e for e in self.p['entities'] if e['ref']['entityId']==rid)['orientationTargetId']);self.p=call(self.s,'project.undo',{},self.p['context']);self.assertEqual(next(e for e in self.p['entities'] if e['ref']['entityId']==rid)['orientationTargetId'],source['ref']['entityId'])

class SceneBindingAtomicity(unittest.TestCase):
 setUp=AcceptanceConnections.setUp
 def test_rebind_and_undo_and_unexpected_failure_leave_consistent_inputs(self):
  from unittest.mock import patch
  import isimpa_workbench.native_workspace as workspace
  floor=next(e for e in self.p['entities'] if e['label']=='Floor');ceiling=next(e for e in self.p['entities'] if e['label']=='Ceiling');doc=self.s.documents[self.p['context']['documentId']]
  self.p=call(self.s,'workspace.apply',{'action':'create-scene-receiver','ids':[floor['ref']['entityId']],'name':'Binding test'},self.p['context']);receiver=next(e for e in self.p['entities'] if e['label']=='Binding test');rid=receiver['ref']['entityId'];before=doc.project_xml();assets=doc._extension_assets.copy();nodes=doc._nodes.copy()
  with patch.object(workspace,'register',side_effect=RuntimeError('injected registration failure')):
   reply=self.s.command(__import__('test_native_studies').packet(self.s,'workspace.apply',{'action':'bind-receiver','ids':[rid,ceiling['ref']['entityId']]},self.p['context']))
   self.assertEqual(reply['status'],'error')
  self.assertEqual(doc.project_xml(),before);self.assertEqual(doc._extension_assets,assets);self.assertEqual(doc._nodes,nodes)
  self.p=call(self.s,'workspace.apply',{'action':'bind-receiver','ids':[rid,ceiling['ref']['entityId']]},self.p['context']);self.assertEqual(next(e for e in self.p['entities'] if e['ref']['entityId']==rid)['boundSurfaceIds'],[ceiling['ref']['entityId']]);self.p=call(self.s,'project.undo',{},self.p['context']);self.assertEqual(doc.project_xml(),before)
  self.p=call(self.s,'workspace.apply',{'action':'create-fitting','name':'Removal test','kind':'box','pointsM':[[1,1,.1],[2,2,.8]]},self.p['context']);fitting=next(e for e in self.p['entities'] if e['label']=='Removal test');self.p=call(self.s,'workspace.apply',{'action':'remove','ids':[fitting['ref']['entityId']]},self.p['context']);self.p=call(self.s,'project.undo',{},self.p['context']);self.assertTrue(any(e['ref']==fitting['ref'] for e in self.p['entities']))

class EmptyStudyCapabilities(unittest.TestCase):
 def test_no_receivers_advertises_unavailable_outputs_instead_of_invalid_empty_list(self):
  with tempfile.TemporaryDirectory() as folder:
   s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
   try:
    p=call(s,'project.new',{'name':'Empty import study','geometry':'empty'});caps=call(s,'engine.list',{},p['context']);self.assertEqual({o['outputId'] for o in caps[0]['outputs']},{'receiver_echograms','surface_levels'});self.assertTrue(all(o['availability']=='unavailable' and o['reason'] for o in caps[0]['outputs']))
   finally:s.close()

class GeometryBundleUpload(unittest.TestCase):
 def test_zip_uses_bounded_geometry_upload_policy(self):
  from isimpa_workbench.native_service import asset_upload_limit
  from isimpa_workbench.wire_contract import ProtocolError
  self.assertEqual(asset_upload_limit('node-bundle.zip'),32*1024*1024)
  with self.assertRaises(ProtocolError):asset_upload_limit('not-a-geometry.exe')
