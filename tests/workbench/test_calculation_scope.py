from pathlib import Path
import sys,tempfile,unittest,uuid,json,time,xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench import calculation_scope
from isimpa_workbench.authoring_import import attach_spectrum
from isimpa_workbench.legacy_export import compatibility
ROOT=Path(__file__).resolve().parents[2]
class CalculationSelectionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.s=NativeService(Path(self.tmp.name),ROOT/'build/legacy/src/spps/spps');self.addCleanup(self.s.close)
  self.p=self.call('project.new',{'name':'Scope controls','geometry':'box','dimensionsM':[10,8,3]})
  for kind,objects in [('source',[{'name':'S1','positionM':[2,2,1.5]},{'name':'S2','positionM':[7,2,1.5]}]),('point_receiver',[{'name':'R1','positionM':[3,5,1.2]},{'name':'R2','positionM':[6,5,1.2]}]),('surface_receiver',[{'name':'Audience','polygonM':[[1,1,1.2],[8,1,1.2],[4,6,1.2]]}])]:self.p=self.call('entity.create',{'kind':kind,'objects':objects},self.p['context'])
  self.doc=self.s.documents[self.p['context']['documentId']];self.sources=[e['ref']['entityId'] for e in self.p['entities'] if e['ref']['kind']=='source'];self.points=[e['ref']['entityId'] for e in self.p['entities'] if e['ref']['kind']=='point_receiver'];self.maps=[e['ref']['entityId'] for e in self.p['entities'] if e['ref']['kind']=='surface_receiver']
 def packet(self,op,args,context=None):return {'protocol':'isimpa.workbench/1','kind':'command','sessionId':self.s.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args,**({'context':context} if context else {})}
 def call(self,op,args,context=None):
  r=self.s.command(self.packet(op,args,context));self.assertEqual(r['status'],'ok',r);return r['result']
 def configure(self,scope):
  cap=self.call('engine.list',{'scope':scope},self.p['context'])[0];method=self.s.method(self.doc);values={s['key']:method.properties[s['key']].value for s in cap['settings']};values.update(nbparticules=3000,duree_simulation=.2,pasdetemps=.005)
  self.p=self.call('method.configure',{'method':cap['methodEntity'],'settings':[{'key':k,'value':v} for k,v in values.items()],'requestedBandIds':['band-1000'],'scope':scope},self.p['context']);return self.call('engine.list',{'scope':scope},self.p['context'])[0],values
 def run_scope(self,scope,outputs):
  cap,values=self.configure(scope);request={'requestId':str(uuid.uuid4()),'context':self.p['context'],'requestedBandIds':['band-1000'],'methods':[{'configurationId':'scope-test','capabilityId':cap['capabilityId'],'capabilityVersion':cap['capabilityVersion'],'outputIds':outputs,**scope,'settings':[{'key':k,'value':v} for k,v in values.items()]}]};job=self.call('job.submit',{'request':request},self.p['context']);deadline=time.time()+30
  while time.time()<deadline:
   job=self.call('job.get',{'jobId':job['jobId']})
   if job['state'] in ('succeeded','failed','cancelled','interrupted'):break
   time.sleep(.04)
  self.assertEqual(job['state'],'succeeded',job);return job
 def test_real_point_subset_and_combined_excitation(self):
  original=calculation_scope.actors(self.doc);scope={'sourceIds':self.sources,'receiverIds':[self.points[1],*self.maps]};job=self.run_scope(scope,['receiver_echograms']);native=ET.parse(self.s.jobs[job['jobId']]['directory']/'config.xml').getroot();self.assertEqual(len(native.findall('sources/source')),2);self.assertEqual(len(native.findall('recepteursp/recepteur_ponctuel')),1);self.assertEqual(len(native.findall('recepteurss/*')),0);self.assertEqual(len(job['datasetIds']),1);d=self.s.datasets[job['datasetIds'][0]]['descriptor'];self.assertEqual(d['receiverId'],self.points[1]);self.assertEqual(d['quantity']['sourceBasis'],'incoherent_sum');self.assertEqual(calculation_scope.actors(self.doc),original)
 def test_single_source_surface_only_omits_point_recording(self):
  scope={'sourceIds':[self.sources[0]],'receiverIds':self.maps};job=self.run_scope(scope,['surface_levels']);native=ET.parse(self.s.jobs[job['jobId']]['directory']/'config.xml').getroot();self.assertEqual(len(native.findall('sources/source')),1);self.assertEqual(len(native.findall('recepteursp/*')),0);self.assertEqual(len(job['datasetIds']),1);self.assertEqual(self.s.datasets[job['datasetIds'][0]]['descriptor']['receiverId'],self.maps[0]);self.assertEqual(len(calculation_scope.actors(self.doc)['sourceIds']),2)
 def test_scope_is_undoable_portable_and_separate_from_model(self):
  before=self.doc.project_xml();scope={'sourceIds':[self.sources[1]],'receiverIds':[self.points[0]]};self.configure(scope);self.assertEqual(self.p['calculationScope'],scope);self.call('project.undo',{},self.p['context']);self.assertEqual(self.doc.project_xml(),before);self.p=self.s.snapshot(self.p['context']['documentId']);self.configure(scope);saved=self.call('project.save',{},self.p['context']);new=ProjectDocument.open(self.s.assets[saved['asset']['assetId']]);self.assertEqual(calculation_scope.current(new),scope);self.assertEqual(calculation_scope.actors(new),calculation_scope.actors(self.doc));self.assertFalse(compatibility(new)['compatible'])
 def test_capability_uses_selected_sources_only(self):
  attach_spectrum(self.doc,self.sources[1],b'frequency_hz,lw_db\n500,70\n','Limited');self.s.revisions[self.p['context']['documentId']]+=1;self.p=self.s.snapshot(self.p['context']['documentId']);cap=self.call('engine.list',{'scope':{'sourceIds':[self.sources[0]],'receiverIds':self.points}},self.p['context'])[0];self.assertIn('band-1000',[b['id'] for b in cap['frequencies']['axis']['bands']]);both=self.call('engine.list',{'scope':{'sourceIds':self.sources,'receiverIds':self.points}},self.p['context'])[0];self.assertEqual([b['id'] for b in both['frequencies']['axis']['bands']],['band-500'])
 def test_prepared_unstarted_queue_survives_service_restart(self):
  from unittest.mock import patch
  scope={'sourceIds':[self.sources[0]],'receiverIds':[self.points[0]]};cap,values=self.configure(scope)
  request={'requestId':str(uuid.uuid4()),'context':self.p['context'],'requestedBandIds':['band-1000'],'methods':[{'configurationId':'queue-recovery','capabilityId':cap['capabilityId'],'capabilityVersion':cap['capabilityVersion'],'outputIds':['receiver_echograms'],**scope,'settings':[{'key':k,'value':v} for k,v in values.items()]}]}
  with patch.object(self.s.supervisor,'submit'):
   job=self.call('job.submit',{'request':request},self.p['context'])
  folder=self.s.jobs[job['jobId']]['directory'];(folder/'job.json').write_text(json.dumps({'run_id':job['runId'],'state':'queued','message':'Frozen calculation queued'}));self.s.close()
  restored=NativeService(Path(self.tmp.name),ROOT/'build/legacy/src/spps/spps',resume=True)
  try:
   self.assertIn(job['jobId'],restored.jobs);deadline=time.time()+30
   while time.time()<deadline:
    recovered=restored.job(job['jobId'])
    if recovered['state'] in ('succeeded','failed','interrupted'):break
    time.sleep(.04)
   self.assertEqual(recovered['state'],'succeeded',recovered);self.assertEqual(recovered['capture']['request'],job['capture']['request']);self.assertEqual(len(recovered['datasetIds']),1)
  finally:restored.close()
 def test_invalid_or_disabled_sources_are_rejected_without_edits(self):
  before=self.doc.project_xml()
  for ids in [[self.sources[0],self.sources[0]],['foreign'],self.points]:
   r=self.s.command(self.packet('engine.list',{'scope':{'sourceIds':ids,'receiverIds':self.points}},self.p['context']));self.assertEqual(r['status'],'error')
  self.assertEqual(self.doc.project_xml(),before)
if __name__=='__main__':unittest.main()
