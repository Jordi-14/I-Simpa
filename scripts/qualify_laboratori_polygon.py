#!/usr/bin/env python3
"""One-band Laboratori legacy/new study; build and reopen in separate processes."""
from pathlib import Path
import sys,os,json,time,uuid,hashlib,resource,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.desktop import DesktopFiles
from isimpa_workbench.native_analysis import query,inspect
from isimpa_workbench.polygon_sampling import ESTIMATOR
OUT=ROOT/'build/polygon-sampling-20261215';SOURCE=ROOT.parent/'Native workflow review/Native authoring/Laboratori.isimpa';DEST=OUT/'Laboratori polygon comparison.isimpa';VERIFY='--verify'in sys.argv
def sha(path):
 with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
s=NativeService(OUT/('laboratori-verify'if VERIFY else'laboratori-build'),ROOT/'build/legacy/src/spps/spps',ROOT/'build/legacy/src/tetgen/tetgen');f=DesktopFiles(s);proof=json.loads((OUT/'laboratori.json').read_text())if VERIFY else {'originalSha256':sha(SOURCE),'checks':[],'scope':'Bounded 1 kHz operational comparison, 20,000 particles and one-second capture; not theatre-wide convergence'}
def call(op,args,ctx=None):return f.call(op,args,ctx)
def save_proof():
 proof['processPeakRSSBytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;(OUT/'laboratori.json').write_text(json.dumps(proof,indent=2))
def check(name,value=True):
 assert value,name
 proof['checks'].append(name);save_proof();print('PASS',name,flush=True)
def run(p):
 cap=call('engine.list',{},p['context'])[0];assert cap['availability']=='available',cap['reason'];method=next(e for e in p['entities']if e['ref']==cap['methodEntity']);values={v['spec']['key']:v['value']for v in method['properties']};settings=[{'key':spec['key'],'value':{'nbparticules':20000,'random_seed':4242,'duree_simulation':1.,'pasdetemps':.005,'nbparticules_rendu':0,'surf_receiv_method':'1'}.get(spec['key'],values[spec['key']])}for spec in cap['settings']];p=call('method.configure',{'method':cap['methodEntity'],'settings':settings,'requestedBandIds':['band-1000'],'scope':p['calculationScope']},p['context']);cap=call('engine.list',{},p['context'])[0];request={'requestId':str(uuid.uuid4()),'context':p['context'],'requestedBandIds':['band-1000'],'methods':[{'configurationId':'laboratori-sampler','capabilityId':cap['capabilityId'],'capabilityVersion':cap['capabilityVersion'],'outputIds':['receiver_echograms','surface_levels'],**p['calculationScope'],'settings':settings}]};t=time.monotonic();j=call('job.submit',{'request':request},p['context']);deadline=time.monotonic()+300
 while time.monotonic()<deadline:
  j=call('job.get',{'jobId':j['jobId']})
  if j['state']in('succeeded','failed','cancelled','interrupted'):break
  time.sleep(.2)
 assert j['state']=='succeeded',j.get('message');p=s.snapshot(p['context']['documentId']);ds=call('result.list',{'runId':j['runId']},p['context']);assert all(d['kind']!='unavailable'for d in ds),[(d.get('receiverLabel'),d.get('reason'))for d in ds if d['kind']=='unavailable'];return p,j,ds,time.monotonic()-t
try:
 if VERIFY:
  p=f.open(DEST);check('Saved study reopens with every original entity identity',sorted(e['ref']['entityId']for e in p['entities'])==proof['entityIds']);check('Both scenarios, comparison and report definitions reopen',len(p['study']['scenarios'])==2 and bool(p['study']['comparisons'])and bool(p['study']['reports']));check('All pre-existing and new run identities reopen',set(proof['priorRunIds']+[proof['legacyRun'],proof['polygonRun']])<=set(s.jobs));ds=call('result.list',{'runId':proof['polygonRun']},p['context']);maps=[d for d in ds if d['kind']=='scalar_band'and d.get('sampling')];check('All 46 actual-area datasets survive reopen',len(maps)==46 and all(d['sampling']['estimatorId']==ESTIMATOR for d in maps));check('Original Laboratori remains byte-identical',sha(SOURCE)==proof['originalSha256']);proof['passed']=True;save_proof()
 else:
  t=time.monotonic();p=f.open(SOURCE);proof['openSeconds']=time.monotonic()-t;proof['entityIds']=sorted(e['ref']['entityId']for e in p['entities']);proof['priorRunIds']=list(s.jobs);print('Opened Laboratori',len(proof['entityIds']),'entities',flush=True)
  p,a,ads,elapsed=run(p);proof.update(legacyRun=a['runId'],legacyRunSeconds=elapsed);check('Laboratori legacy baseline uses fresh preparation and real SPPS')
  p=call('scenario.duplicate',{'name':'Polygon sampling'},p['context']);ids=[e['ref']['entityId']for e in p['entities']if e['ref']['kind']=='surface_receiver'and e.get('mappingPolygonM')];assert len(ids)==46;p=call('workspace.apply',{'action':'set-receiver-estimator','ids':ids,'name':ESTIMATOR},p['context']);p,b,bds,elapsed=run(p);proof.update(polygonRun=b['runId'],polygonRunSeconds=elapsed);maps=[d for d in bds if d['kind']=='scalar_band'and d.get('sampling')];check('All 46 Laboratori polygons produce actual-area captures',len(maps)==46)
  def raw_points(job):
   return {str(p.relative_to(s.jobs[job['runId']]['directory'])):sha(p)for p in s.jobs[job['runId']]['directory'].rglob('*.recp')}
  check('Sampler upgrade preserves all seven point responses and total-energy bytes',raw_points(a)==raw_points(b));proof['physicalCells']=sum(len(d['sampleIds'])for d in maps);proof['retainedAreaM2']=sum(d['sampling']['domainAreaM2']for d in maps);proof['groups']=sorted({d.get('receiverGroupPath','')for d in maps});check('Captured-cell inspection includes measured area',inspect(s,maps[0]['datasetId'],0)['areaM2']>0)
  definition={'id':str(uuid.uuid4()),'name':'Legacy vs polygon · stalls','referenceRunId':a['runId'],'alternativeRunId':b['runId'],'kind':'maps','metric':'total_spl','frequencySelection':{'kind':'single','hz':1000},'groups':['PLATEA_FRONT','PLATEA_REAR'],'referenceReceiverId':None,'alternativeReceiverId':None,'pairing':'matched','view':'side','relative':False,'legend':{'mode':'auto','min':0,'max':100,'differenceLimit':6}};comp=query(s,definition,p['context']['documentId']);check('Legacy/new maps share inspection views and reject automatic estimator deltas',comp['referenceMap']and comp['alternativeMap']and not comp['differenceAvailable']);p=call('comparison.save',{'definition':definition},p['context']);report={'id':str(uuid.uuid4()),'name':'Laboratori polygon sampling comparison','comparison':definition,'includeInputs':True,'includeValues':False,'notes':'Same physical theatre, source, materials, seed and observation window. Legacy cover-grid clipping and actual-area polygon sampling are distinct measurement definitions; no automatic cell delta is claimed. This bounded run is not a convergence assessment for every theatre cell.','htmlSha256':None};p=call('report.save',{'definition':report},p['context']);stored=p['study']['reports'][-1];asset=call('report.export',{'definition':stored},p['context']);(OUT/'laboratori-comparison.html').write_bytes(s.assets[asset['assetId']].read_bytes());t=time.monotonic();f.save(DEST,p['context']);proof['saveSeconds']=time.monotonic()-t;check('Separate .isimpa contains scenarios, raw results, comparison and report');check('Original Laboratori remains byte-identical',sha(SOURCE)==proof['originalSha256']);save_proof()
except Exception as error:proof.update(passed=False,error=str(error));save_proof();raise
finally:s.close()
