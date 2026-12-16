from pathlib import Path
import sys,tempfile,unittest,uuid,json,zipfile,copy,hashlib
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.authoring import *
from isimpa_workbench.authoring_import import import_sources,attach_spectrum,source_layout
from isimpa_workbench.geometry_intake import preview_geometry,apply_geometry
from isimpa_workbench.fresh_preparation import export_config,spectrum
from isimpa_workbench.project_format import encode,decode
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.legacy_export import compatibility
ROOT=Path(__file__).resolve().parents[2]

def room_dxf(mm=False,area=True):
 scale=1000 if mm else 1;pairs=[(0,'SECTION'),(2,'HEADER'),(9,'$INSUNITS'),(70,4 if mm else 6),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES')]
 for i,polygon in enumerate(box_polygons([10,8,3])):
  pairs += [(0,'3DFACE'),(5,hex(256+i)[2:].upper()),(8,'Shell')]
  for j,p in enumerate(polygon['points']):pairs.extend((c+j,v*scale) for c,v in zip((10,20,30),p))
 if area:
  pairs += [(0,'3DFACE'),(5,'300'),(8,'EASE-AREAS')]
  for j,p in enumerate([[1,1,1.2],[9,1,1.2],[7,7,1.2],[7,7,1.2]]):pairs.extend((c+j,v*scale) for c,v in zip((10,20,30),p))
 pairs += [(0,'ENDSEC'),(0,'EOF')];return ('\n'.join(str(v) for p in pairs for v in p)+'\n').encode()

class NativeAuthoring(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.folder=Path(self.tmp.name)
 def new(self,box=True):return new_project(self.folder,'Study',[10,8,3] if box else None)
 def test_new_study_has_no_tutorial_actors_or_results_and_real_geometry(self):
  doc=self.new();self.assertEqual(len(doc.geometry().faces),12);self.assertEqual(len(doc.entities(EntityKind.SOURCE)),0);self.assertEqual(len(doc.entities(EntityKind.POINT_RECEIVER)),0);self.assertEqual(doc.root.find('Report').findall('*'),[]);self.assertEqual(doc.geometry().bounds,((0.,0.,0.),(10.,8.,3.)))
 def test_source_reference_power_and_aim_are_effective_native_inputs(self):
  doc=self.new();ids=create_entities(doc,'source',[{'name':'S','positionM':[1,2,1.5],'powerDb':90,'azimuthDeg':90}]);e=doc.entity(ids[0]);self.assertAlmostEqual(e.properties['u'].value,-1);self.assertAlmostEqual(e.properties['v'].value,0)
  levels=spectrum(doc,e);total=10*math.log10(sum(10**(v/10) for v in levels.values()));self.assertAlmostEqual(total,90,places=7)
 def test_create_duplicate_delete_undo_preserve_identities(self):
  doc=self.new();ids=create_entities(doc,'point_receiver',[{'name':'R','positionM':[2,3,1.2]}]);copies=duplicate_entities(doc,ids,[1,0,0]);self.assertEqual(doc.entity(copies[0]).properties['position.x'].value,3)
  delete_entities(doc,ids);self.assertNotIn(ids[0],doc._nodes);doc.commands.undo();self.assertIn(ids[0],doc._nodes);doc.commands.undo();self.assertNotIn(copies[0],doc._nodes);doc.commands.redo();self.assertIn(copies[0],doc._nodes)
 def test_previous_material_commands_still_reference_live_nodes(self):
  doc=self.new();surface=doc.entities(EntityKind.SURFACE)[0];material=next(e for e in doc.materials() if e.native_key=='25');doc.assign_material([surface.ref],material.ref);create_entities(doc,'point_receiver',[{'name':'R','positionM':[1,1,1.2]}]);doc.commands.undo();doc.commands.undo();self.assertEqual(doc.entity(surface.ref).properties['idmat'].value,'0')
 def test_invalid_or_nonplanar_area_is_atomic(self):
  doc=self.new();count=len(doc.entities());xml=doc.project_xml()
  with self.assertRaises(ValidationError):create_entities(doc,'surface_receiver',[{'name':'bad','polygonM':[[0,0,1],[4,0,1],[4,4,1],[0,4,2]]}])
  self.assertEqual(len(doc.entities()),count);self.assertEqual(doc.project_xml(),xml)
 def test_triangle_and_quad_round_trip_and_protected_geometry(self):
  doc=self.new();geometry=doc.geometry();ids=create_entities(doc,'surface_receiver',[{'name':'T','polygonM':[[1,1,1.2],[8,1,1.2],[4,6,1.2]]},{'name':'Q','polygonM':[[1,1,1.5],[8,1,1.5],[8,6,1.5],[1,6,1.5]]}]);p=self.folder/'areas.isimpa';doc.save_copy(p);r=ProjectDocument.open(p);self.assertEqual(r.geometry(),geometry);self.assertEqual([len(json.loads(r.node_for(i).get(WB+'mapping_polygon'))) for i in ids],[3,4]);self.assertFalse(compatibility(r)['compatible'])
 def test_initial_dxf_and_receiving_import_are_one_undo(self):
  doc=self.new(False);data=room_dxf(True);report=preview_geometry(doc,data)[1];self.assertEqual(report['diagnostics']['openEdges'],0);self.assertEqual(report['diagnostics']['boundsM'][1],[10.,8.,3.]);apply_geometry(doc,data);self.assertEqual(len(doc.geometry().faces),12);self.assertEqual(len(doc.entities(EntityKind.SURFACE_RECEIVER)),1);doc.commands.undo();self.assertEqual(len(doc.geometry().faces),0);self.assertEqual(len(doc.entities(EntityKind.SURFACE_RECEIVER)),0);doc.commands.redo();self.assertEqual(len(doc.geometry().faces),12)
 def test_initial_import_failure_restores_empty_state(self):
  doc=self.new(False);xml=doc.project_xml()
  with patch('isimpa_workbench.geometry_intake.apply_layout',side_effect=ValidationError('injected receiving failure')):
   with self.assertRaises(ValidationError):apply_geometry(doc,room_dxf())
  self.assertEqual(doc.project_xml(),xml);self.assertFalse(doc.geometry().faces)
 def test_source_csv_and_sound_power_import_preserve_originals_and_values(self):
  doc=self.new();data=b'name,x,y,z,group,horizontal,lw_db\nS,1000,2000,1500,Sound system / Front fills,90,90\n';ids=import_sources(doc,data,'mm');self.assertEqual(doc.entity(ids[0]).properties['position.x'].value,1)
  attach_spectrum(doc,ids[0],b'frequency_hz,lw_db\n500,70\n1000,75\n2000,80\n','Measured spectrum');self.assertEqual(set(spectrum(doc,doc.entity(ids[0]))),{500,1000,2000});self.assertAlmostEqual(spectrum(doc,doc.entity(ids[0]))[1000],75)
  doc.commands.undo();self.assertEqual(len(spectrum(doc,doc.entity(ids[0]))),27)
 def test_renaming_legacy_archive_does_not_make_modern_format(self):
  source=ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj';fake=self.folder/'fake.isimpa';fake.write_bytes(source.read_bytes())
  with self.assertRaises(ValidationError):ProjectDocument.open(fake)
 def test_container_integrity_future_features_and_unknown_data(self):
  doc=self.new();members=doc.archive_members();payload=encode(members,doc.project_xml_member,doc.project_id,doc.scenario_id,doc.title)
  m=json.loads(payload['manifest.json']);m['futureOptional']={'keep':True};payload['manifest.json']=json.dumps(m).encode();logical,xml,originals,opaque,meta=decode(payload);self.assertEqual(meta['futureOptional'],{'keep':True})
  m['requiredFeatures'].append('future-physics-v99');payload['manifest.json']=json.dumps(m).encode()
  with self.assertRaises(ValidationError):decode(payload)
  m['requiredFeatures'].pop();payload['manifest.json']=json.dumps(m).encode();payload[m['members'][0]['object']]=b'tampered'
  with self.assertRaises(ValidationError):decode(payload)
 def test_atomic_modern_write_failure_preserves_previous_good_file(self):
  doc=self.new();p=self.folder/'good.isimpa';doc.save_copy(p);before=p.read_bytes();create_entities(doc,'point_receiver',[{'name':'R','positionM':[1,1,1]}])
  with patch('isimpa_workbench.project_format.os.replace',side_effect=OSError('injected replace failure')):
   with self.assertRaises(OSError):doc.save_copy(p)
  self.assertEqual(p.read_bytes(),before);self.assertTrue(doc.dirty)

class NativeAuthoringAPI(unittest.TestCase):
 def test_file_round_trip_recovery_and_legacy_refusal(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps',resume=True)
   def call(op,args,context=None):
    p={'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args}
    if context:p['context']=context
    r=s.command(p);self.assertEqual(r['status'],'ok',r);return r['result']
   try:
    p=call('project.new',{'name':'Study','geometry':'box','dimensionsM':[10,8,3]});p=call('entity.create',{'kind':'point_receiver','objects':[{'name':'R','positionM':[2,2,1.2]}]},p['context']);saved=call('project.save',{},p['context']);self.assertEqual(saved['asset']['name'],'Study.isimpa');p=call('project.open',{'assetId':saved['asset']['assetId']});ref=next(e['ref'] for e in p['entities'] if e['ref']['kind']=='point_receiver');p=call('entity.update',{'entity':ref,'changes':[{'key':'position.x','value':3}]},p['context']);projectid=p['context']['projectId'];s.close();s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps',resume=True);doc=next(iter(s.documents.values()));self.assertEqual(doc.project_id,projectid);self.assertEqual(doc.entity(ref['entityId']).properties['position.x'].value,3)
   finally:s.close()
if __name__=='__main__':unittest.main()

class NativeAuthoringPreservation(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.folder=Path(self.tmp.name)
 def new(self):return new_project(self.folder,'Study',[10,8,3])
 def test_unknown_container_and_member_metadata_and_opaque_bytes_round_trip(self):
  doc=self.new();doc._container_manifest_extra={'futureOptional':{'keep':[1,2]}};doc._container_member_extra={doc.project_xml_member:{'opaqueAnnotation':'retain'}};doc._container_opaque={'extensions/opaque.bin':b'\x00\xffopaque'};p=self.folder/'unknown.isimpa';doc.save_copy(p);r=ProjectDocument.open(p);create_entities(r,'point_receiver',[{'name':'R','positionM':[1,1,1]}]);r.save_copy(self.folder/'second.isimpa');x=ProjectDocument.open(self.folder/'second.isimpa');self.assertEqual(x._container_opaque,doc._container_opaque);self.assertEqual(x._container_manifest_extra,doc._container_manifest_extra);self.assertEqual(x._container_member_extra[doc.project_xml_member],{'opaqueAnnotation':'retain'})
 def test_legacy_directory_records_are_preserved(self):
  doc=self.new();doc._extension_assets['opaque/folder/']=b'';doc.save_copy(self.folder/'dir.isimpa');r=ProjectDocument.open(self.folder/'dir.isimpa');self.assertIn('opaque/folder/',r.archive_members())
 def test_spectrum_can_expand_after_sparse_import_without_invented_bands(self):
  doc=self.new();eid=create_entities(doc,'source',[{'name':'S','positionM':[1,1,1]}])[0];attach_spectrum(doc,eid,b'frequency_hz,lw_db\n1000,75\n','one');self.assertEqual(set(spectrum(doc,doc.entity(eid))),{1000});attach_spectrum(doc,eid,b'frequency_hz,lw_db\n500,70\n1000,75\n2000,80\n','three');self.assertEqual(set(spectrum(doc,doc.entity(eid))),{500,1000,2000});self.assertAlmostEqual(spectrum(doc,doc.entity(eid))[2000],80)
 def test_actor_rename_and_group_are_one_undo_without_moving_it(self):
  from isimpa_workbench.native_edit import update_entity
  doc=self.new();eid=create_entities(doc,'point_receiver',[{'name':'R','positionM':[2,2,1.2]}])[0];before={k:v.value for k,v in doc.entity(eid).properties.items()};update_entity(doc,eid,{'name':'Renamed','group':'Listeners / Rear'});self.assertEqual(doc.entity(eid).label,'Renamed');self.assertEqual({k:v.value for k,v in doc.entity(eid).properties.items()},before);doc.commands.undo();self.assertEqual(doc.entity(eid).label,'R');self.assertNotIn(WB+'group_path',doc.node_for(eid).attrib)
 def test_impractical_sampling_budget_is_rejected_atomically(self):
  doc=self.new();before=len(doc.entities())
  with self.assertRaises(ValidationError):create_entities(doc,'surface_receiver',[{'name':'huge','polygonM':[[0,0,1],[1000,0,1],[1000,1000,1]],'spacingM':.05}])
  self.assertEqual(len(doc.entities()),before)
 def test_balloon_import_captures_asset_and_export_uses_it(self):
  from isimpa_workbench.authoring_import import attach_balloon
  doc=self.new();eid=create_entities(doc,'source',[{'name':'S','positionM':[2,2,1.5]}])[0];create_entities(doc,'point_receiver',[{'name':'R','positionM':[6,5,1.2]}]);data=('"Frequency",1000,"Hz"\n'+'\n'.join('"'+str(phi)+'",'+','.join(['0']*37) for phi in range(0,361,5))+'\n').encode();attach_balloon(doc,eid,data,'Native omni');config,_,_,_=export_config(doc);self.assertEqual(doc.entity(eid).properties['directivite'].value,'5');self.assertTrue(any(v==data for v in doc._extension_assets.values()));p=self.folder/'balloon.isimpa';doc.save_copy(p);r=ProjectDocument.open(p);export_config(r);self.assertEqual(r.entity(eid).properties['directivite'].value,'5')
 def test_invalid_csv_never_partially_creates_sources(self):
  doc=self.new();before=len(doc.entities())
  with self.assertRaises(ValidationError):import_sources(doc,b'name,x,y,z\nGood,1,1,1\nBad,not-a-number,1,1\n')
  self.assertEqual(len(doc.entities()),before)
 def test_saved_asset_reference_cannot_retarget_after_another_save(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps')
   def call(op,args,context=None):
    p={'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args}
    if context:p['context']=context
    r=s.command(p);self.assertEqual(r['status'],'ok',r);return r['result']
   try:
    p=call('project.new',{'name':'Study','geometry':'box','dimensionsM':[10,8,3]});saved=call('project.save',{},p['context']);asset=saved['asset'];path=s.assets[asset['assetId']];before=path.read_bytes();p=call('entity.create',{'kind':'point_receiver','objects':[{'name':'R','positionM':[1,1,1.2]}]},p['context']);new=call('project.save',{},p['context']);self.assertNotEqual(new['asset']['sha256'],asset['sha256']);self.assertEqual(s.assets[asset['assetId']].read_bytes(),before)
   finally:s.close()

class NativeAuthoringLifecycle(unittest.TestCase):
 def test_legacy_export_does_not_replace_modern_savepoint(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps')
   def call(op,args,context=None):
    packet={'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args}
    if context:packet['context']=context
    reply=s.command(packet);self.assertEqual(reply['status'],'ok',reply);return reply['result']
   try:
    p=call('project.new',{'name':'Savepoint','geometry':'box','dimensionsM':[10,8,3]})
    call('project.save',{},p['context']);doc=next(iter(s.documents.values()));saved_path=doc.saved_path
    p=call('entity.create',{'kind':'point_receiver','objects':[{'name':'R','positionM':[2,2,1.2]}]},p['context'])
    exported=call('project.save_copy',{'destinationToken':'compatibility','format':'legacy_proj'},p['context'])
    self.assertTrue(exported['dirty']);self.assertEqual(doc.saved_path,saved_path);self.assertEqual(doc.container_format,'isimpa')
    p=call('project.discard',{},p['context']);self.assertFalse(any(e['ref']['kind']=='point_receiver' for e in p['entities']))
    legacy=s.upload('Imported.proj',s.assets[exported['asset']['assetId']].read_bytes());p=call('project.open',{'assetId':legacy['assetId']})
    self.assertEqual(p['projectFormat'],'legacy_proj');call('project.save',{},p['context']);self.assertEqual(s.snapshot(p['context']['documentId'])['projectFormat'],'isimpa')
   finally:s.close()
 def test_recovery_retains_last_saved_version_for_discard_and_keeps_saved_status_truthful(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps',resume=True)
   def call(op,args,context=None):
    p={'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args}
    if context:p['context']=context
    r=s.command(p);self.assertEqual(r['status'],'ok',r);return r['result']
   try:
    p=call('project.new',{'name':'Lifecycle','geometry':'box','dimensionsM':[10,8,3]});p=call('entity.create',{'kind':'point_receiver','objects':[{'name':'R','positionM':[2,2,1.2]}]},p['context']);ref=next(e['ref'] for e in p['entities'] if e['ref']['kind']=='point_receiver');call('project.save',{},p['context']);p=call('entity.update',{'entity':ref,'changes':[{'key':'position.x','value':3}]},p['context']);s.close();s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps',resume=True);did=next(iter(s.documents));p=s.snapshot(did);self.assertEqual(s.documents[did].entity(ref['entityId']).properties['position.x'].value,3);p=call('project.discard',{},p['context']);self.assertEqual(s.documents[did].entity(ref['entityId']).properties['position.x'].value,2);call('project.save',{},p['context']);s.close();s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps',resume=True);self.assertFalse(next(iter(s.documents.values())).dirty)
   finally:s.close()
 def test_checkpoint_failure_keeps_successful_edit_in_session_and_reports_it(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps',resume=True)
   try:
    from unittest.mock import patch
    packet={'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid.uuid4()),'op':'project.new','args':{'name':'Session','geometry':'box','dimensionsM':[10,8,3]}}
    with patch('isimpa_workbench.checkpoints.persist',side_effect=OSError('injected quota failure')):reply=s.command(packet)
    self.assertEqual(reply['status'],'ok',reply);self.assertEqual(reply['result']['storageState'],'session_only');self.assertTrue(any('Session' not in w and 'checkpoint' in w.lower() for w in reply['result']['warnings']))
   finally:s.close()
 def test_supported_legacy_export_remains_core_readable(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps')
   def call(op,args,context=None):
    p={'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args}
    if context:p['context']=context
    r=s.command(p);self.assertEqual(r['status'],'ok',r);return r['result']
   try:
    p=call('project.new',{'name':'Legacy core','geometry':'box','dimensionsM':[10,8,3]});p=call('entity.create',{'kind':'source','objects':[{'name':'S','positionM':[2,2,1.5]}]},p['context']);p=call('entity.create',{'kind':'point_receiver','objects':[{'name':'R','positionM':[6,5,1.2]}]},p['context']);self.assertTrue(call('project.legacy_check',{},p['context'])['compatible']);saved=call('project.save_copy',{'destinationToken':'legacy-core','format':'legacy_proj'},p['context']);doc=ProjectDocument.open(s.assets[saved['asset']['assetId']]);config,maps,_,_=export_config(doc);self.assertEqual(len(maps['sources']),1);self.assertEqual(len(maps['point_receivers']),1)
   finally:s.close()
