from pathlib import Path
import sys,tempfile,unittest,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.receiving_domains import triangular_union,normalise_receiving_areas
from isimpa_workbench.cad_layout import parse_layout,preview_layout,apply_layout,WB
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.contracts import EntityKind
from isimpa_workbench.mapping_polygon import signed_area,basis,local
from isimpa_workbench.native_edit import update_entity
ROOT=Path(__file__).resolve().parents[2]
PROJECT=ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj'
A,B,C=(0,0,1.2),(6,0,1.2),(0,6,1.2)
AB,BC,CA,G=(3,0,1.2),(3,3,1.2),(0,3,1.2),(2,2,1.2)
QUADS=[[A,AB,G,CA],[AB,B,BC,G],[G,BC,C,CA]]
def dxf(shared=True,polygons=QUADS):
 pairs=[(0,'SECTION'),(2,'HEADER'),(9,'$INSUNITS'),(70,6),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES')]
 for i,polygon in enumerate(polygons):
  pairs += [(0,'3DFACE'),(5,'A'+str(i+7)),(8,'EASE-AREAS')]
  for j,point in enumerate(polygon):pairs.extend((code+j,v) for code,v in zip((10,20,30),point))
  pairs += [(1001,'AE_EASE_SETUP'),(1000,'v1'),(1000,'RECEIVER'),(1000,'FRONT_0'+str(i+1)),(1000,'parent' if shared else 'parent'+str(i)),(1000,'FRONT'),(1040,.7)]
 pairs += [(0,'ENDSEC'),(0,'EOF')];return ('\n'.join(str(v) for pair in pairs for v in pair)+'\n').encode()
class ReceivingDomains(unittest.TestCase):
 def test_explicit_parent_identity_recovers_triangle_without_moving_corners(self):
  raw=parse_layout(dxf());self.assertEqual(len(raw['areas']),3)
  areas,joined,_=normalise_receiving_areas(raw['areas']);self.assertEqual(len(areas),1);self.assertEqual(len(joined),1)
  self.assertEqual(set(map(tuple,areas[0]['points'])),{A,B,C});self.assertEqual(areas[0]['handles'],['A7','A8','A9'])
  frame=basis(areas[0]['points']);self.assertAlmostEqual(abs(signed_area([local(p,frame) for p in areas[0]['points']])),18)
 def test_separately_identified_regions_are_not_merged(self):
  areas,joined,_=normalise_receiving_areas(parse_layout(dxf(False))['areas']);self.assertEqual(len(areas),3);self.assertFalse(joined)
 def test_nonplanar_parts_are_not_flattened(self):
  polygons=[QUADS[0],[(x,y,z+.1) for x,y,z in QUADS[1]],QUADS[2]]
  areas,joined,_=normalise_receiving_areas(parse_layout(dxf(polygons=polygons))['areas']);self.assertEqual(len(areas),3);self.assertFalse(joined)
 def test_holes_are_preserved(self):
  a,b,c=(.5,.5,1.2),(4,.5,1.2),(.5,4,1.2)
  polygons=[[A,B,b,a],[B,C,c,b],[C,A,a,c]]
  self.assertIsNone(triangular_union(parse_layout(dxf(polygons=polygons))['areas']))
 def test_existing_parts_merge_atomically_and_undo_restores_ids_settings_and_order(self):
  doc=ProjectDocument.open(PROJECT);geometry=doc.geometry();apply_layout(doc,dxf(False));before=[e.ref.entity_id for e in doc.entities()]
  added=[e for e in doc.entities(EntityKind.SURFACE_RECEIVER) if doc.node_for(e.ref.entity_id).get(WB+'cad_handle')]
  self.assertEqual(len(added),3);doc.selection.set([added[1].ref,added[2].ref]);selection=doc.selection.items
  preview=preview_layout(doc,dxf())[2];self.assertEqual((preview['rawReceivingAreas'],preview['receivingAreas'],preview['triangularAreasMerged']),(3,1,1))
  report=apply_layout(doc,dxf());self.assertEqual(report['removedPartitions'],2);self.assertEqual(len(doc.selection.items),1);self.assertEqual(doc.selection.items[0].entity_id,added[0].ref.entity_id)
  node=doc.node_for(added[0].ref.entity_id);self.assertEqual(len(json.loads(node.get(WB+'mapping_polygon'))),3);self.assertEqual(len(json.loads(node.get(WB+'source_areas'))),3)
  self.assertEqual(doc.geometry(),geometry);doc.commands.undo();self.assertEqual([e.ref.entity_id for e in doc.entities()],before);self.assertEqual(doc.selection.items,selection)
  doc.commands.redo();self.assertEqual(apply_layout(doc,dxf())['removedPartitions'],0)
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'saved.proj';doc.save_copy(p);new=ProjectDocument.open(p);self.assertEqual(len(json.loads(new.node_for(added[0].ref.entity_id).get(WB+'mapping_polygon'))),3);self.assertEqual(new.geometry().vertices,geometry.vertices)
 def test_differing_sampling_settings_keep_parts_separate(self):
  doc=ProjectDocument.open(PROJECT);apply_layout(doc,dxf(False));areas=[e for e in doc.entities(EntityKind.SURFACE_RECEIVER) if doc.node_for(e.ref.entity_id).get(WB+'cad_handle')]
  update_entity(doc,areas[1].ref,{'resolution':.75});report=preview_layout(doc,dxf())[2]
  self.assertEqual(report['receivingAreas'],3);self.assertEqual(report['triangularAreasMerged'],0);self.assertTrue(any('settings differ' in w for w in report['warnings']))
 def test_new_import_and_reimport_remain_one_domain(self):
  doc=ProjectDocument.open(PROJECT);apply_layout(doc,dxf());ids=[e.ref.entity_id for e in doc.entities()];self.assertEqual(apply_layout(doc,dxf())['createdAreas'],0);self.assertEqual([e.ref.entity_id for e in doc.entities()],ids)
if __name__=='__main__':unittest.main()
