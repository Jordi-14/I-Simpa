"""Run with only the packaged interpreter, service and scientific dependencies."""
from pathlib import Path
import sys,uuid,json,time
RES,OUT=map(Path,sys.argv[1:]);sys.dont_write_bytecode=True
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.desktop import DesktopFiles
from isimpa_workbench.native_analysis import inspect
s=NativeService(OUT/'session',RES/'engines/spps/spps',RES/'engines/tetgen/tetgen');f=DesktopFiles(s);proof={}
try:
 p=f.call('project.new',{'name':'Packaged polygon smoke','geometry':'box','dimensionsM':[12,9,4]})
 for kind,objects in [('source',[{'name':'S','positionM':[2,2,2]}]),('point_receiver',[{'name':'R','positionM':[6,4,1.2]}]),('surface_receiver',[{'name':'Audience','polygonM':[[1,1,1.2],[11,1,1.2],[10,8,1.2]],'spacingM':1}])]:p=f.call('entity.create',{'kind':kind,'objects':objects},p['context'])
 cap=f.call('engine.list',{},p['context'])[0];props={v['spec']['key']:v['value']for e in p['entities']if e['ref']==cap['methodEntity']for v in e['properties']};settings=[{'key':spec['key'],'value':{'nbparticules':3000,'duree_simulation':.2,'pasdetemps':.005,'random_seed':12345,'nbparticules_rendu':0}.get(spec['key'],props[spec['key']])}for spec in cap['settings']];p=f.call('method.configure',{'method':cap['methodEntity'],'settings':settings,'requestedBandIds':['band-1000'],'scope':p['calculationScope']},p['context']);cap=f.call('engine.list',{},p['context'])[0];req={'requestId':str(uuid.uuid4()),'context':p['context'],'requestedBandIds':['band-1000'],'methods':[{'configurationId':'packaged-v1','capabilityId':cap['capabilityId'],'capabilityVersion':cap['capabilityVersion'],'outputIds':['receiver_echograms','surface_levels'],**p['calculationScope'],'settings':settings}]};job=f.call('job.submit',{'request':req},p['context'])
 for _ in range(1200):
  job=f.call('job.get',{'jobId':job['jobId']})
  if job['state']in('succeeded','failed'):break
  time.sleep(.1)
 assert job['state']=='succeeded',job.get('message');p=s.snapshot(p['context']['documentId']);ds=f.call('result.list',{'runId':job['runId']},p['context']);d=next(d for d in ds if d.get('sampling'));assert d['sampling']['estimatorId']=='spps-polygon-area-v1';assert inspect(s,d['datasetId'],0)['areaM2']>0;assert any(v and v>0 for row in s.datasets[d['datasetId']]['rows']for v in row)
 ids=sorted(e['ref']['entityId']for e in p['entities']);dest=OUT/'Packaged Ω.isimpa';f.save(dest,p['context']);opened=f.open(dest);assert sorted(e['ref']['entityId']for e in opened['entities'])==ids;restored=f.call('result.list',{'runId':job['runId']},opened['context']);assert next(x for x in restored if x['datasetId']==d['datasetId'])['sampling']==d['sampling'];proof={'passed':True,'interpreter':sys.executable,'nativeSPPS':True,'freshTetGen':True,'sampler':'spps-polygon-area-v1','physicalCells':len(d['sampleIds']),'saveReopenExact':True,'inspectionAreaM2':inspect(s,d['datasetId'],0)['areaM2']}
finally:s.close();(OUT/'packaged-check.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
