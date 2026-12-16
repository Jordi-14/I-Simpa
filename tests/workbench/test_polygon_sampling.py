"""Independent geometry/area, capability and migration controls for sampling v1."""
from pathlib import Path
import sys,tempfile,unittest,json,math,xml.etree.ElementTree as ET
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'src/workbench')]
from isimpa_workbench.polygon_sampling import cells,ESTIMATOR,LEGACY,upgrade,WB
from isimpa_workbench.mapping_polygon import cover_rectangle
from isimpa_workbench.native_planar import geometry_library
from isimpa_workbench.contracts import ValidationError
from isimpa_workbench.native_service import NativeService
from test_native_studies import create,call,ROOT

class PolygonGeometry(unittest.TestCase):
 def definition(self,xy,holes=(),spacing=.37,lift=lambda x,y:[x,y,1.2]):
  pts=[lift(x,y)for x,y in xy];hs=[[lift(x,y)for x,y in ring]for ring in holes];a,b,c=cover_rectangle(pts);return cells(pts,hs,a,b,c,spacing)
 def test_independent_areas_slope_winding_concavity_holes(self):
  cases=[([(0,0),(2,0),(2,2),(0,2)],(),4),([(0,0),(2,0),(0,2)],(),2),([(0,0),(2,0),(2,1),(1,1),(1,2),(0,2)],(),3),([(0,0),(3,0),(3,3),(0,3)],[[(1,1),(2,1),(2,2),(1,2)]],8)]
  for xy,holes,area in cases:
   for order in (xy,list(reversed(xy))):
    for slope in (False,True):
     scale=math.sqrt(1+.3**2+.2**2)if slope else 1
     d=self.definition(order,holes,lift=(lambda x,y:[x,y,1.2+.3*x+.2*y])if slope else lambda x,y:[x,y,1.2]);self.assertAlmostEqual(d['areaM2'],area*scale,places=8)
     self.assertEqual(len({(c['row'],c['col'])for c in d['cells']}),len(d['cells']))
     for c in d['cells']:
      for tri in c['trianglesUV']:
       self.assertTrue(all(c['row']/d['gridU']-1e-8<=u<=(c['row']+1)/d['gridU']+1e-8 and c['col']/d['gridV']-1e-8<=v<=(c['col']+1)/d['gridV']+1e-8 for u,v in tri))
 def test_disconnected_fragments_remain_one_measurement_per_cell(self):
  # A U domain has two arms in the upper cell; fragments share one denominator.
  d=self.definition([(0,0),(3,0),(3,3),(2,3),(2,1),(1,1),(1,3),(0,3)],spacing=2)
  self.assertAlmostEqual(d['areaM2'],7);self.assertEqual(len(d['cells']),4);self.assertTrue(any(len(c['trianglesUV'])>2 for c in d['cells']))
 def test_invalid_nonplanar_holes_and_budgets_are_refused(self):
  with self.assertRaises(ValidationError):self.definition([(0,0),(1,1),(0,1),(1,0)])
  with self.assertRaises(ValidationError):self.definition([(0,0),(1,0),(1,1),(0,1)],[[(2,2),(3,2),(3,3),(2,3)]])
  with self.assertRaises(ValidationError):cells([[0,0,0],[1,0,0],[1,1,.1],[0,1,0]],[],[0,1,0],[0,0,0],[1,0,0],.1)
  with self.assertRaises(ValidationError):self.definition([(0,0),(100,0),(100,100),(0,100)],spacing=.05)
 def test_float32_drawing_collapse_does_not_change_physical_values(self):
  from isimpa_workbench.polygon_sampling import decode_result,write_config
  receiver=ET.Element('receiver',ax='30',ay='1',az='1',bx='30',by='0',bz='1',cx='31',cy='0',cz='1');metadata=ET.Element('area')
  definition={'estimatorId':ESTIMATOR,'version':1,'gridU':1,'gridV':1,'areaM2':5e-8,'cells':[{'id':'grid-0-0','row':0,'col':0,'areaM2':5e-8,'trianglesUV':[[[0,0],[1e-7,0],[0,1]]]}]}
  write_config(receiver,metadata,definition)
  samples,owners,faces,measurement,drawing=decode_result(receiver,metadata,[[[30,0,1],[30,0,1],[30,1,1]]],[[7.]])
  self.assertEqual(samples,['grid-0-0']);self.assertEqual(owners,[0]);self.assertEqual(faces,[0]);self.assertGreater(drawing[0][1][0],30);self.assertEqual(measurement['cellAreasM2'],[5e-8])

class SamplingMigration(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.s=NativeService(Path(self.tmp.name),ROOT/'build/legacy/src/spps/spps');self.addCleanup(self.s.close);self.p=create(self.s);self.doc=self.s.documents[self.p['context']['documentId']];self.ids=[e['ref']['entityId']for e in self.p['entities']if e['ref']['kind']=='surface_receiver']
 def test_new_defaults_explicit_undo_and_legacy_export_refusal(self):
  self.assertTrue(all(self.doc.node_for(i).get(WB+'sampling_estimator')==ESTIMATOR for i in self.ids));upgrade(self.doc,self.ids,LEGACY);self.assertTrue(all(self.doc.node_for(i).get(WB+'sampling_estimator')==LEGACY for i in self.ids));self.doc.commands.undo();self.assertTrue(all(self.doc.node_for(i).get(WB+'sampling_estimator')==ESTIMATOR for i in self.ids))
  from isimpa_workbench.legacy_export import compatibility
  self.assertTrue(any('polygon-aware' in b for b in compatibility(self.doc)['blockers']))
 def test_old_absent_estimator_stays_legacy_and_unknown_engine_is_refused(self):
  from isimpa_workbench.fresh_preparation import export_config
  from isimpa_workbench.polygon_sampling import require_engine
  for i in self.ids:self.doc.node_for(i).attrib.pop(WB+'sampling_estimator')
  cfg,*_=export_config(self.doc);self.assertFalse(any(n.get('estimator')for n in cfg.findall('recepteurss/*')))
  upgrade(self.doc,self.ids);cfg,*_=export_config(self.doc)
  # An old engine prints usage and exits for an unsupported --capabilities flag.
  # Freeze that IPC response instead of depending on a machine-local executable.
  from unittest.mock import patch
  import subprocess
  legacy=Path(self.tmp.name)/'legacy-engine';legacy.write_bytes(b'legacy capability protocol control')
  response=subprocess.CompletedProcess([str(legacy),'--capabilities'],1,stdout='Usage: spps configuration.xml',stderr='')
  with patch('isimpa_workbench.polygon_sampling.subprocess.run',return_value=response) as invoked:
   with self.assertRaisesRegex(ValidationError,'lacks polygon-aware'):require_engine(cfg,legacy)
   invoked.assert_called_once()
 def test_required_feature_persists_and_old_readers_reject_it(self):
  p=call(self.s,'project.save',{},self.p['context']);path=self.s.assets[p['asset']['assetId']]
  import zipfile
  with zipfile.ZipFile(path)as z:m=json.loads(z.read('manifest.json'))
  self.assertIn('polygon-sampling-v1',m['requiredFeatures']);opened=call(self.s,'project.open',{'assetId':p['asset']['assetId']});self.assertTrue(all(e['samplingEstimator']==ESTIMATOR for e in opened['entities']if e['ref']['kind']=='surface_receiver'))
 def test_coplanar_pressure_source_is_rejected_without_changing_legacy(self):
  from isimpa_workbench.fresh_preparation import export_config
  from isimpa_workbench.polygon_sampling import validate_sources
  cfg,*_=export_config(self.doc);cfg.find('simulation').set('surf_receiv_method','1');cfg.find('sources/source').set('z','1.2')
  with self.assertRaisesRegex(ValidationError,'coplanar'):validate_sources(cfg)
  for node in cfg.findall('recepteurss/*'):node.attrib.pop('estimator',None)
  validate_sources(cfg)
 def test_classical_method_retains_its_own_sampling_definition(self):
  from isimpa_workbench.native_classical import ensure_configuration
  from isimpa_workbench.fresh_preparation import export_config
  ensure_configuration(self.s,self.p['context']['documentId']);cfg,*_=export_config(self.doc,method_id='ctr')
  self.assertFalse(any(n.get('estimator')==ESTIMATOR for n in cfg.findall('recepteurss/*')))
  self.assertTrue(all(a.get('estimator')=='classical-cover-grid-clipped-v1'for a in cfg.findall('workbench_mapping/area')))

if __name__=='__main__':unittest.main()
