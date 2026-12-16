from pathlib import Path
import sys,tempfile,uuid,time,json,copy,unittest,hashlib,zipfile,xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_analysis import query,inspect,context
from isimpa_workbench.model import ProjectDocument
ROOT=Path(__file__).resolve().parents[2]
def packet(s,op,args,ctx=None):return {'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args,**({'context':ctx} if ctx else {})}
def call(s,op,args,ctx=None):
 r=s.command(packet(s,op,args,ctx));assert r['status']=='ok',r;return r['result']
def definition(a,b,kind='maps'):
 return {'id':str(uuid.uuid4()),'name':'Baseline versus treatment','referenceRunId':a,'alternativeRunId':b,'kind':kind,'metric':'total_spl','frequencySelection':{'kind':'single','hz':1000},'groups':None,'referenceReceiverId':None,'alternativeReceiverId':None,'pairing':'matched','view':'side' if kind=='maps' else 'overlay','relative':False,'legend':{'mode':'manual','min':40,'max':80,'differenceLimit':6}}
def create(s):
 p=call(s,'project.new',{'name':'Native study fixture','geometry':'box','dimensionsM':[10,8,3]})
 for kind,objects in [('source',[{'name':'Speaker','positionM':[2,2,1.5]}]),('point_receiver',[{'name':'Listener','positionM':[6,5,1.2]}]),('surface_receiver',[{'name':'Stalls','group':'Stalls','polygonM':[[1,1,1.2],[9,1,1.2],[8,7,1.2]],'spacingM':1},{'name':'Balcony','group':'Balcony','polygonM':[[1,1,2.2],[9,1,2.2],[8,7,2.2]],'spacingM':1}])]:p=call(s,'entity.create',{'kind':kind,'objects':objects},p['context'])
 return p
def material(s,p,name):
 doc=s.documents[p['context']['documentId']];m=next(m for m in doc.materials() if name in m.label);return call(s,'material.assign',{'surfaces':[e['ref'] for e in p['entities'] if e['ref']['kind']=='surface'],'material':next(e['ref'] for e in p['entities'] if e['ref']['entityId']==m.ref.entity_id),'side':'front'},p['context'])
def run(s,p,duration=1.5):
 cap=call(s,'engine.list',{},p['context'])[0];props={v['spec']['key']:v['value'] for e in p['entities'] if e['ref']['kind']=='method' for v in e['properties']};settings=[{'key':spec['key'],'value':{'nbparticules':10000,'duree_simulation':duration,'pasdetemps':.005}.get(spec['key'],props[spec['key']])} for spec in cap['settings']];p=call(s,'method.configure',{'method':cap['methodEntity'],'settings':settings,'requestedBandIds':['band-500','band-1000','band-2000']},p['context']);cap=call(s,'engine.list',{},p['context'])[0];req={'requestId':str(uuid.uuid4()),'context':p['context'],'requestedBandIds':['band-500','band-1000','band-2000'],'methods':[{'configurationId':'native-spps','capabilityId':cap['capabilityId'],'capabilityVersion':cap['capabilityVersion'],'outputIds':['receiver_echograms','surface_levels'],**p['calculationScope'],'settings':settings}]};job=call(s,'job.submit',{'request':req},p['context']);deadline=time.time()+40
 while time.time()<deadline:
  job=call(s,'job.get',{'jobId':job['jobId']})
  if job['state'] in ('succeeded','failed'):break
  time.sleep(.025)
 assert job['state']=='succeeded',job
 return p,job
class NativeStudyCommands(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.s=NativeService(Path(self.tmp.name),ROOT/'build/legacy/src/spps/spps',resume=True);self.addCleanup(self.s.close);self.p=create(self.s)
 def test_scenario_isolation_and_cross_scenario_undo(self):
  a=self.p;p=call(self.s,'scenario.duplicate',{'name':'Treatment'},a['context']);sid=p['context']['scenarioId'];refs=[e['ref'] for e in p['entities'] if e['ref']['kind']=='surface'];call(self.s,'selection.set',{'expectedSelectionRevision':p['selectionRevision'],'entities':refs},p['context']);p=self.s.snapshot(p['context']['documentId']);source=next(e['ref'] for e in p['entities'] if e['ref']['kind']=='source');p=call(self.s,'entity.update',{'entity':source,'changes':[{'key':'position.x','value':4}]},p['context']);baseline=call(self.s,'scenario.activate',{'scenarioId':a['context']['scenarioId']},p['context']);old=next(e for e in baseline['entities'] if e['ref']['entityId']==source['entityId']);self.assertEqual(next(v['value'] for v in old['properties'] if v['spec']['key']=='position.x'),2)
  undone=call(self.s,'project.undo',{},baseline['context']);self.assertEqual(undone['context']['scenarioId'],sid);e=next(e for e in undone['entities'] if e['ref']['entityId']==source['entityId']);self.assertEqual(next(v['value'] for v in e['properties'] if v['spec']['key']=='position.x'),2)
 def test_complete_modern_study_roundtrip_and_recovery(self):
  p=call(self.s,'scenario.duplicate',{'name':'Treatment'},self.p['context']);source=next(e['ref'] for e in p['entities'] if e['ref']['kind']=='source');p=call(self.s,'entity.update',{'entity':source,'changes':[{'key':'position.x','value':4}]},p['context']);saved=call(self.s,'project.save',{},p['context']);opened=call(self.s,'project.open',{'assetId':saved['asset']['assetId']});self.assertEqual([r['name'] for r in opened['study']['scenarios']],['Baseline','Treatment']);self.assertFalse(opened['dirty']);self.assertEqual(opened['context']['scenarioId'],p['context']['scenarioId']);self.s.close();restored=NativeService(Path(self.tmp.name),ROOT/'build/legacy/src/spps/spps',resume=True)
  try:
   p=restored.snapshot(restored.active_document_id);self.assertEqual(len(p['study']['scenarios']),2);self.assertFalse(p['dirty'])
  finally:restored.close()
 def test_legacy_export_refuses_scenario_loss(self):
  p=call(self.s,'scenario.duplicate',{'name':'Treatment'},self.p['context']);report=call(self.s,'project.legacy_check',{},p['context']);self.assertFalse(report['compatible']);self.assertTrue(any('multi-scenario' in r for r in report['blockers']))
 def test_duplicate_names_and_stale_scenario_commands_are_rejected(self):
  p=call(self.s,'scenario.duplicate',{'name':'Treatment'},self.p['context']);r=self.s.command(packet(self.s,'scenario.duplicate',{'name':'Treatment'},p['context']));self.assertEqual(r['status'],'error');r=self.s.command(packet(self.s,'scenario.rename',{'scenarioId':p['context']['scenarioId'],'name':'Other'},self.p['context']));self.assertEqual(r['error']['code'],'stale_context')
class NativeStudyData(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.s=NativeService(Path(cls.tmp.name),ROOT/'build/legacy/src/spps/spps');p=material(cls.s,create(cls.s),'20%');p,cls.a=run(cls.s,p);p=call(cls.s,'scenario.duplicate',{'name':'More absorption'},p['context']);p=material(cls.s,p,'30%');cls.p,cls.b=run(cls.s,p,2.0);cls.spec=definition(cls.a['runId'],cls.b['runId'])
  base=call(cls.s,'scenario.activate',{'scenarioId':cls.p['study']['scenarios'][0]['id']},cls.p['context']);source=next(e['ref'] for e in base['entities'] if e['ref']['kind']=='source');power=next(v['value'] for e in base['entities'] if e['ref']==source for v in e['properties'] if v['spec']['key']=='spectrum.cumul.lw');base=call(cls.s,'entity.update',{'entity':source,'changes':[{'key':'spectrum.cumul.lw','value':power+3}]},base['context']);base,cls.gain=run(cls.s,base);base=call(cls.s,'project.undo',{},base['context']);base=call(cls.s,'entity.duplicate',{'entities':[source],'offsetM':[0,0,0]},base['context']);base,cls.multiple=run(cls.s,base);call(cls.s,'project.undo',{},base['context'])
 @classmethod
 def tearDownClass(cls):cls.s.close();cls.tmp.cleanup()
 def test_real_native_maps_match_cells_and_use_common_window(self):
  r=query(self.s,self.spec);self.assertTrue(r['differenceAvailable']);self.assertEqual(r['eligibility']['status'],'compatible');self.assertGreater(r['matchedSamples'],0);self.assertEqual(r['matchedSamples']+r['excludedSamples'],66);self.assertIn('1.5 s',r['windowLabel']);self.assertTrue(any('common integration window' in n for n in r['eligibility']['notices']));self.assertTrue(any(c['category']=='Material assignments' for c in r['changes']))
 def test_groups_filter_only_captured_observations(self):
  r=query(self.s,{**self.spec,'groups':['Stalls']});self.assertEqual(len(r['referenceMap']['surfaces']),1);self.assertGreater(r['matchedSamples'],0);self.assertEqual(r['referenceMap']['samples'],33);empty=query(self.s,{**self.spec,'groups':[]});self.assertFalse(empty['differenceAvailable']);self.assertEqual(empty['referenceMap']['samples'],0)
 def test_self_comparison_is_zero_on_finite_matched_cells(self):
  d=next(d['descriptor'] for d in self.s.datasets.values() if d['descriptor']['runId']==self.a['runId'] and d['descriptor']['kind']=='scalar_band');record=self.s.datasets[d['datasetId']];old=record['rows'];spec=definition(self.a['runId'],self.a['runId']);r=query(self.s,spec);self.assertTrue(all(v is None or abs(v)<1e-12 for surf in r['referenceMap']['surfaces'] for v in surf['differences']))
 def test_real_source_gain_retains_expected_level_difference(self):
  r=query(self.s,definition(self.a['runId'],self.gain['runId']));values=[v for surface in r['referenceMap']['surfaces'] for v in surface['differences'] if v is not None];self.assertTrue(values);self.assertAlmostEqual(sum(values)/len(values),3,delta=.05)
 def test_one_and_two_source_alternatives_are_comparable(self):
  r=query(self.s,definition(self.a['runId'],self.multiple['runId']));self.assertTrue(r['differenceAvailable']);self.assertTrue(any('Source count changed' in n for n in r['eligibility']['notices']))
 def test_captured_inspection_retains_source_pose_group_and_spectrum(self):
  d=next(d['descriptor'] for d in self.s.datasets.values() if d['descriptor']['runId']==self.a['runId'] and d['descriptor']['kind']=='scalar_band');r=inspect(self.s,d['datasetId'],0);self.assertEqual(r['context']['sources'][0]['positionM'],[2,2,1.5]);self.assertEqual(r['group'],'Stalls');self.assertEqual(len(r['spectrum']),3);self.assertTrue(all(b['raw'] is not None for b in r['spectrum']))
 def test_response_metrics_are_independent_and_real(self):
  d=next(d['descriptor'] for d in self.s.datasets.values() if d['descriptor']['runId']==self.a['runId'] and d['descriptor']['kind']=='energy_time');r=query(self.s,{**self.spec,'kind':'responses','referenceReceiverId':d['receiverId'],'alternativeReceiverId':d['receiverId']});self.assertIsNotNone(r['referenceResponse']);self.assertTrue(any(m['id']=='t20' and m['difference'] is not None for m in r['metrics']));self.assertTrue(all(m['difference'] is None or abs(m['difference']-(m['alternative']-m['reference']))<1e-10 for m in r['metrics']))
 def test_changed_measurement_radius_blocks_automatic_delta(self):
  cfg=__import__('isimpa_workbench.native_analysis',fromlist=['config']).config(self.s,self.b['runId']);sim=cfg.find('simulation');old=sim.get('rayon_recepteurp');sim.set('rayon_recepteurp','.6')
  try:
   r=query(self.s,{**self.spec,'kind':'responses'});self.assertFalse(r['differenceAvailable']);self.assertTrue(any('volume/radius' in reason for reason in r['eligibility']['reasons']))
  finally:sim.set('rayon_recepteurp',old)
 def test_changed_room_mesh_hash_does_not_block_fixed_observations(self):
  capture=self.s.jobs[self.b['runId']]['dto']['capture'];old=capture['geometryHash'];capture['geometryHash']='a'*64
  try:self.assertTrue(query(self.s,self.spec)['differenceAvailable'])
  finally:capture['geometryHash']=old
 def test_unknown_calibration_blocks_absolute_cell_differences(self):
  records=[r for r in self.s.datasets.values() if r['descriptor']['runId']==self.b['runId'] and r['descriptor']['kind']=='scalar_band'];old=[copy.deepcopy(r['descriptor']['quantity']) for r in records]
  try:
   for r in records:r['descriptor']['quantity']['calibration']='unknown'
   result=query(self.s,self.spec);self.assertFalse(result['differenceAvailable']);self.assertFalse(result['sharedScale']);self.assertTrue(any('calibrat' in x for x in result['eligibility']['reasons']))
  finally:
   for r,value in zip(records,old):r['descriptor']['quantity']=value
 def test_moved_receiver_requires_explicit_location_pair(self):
  r=next(r for r in self.s.datasets.values() if r['descriptor']['runId']==self.b['runId'] and r['descriptor']['kind']=='energy_time');d=r['descriptor'];old=d['positionM'];d['positionM']=[old[0]+1,*old[1:]]
  try:
   result=query(self.s,{**self.spec,'kind':'responses'});self.assertFalse(result['differenceAvailable']);explicit=query(self.s,{**self.spec,'kind':'responses','pairing':'explicit'});self.assertTrue(explicit['differenceAvailable']);self.assertTrue(any('different receiver positions' in x for x in explicit['eligibility']['notices']))
  finally:d['positionM']=old
 def test_unequal_native_bin_widths_report_separate_energy_charts(self):
  from isimpa_workbench.native_analysis import config
  from isimpa_workbench.native_reporting import render
  sim=config(self.s,self.b['runId']).find('simulation');old=sim.get('pasdetemps');sim.set('pasdetemps','.01')
  try:
   spec={**self.spec,'kind':'responses'};result=query(self.s,spec);self.assertTrue(any('Time-bin widths differ' in x for x in result['eligibility']['notices']));data=render(self.s,{'id':str(uuid.uuid4()),'name':'Unequal bins','comparison':spec,'includeInputs':False,'includeValues':False,'notes':'','htmlSha256':None});self.assertIn(b'Separate native bin-energy charts',data);self.assertEqual(data.count(b'aria-label="Native energy response overlay"'),2)
  finally:sim.set('pasdetemps',old)
 def test_failed_cancelled_and_saved_active_runs_reopen_without_starting(self):
  extra=[]
  try:
   for state in ('failed','cancelled','interrupted','running'):
    jid=str(uuid.uuid4());extra.append(jid);j={**self.s.jobs[self.a['runId']],'dto':copy.deepcopy(self.a),'imported':True};j['dto'].update(jobId=jid,runId=jid,state=state,datasetIds=[],failureCode='test_failure' if state=='failed' else None);j['dto']['capture']['runId']=jid;self.s.jobs[jid]=j
   p=self.s.snapshot(self.s.active_document_id);saved=call(self.s,'project.save',{},p['context']);path=self.s.assets[saved['asset']['assetId']]
   with tempfile.TemporaryDirectory() as folder:
    fresh=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
    try:
     asset=fresh.upload('study.isimpa',path.read_bytes());call(fresh,'project.open',{'assetId':asset['assetId']});restored=[fresh.job(jid) for jid in extra];self.assertEqual([j['state'] for j in restored],['failed','cancelled','interrupted','interrupted']);self.assertEqual(restored[-1]['failureCode'],'saved_incomplete_run');self.assertEqual(self.s.jobs[extra[-1]]['dto']['state'],'running');self.assertTrue(all(not j['datasetIds'] for j in restored));self.assertTrue(all(list((fresh.jobs[jid]['directory']/'logs').glob('*.log')) for jid in extra));self.assertTrue(all(fresh.jobs[jid].get('imported') for jid in extra))
    finally:fresh.close()
  finally:
   for jid in extra:self.s.jobs.pop(jid,None)
 def test_report_and_comparison_reopen_with_exact_report_bytes(self):
  p=self.s.snapshot(self.s.active_document_id);p=call(self.s,'comparison.save',{'definition':self.spec},p['context']);report={'id':str(uuid.uuid4()),'name':'Native reference report','comparison':self.spec,'includeInputs':True,'includeValues':False,'notes':'<script>must be escaped</script>','htmlSha256':None,'sections':[{**self.spec,'kind':'responses'}]};p=call(self.s,'report.save',{'definition':report},p['context']);stored=p['study']['reports'][-1];asset=call(self.s,'report.export',{'definition':stored},p['context']);data=self.s.assets[asset['assetId']].read_bytes();self.assertIn(b'&lt;script&gt;',data);self.assertIn(b'Acoustic metrics',data);saved=call(self.s,'project.save',{},p['context']);opened=call(self.s,'project.open',{'assetId':saved['asset']['assetId']});self.assertEqual(len(opened['study']['scenarios']),2);self.assertTrue(opened['study']['comparisons']);asset2=call(self.s,'report.export',{'definition':opened['study']['reports'][-1]},opened['context']);self.assertEqual(asset['sha256'],asset2['sha256'])
if __name__=='__main__':unittest.main()
