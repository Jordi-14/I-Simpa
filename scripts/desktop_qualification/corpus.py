"""Run with the bundled interpreter and bundled service, using protected copies."""
from pathlib import Path
import sys,json,time,uuid,hashlib,os,resource,traceback,math
sys.dont_write_bytecode=True
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.desktop import DesktopFiles
RES=Path(sys.argv[1]);ROOT=Path(sys.argv[2]);OUT=Path(sys.argv[3]);OUT.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
fixtures=[('legacy-tutorial',ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj'),('elmia-hall',ROOT/'build/native-web/public-projects/elmia-hall.proj'),('laboratori',ROOT.parent/'Native workflow review/Native authoring/Laboratori.isimpa'),('procedural-shoebox',None)]
if '--procedural' in sys.argv:fixtures=[('procedural-shoebox',None)]
report={'runtime':sys.executable,'resources':str(RES),'cases':[],'scope':'Bounded operational corpus; fixed1kHz/seed, not convergence/scientific equivalence.'}
for name,fixture in fixtures:
 print('START',name,flush=True);case={'name':name,'source':str(fixture) if fixture else 'native generated 12×9×4m box','sourceSha256':sha(fixture) if fixture else None,'timingsSeconds':{},'checks':[]};folder=OUT/name;folder.mkdir(exist_ok=True);s=NativeService(folder/'session',RES/'engines/spps/spps',RES/'engines/tetgen/tetgen',resume=True);f=DesktopFiles(s)
 def timed(label,fn):
  t=time.perf_counter();v=fn();case['timingsSeconds'][label]=round(time.perf_counter()-t,4);return v
 try:
  if fixture:p=timed('open',lambda:f.open(fixture))
  else:
   p=timed('create',lambda:f.call('project.new',{'name':'Procedural room','geometry':'box','dimensionsM':[12,9,4]}))
   for kind,objects in [('source',[{'name':'S','positionM':[2,2,1.5]}]),('point_receiver',[{'name':'R','positionM':[5,4,1.2]}])]:p=f.call('entity.create',{'kind':kind,'objects':objects},p['context'])
  identity=sorted(e['ref']['entityId']for e in p['entities']);case['entities']=len(identity);case['sourceBytes']=fixture.stat().st_size if fixture else 0
  caps=timed('capabilities',lambda:f.call('engine.list',{},p['context']));cap=next(c for c in caps if c['methodId']=='spps');method=next(e for e in p['entities']if e['ref']==cap['methodEntity']);values={x['spec']['key']:x['value']for x in method['properties']};settings=[{'key':spec['key'],'value':{'nbparticules':5000,'duree_simulation':.5,'pasdetemps':.005,'random_seed':12345,'nbparticules_rendu':0}.get(spec['key'],values.get(spec['key']))}for spec in cap['settings']]
  p=timed('configure',lambda:f.call('method.configure',{'method':cap['methodEntity'],'settings':settings,'requestedBandIds':['band-1000'],'scope':p['calculationScope']},p['context']));cap=next(c for c in f.call('engine.list',{'scope':p['calculationScope']},p['context'])if c['methodId']=='spps')
  outs=[o['outputId']for o in cap['outputs']if o['availability']=='available'];assert outs,'No available outputs';req={'requestId':str(uuid.uuid4()),'context':p['context'],'requestedBandIds':['band-1000'],'methods':[{'configurationId':'corpus-spps','capabilityId':cap['capabilityId'],'capabilityVersion':cap['capabilityVersion'],'outputIds':outs,**p['calculationScope'],'settings':settings}]}
  start=time.perf_counter();job=timed('submit',lambda:f.call('job.submit',{'request':req},p['context']))
  for _ in range(1200):
   job=f.call('job.get',{'jobId':job['jobId']})
   if job['state'] in ('succeeded','failed','cancelled','interrupted'):break
   time.sleep(.1)
  case['timingsSeconds']['freshPreparationAndRun']=round(time.perf_counter()-start,4);case['jobId']=job['jobId'];case['jobState']=job['state'];assert job['state']=='succeeded',job.get('message');case['checks'].append('Fresh geometry preparation, TetGen and actual SPPS')
  p=s.snapshot(s.active_document_id);datasets=timed('resultList',lambda:f.call('result.list',{'runId':job['runId']},p['context']));case['datasets']=len(datasets);case['readyDatasets']=sum(d.get('status')=='ready'for d in datasets);assert case['readyDatasets']>0
  energies=[v for record in s.datasets.values() if record['descriptor']['runId']==job['runId'] and record['descriptor']['kind']=='energy_time' for row in record['rows'] for v in row if isinstance(v,(int,float)) and math.isfinite(v)]
  case['positiveResponseSamples']=sum(v>0 for v in energies);assert case['positiveResponseSamples']>0,'No positive point-response energy';case['checks'].append('Actual point-response energy is finite and nonzero')
  case['checks'].append('Typed actual results available');dest=folder/'Study Ω.isimpa';saved=timed('save',lambda:f.save(dest,p['context']));case['savedBytes']=dest.stat().st_size;assert not saved['project']['dirty']
  reopened=timed('reopen',lambda:f.open(dest));assert sorted(e['ref']['entityId']for e in reopened['entities'])==identity;case['checks'].append('Exact entity identities and complete save/reopen');case['processPeakRSSCumulativeBytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;case['passed']=True
 except Exception as e:case['passed']=False;case['error']=str(e);case['traceback']=traceback.format_exc();print('FAILED',name,str(e),flush=True)
 finally:
  s.close();case['originalUnchanged']=(sha(fixture)==case['sourceSha256']) if fixture else True;assert case['originalUnchanged'];report['cases'].append(case);(OUT/'corpus.json').write_text(json.dumps(report,indent=2));print('END',name,case.get('passed'),case['timingsSeconds'],flush=True)
print(json.dumps([(c['name'],c['passed'])for c in report['cases']]))
