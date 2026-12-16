from pathlib import Path
import tempfile,unittest,sys,hashlib,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.mapping_polygon import clip_native_triangles,basis,local,signed_area,cover_rectangle,inside
from isimpa_workbench.cad_layout import parse_layout,apply_layout,WB
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.contracts import EntityKind,ValidationError
from isimpa_workbench.native_edit import editable_keys
from isimpa_workbench.fresh_preparation import export_config
ROOT=Path(__file__).resolve().parents[2]
PROJECT=ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj'

def dxf(points=((1,1,1.2),(3,1,1.2),(2.6,3,1.2),(1,3,1.2)),layer='EASE-AREAS',unit=6):
 pairs=[(0,'SECTION'),(2,'HEADER'),(9,'$INSUNITS'),(70,unit),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES'),(0,'3DFACE'),(5,'A7'),(8,layer)]
 for i,p in enumerate(points):pairs.extend((c+i,v) for c,v in zip((10,20,30),p))
 pairs += [(1001,'AE_EASE_SETUP'),(1000,'v1'),(1000,'RECEIVER'),(1000,'FRONT_01'),(1000,'source-id'),(1000,'FRONT'),(1040,.7),(0,'ENDSEC'),(0,'EOF')]
 return ('\n'.join(str(v) for pair in pairs for v in pair)+'\n').encode()

class CadLayout(unittest.TestCase):
 def test_ease_layer_and_custom_xdata_preserve_actual_height(self):
  layout=parse_layout(dxf());self.assertEqual(len(layout['boundaries']),0);area=layout['areas'][0]
  self.assertEqual(area['name'],'FRONT_01');self.assertEqual(area['group'],'FRONT');self.assertEqual({p[2] for p in area['points']},{1.2})
  self.assertEqual(len(parse_layout(dxf(layer='OTHER'))['areas']),1)
 def test_annotation_reimport_updates_names_without_replacing_receiver(self):
  doc=ProjectDocument.open(PROJECT);apply_layout(doc,dxf());area=next(e for e in doc.entities(EntityKind.SURFACE_RECEIVER) if doc.node_for(e.ref.entity_id).get(WB+'cad_handle')=='A7');uid=area.ref.entity_id
  changed=dxf().replace(b'FRONT_01',b'RENAMED_01').replace(b'1000\nFRONT\n',b'1000\nNEW_GROUP\n')
  report=apply_layout(doc,changed);self.assertEqual(report['createdAreas'],0);self.assertEqual(doc.entity(uid).label,'RENAMED_01');self.assertEqual(doc.node_for(uid).get(WB+'group_path'),'NEW_GROUP')
  doc.commands.undo();self.assertEqual(doc.entity(uid).label,'FRONT_01')
 def test_rejects_nonplanar_geometry_and_wrong_units(self):
  with self.assertRaises(ValidationError):parse_layout(dxf(((1,1,1),(3,1,1),(3,3,1),(1,3,2))))
  with self.assertRaises(ValidationError):parse_layout(dxf(unit=4))
 def test_clipped_native_cells_cover_concave_sloped_polygon_without_new_values(self):
  xy=[(0,0),(2,0),(2,1),(1,1),(1,2),(0,2)]
  lift=lambda p:(p[0],p[1],1.2+.3*p[0]+.2*p[1])
  polygon=list(map(lift,xy));rect=list(map(lift,[(0,0),(2,0),(2,2),(0,2)]));triangles=[rect[:3],[rect[0],rect[2],rect[3]]]
  pieces=clip_native_triangles(triangles,polygon);b=basis(polygon)
  expected=abs(signed_area([local(p,b) for p in polygon]));actual=sum(abs(signed_area([local(p,b) for p in tri])) for index,tri in pieces)
  self.assertAlmostEqual(expected,actual,places=8);self.assertEqual({i for i,t in pieces},{0,1})
 def test_near_boundary_tolerance_never_extrapolates_past_native_cell(self):
  from isimpa_workbench.mapping_polygon import intersect_convex
  triangle=[(1.3769806395,.4104051939),(1.3769805514,-3.2741e-10),(1.85748238,-1.3679e-11)]
  part=[(-.0645239366,1.29312575),(0.,0.),(7.6235007085,0.)]
  clipped=intersect_convex(triangle,part)
  self.assertLessEqual(abs(signed_area(clipped)),abs(signed_area(triangle))+1e-8)
  self.assertTrue(all(inside(p,triangle,1e-8) for p in clipped))
 def test_atomic_import_undo_reimport_and_save_reopen(self):
  original=hashlib.sha256(PROJECT.read_bytes()).hexdigest();doc=ProjectDocument.open(PROJECT);geometry=doc.geometry();before={e.ref.entity_id for e in doc.entities()}
  report=apply_layout(doc,dxf());self.assertEqual(report['createdAreas'],1)
  areas=doc.entities(EntityKind.SURFACE_RECEIVER);new=next(e for e in areas if e.ref.entity_id not in before);uid=new.ref.entity_id
  self.assertTrue({'resolution','enabled'}<=editable_keys(doc,new));self.assertFalse(any(k.startswith(('verta.','vertb.','vertc.')) for k in editable_keys(doc,new)));cfg,maps,_,_=export_config(doc)
  self.assertEqual(len(cfg.findall('workbench_mapping/area')),1);self.assertEqual(doc.geometry(),geometry)
  doc.commands.undo();self.assertNotIn(uid,{e.ref.entity_id for e in doc.entities()});doc.commands.redo();self.assertIn(uid,{e.ref.entity_id for e in doc.entities()})
  self.assertEqual(apply_layout(doc,dxf())['createdAreas'],0)
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'copy.proj';doc.save_copy(path);reopened=ProjectDocument.open(path)
   self.assertEqual(json.loads(reopened.node_for(uid).get(WB+'mapping_polygon')),parse_layout(dxf())['areas'][0]['points'])
   self.assertTrue(any(n.endswith('.dxf') for n in reopened._members));self.assertEqual(reopened.geometry().vertices,geometry.vertices)
  self.assertEqual(hashlib.sha256(PROJECT.read_bytes()).hexdigest(),original)
if __name__=='__main__':unittest.main()

class CadLayoutWire(unittest.TestCase):
 def test_preview_import_receipt_and_undo(self):
  from isimpa_workbench.native_service import NativeService
  import uuid
  with tempfile.TemporaryDirectory() as tmp:
   service=NativeService(Path(tmp),ROOT/'build/legacy/src/spps/spps')
   try:
    def command(op,args,context=None,packet=None):
     packet=packet or {'protocol':'isimpa.workbench/1','kind':'command','sessionId':service.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args,**({'context':context} if context else {})}
     result=service.command(packet);self.assertEqual(result['status'],'ok',result);return result['result']
    p=command('project.open',{'assetId':service.upload(PROJECT.name,PROJECT.read_bytes())['assetId']});asset=service.upload('areas.dxf',dxf())
    preview=command('project.cad_preview',{'assetId':asset['assetId']},p['context']);self.assertEqual(preview['receivingAreas'],1)
    packet={'protocol':'isimpa.workbench/1','kind':'command','sessionId':service.session_id,'requestId':str(uuid.uuid4()),'op':'project.cad_import','context':p['context'],'args':{'assetId':asset['assetId'],'sourceSha256':preview['sourceSha256'],'gridSpacingM':.5}}
    before=sum(e['ref']['kind']=='surface_receiver' for e in p['entities'])
    p=command('',{},packet=packet);self.assertEqual(p,command('',{},packet=packet));self.assertEqual(sum(e['ref']['kind']=='surface_receiver' for e in p['entities']),before+1)
    p=command('project.undo',{},p['context']);self.assertEqual(sum(e['ref']['kind']=='surface_receiver' for e in p['entities']),before)
   finally:service.close()
