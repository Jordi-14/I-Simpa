import copy,json,math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.frequency_selection import selected_columns,sum_rows
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.wire_contract import ProtocolError,validate,accepts_page
from isimpa_workbench.acoustic_analysis import analyse

class FrequencySelectionTests(unittest.TestCase):
 def setUp(self):
  self.d=json.loads((Path(__file__).parent/'fixtures/wire-v1.json').read_text())['dataset']
  self.d['bandAxis']=NativeService.axis(None,[800,1000,1250])
  self.d['quantity'].update(spectralAggregation='energy_sum',unit='Pa²',referenceValue=4e-10,referenceUnit='Pa²',weighting='Z',calibration='declared')
  self.d['values']['shape']=[2,3];self.d['values']['bytes']=48
  self.d['validity']['shape']=[2,3];self.d['validity']['bytes']=6
 def test_legacy_and_broadband(self):
  self.assertEqual(selected_columns(self.d,None,'band-1000'),[1])
  self.assertEqual(selected_columns(self.d,{'kind':'broadband'},'band-800'),[0,1,2])
  self.assertEqual(sum_rows([[1,2,3],[0,0,0]],[0,1,2]),[6,0])
 def test_no_skipped_band_or_reversed_or_missing_endpoint(self):
  for lo,hi in [(1250,800),(800,1200)]:
   with self.assertRaises(ProtocolError):selected_columns(self.d,{'kind':'range','fromHz':lo,'toHz':hi},'band-800')
  self.d['bandAxis']=NativeService.axis(None,[800,1250])
  with self.assertRaises(ProtocolError):selected_columns(self.d,{'kind':'range','fromHz':800,'toHz':1250},'band-800')
  self.assertEqual(selected_columns(self.d,{'kind':'broadband'},'band-800'),[0,1])
 def test_endpoint_inclusion_and_one_band_range(self):
  self.assertEqual(selected_columns(self.d,{'kind':'range','fromHz':800,'toHz':1250},'band-800'),[0,1,2])
  self.assertEqual(selected_columns(self.d,{'kind':'range','fromHz':1000,'toHz':1000},'band-1000'),[1])
 def test_bad_values_propagate(self):
  self.assertEqual(sum_rows([[None,1],[0,0],[1,-1],[float('nan'),1]],[0,1]),[None,0,None,None])
 def test_non_additive_quantities_reject(self):
  for patch in [{'spectralAggregation':'none'},{'normalization':'own_peak'},{'unit':'s'},{'calibration':'unknown'},{'weighting':'A'}]:
   d=copy.deepcopy(self.d);d['quantity'].update(patch)
   with self.assertRaises(ProtocolError):selected_columns(d,{'kind':'broadband'},'band-800')
 def test_details_derive_from_sum_not_average(self):
  service=NativeService.__new__(NativeService);service.documents={}
  rows=[[math.exp(-i*.1),math.exp(-i*.2),math.exp(-i*.3)] for i in range(200)]
  service.datasets={'dataset-1':{'descriptor':self.d,'rows':rows,'step':.005,'mode':'Energetic'}}
  args=dict(datasetId='dataset-1',runId='run-1',bandId='band-800',frequencySelection={'kind':'broadband'},generation=4)
  actual=service.dispatch({'op':'result.details','args':args})
  self.assertEqual(actual['schroederDb'],analyse(sum_rows(rows,[0,1,2]),.005,'Energetic')['schroederDb'])
  validate(actual,'AcousticAnalysis')
 def test_pages_echo_selection_and_guard_stale_ranges(self):
  service=NativeService.__new__(NativeService);service.documents={};service.datasets={'dataset-1':{'descriptor':self.d,'rows':[[1,2,3],[4,5,6]]}}
  args=dict(datasetId='dataset-1',runId='run-1',bandId='band-800',frequencySelection={'kind':'broadband'},generation=4,queryId='query-1',offset=0,limit=1)
  page=service.dispatch({'op':'result.query','args':args});self.assertEqual(page['values'],[6]);self.assertEqual(page['total'],2);self.assertTrue(accepts_page(page,args));self.assertFalse(accepts_page(page,{**args,'frequencySelection':{'kind':'range','fromHz':800,'toHz':1000}}))
 def test_list_selection_not_in_contract(self):
  with self.assertRaises(ProtocolError):validate({'kind':'range','fromHz':800,'toHz':1250,'bands':[800,1250]},'FrequencySelection')
if __name__=='__main__':unittest.main()
