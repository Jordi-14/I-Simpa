#!/usr/bin/env python3
"""Independent native controls, convergence and persistence for polygon v1."""
from pathlib import Path
import sys,os,json,time,uuid,hashlib,copy,subprocess,shutil,struct,math,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src/workbench')]
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.polygon_sampling import ESTIMATOR,LEGACY,upgrade,WB
from isimpa_workbench.native_analysis import inspect,query,_array
from isimpa_workbench.results import read_csbin,read_gabe
from isimpa_workbench.desktop import DesktopFiles
OUT=ROOT/'build/polygon-sampling-20261215';OUT.mkdir(exist_ok=True)
ENGINE=ROOT/'build/legacy/src/spps/spps';OLD=OUT/'reference/spps-legacy';MESHER=ROOT/'build/legacy/src/tetgen/tetgen'
proof={'checks':[],'scope':'Passive polygon measurement, existing SPPS propagation; independent frozen acceptance references in Docs/redesign/acceptance/polygon-sampling-v1.md','sourceEngineSha256':hashlib.sha256(ENGINE.read_bytes()).hexdigest(),'legacyEngineSha256':hashlib.sha256(OLD.read_bytes()).hexdigest()}
CONTROL_ROOT=OUT/'controls'/uuid.uuid4().hex
proof['controlsRoot']=str(CONTROL_ROOT)
s=NativeService(OUT/'qualification-session',ENGINE,MESHER);files=DesktopFiles(s)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(op,args,ctx=None):return files.call(op,args,ctx)
def check(name,value=True):
 assert value,name
 proof['checks'].append({'name':name,'passed':True});(OUT/'qualification.json').write_text(json.dumps(proof,indent=2));print('PASS',name,flush=True)
def configure(p,particles=20000,seed=42,spacing=None,direct=False):
 if spacing is not None:
  for e in p['entities']:
   if e['ref']['kind']=='surface_receiver':p=call('entity.update',{'entity':e['ref'],'changes':[{'key':'resolution','value':spacing}]},p['context'])
 cap=call('engine.list',{},p['context'])[0];method=next(e for e in p['entities']if e['ref']==cap['methodEntity']);values={v['spec']['key']:v['value']for v in method['properties']};overrides={'nbparticules':particles,'random_seed':seed,'duree_simulation':1.,'pasdetemps':.005,'nbparticules_rendu':0,'direct_calc':direct,'surf_receiv_method':'1','computation_method':'1'}
 settings=[{'key':spec['key'],'value':overrides.get(spec['key'],values[spec['key']])}for spec in cap['settings']]
 p=call('method.configure',{'method':cap['methodEntity'],'settings':settings,'requestedBandIds':['band-1000'],'scope':p['calculationScope']},p['context']);return p,settings
def run(p,particles=20000,seed=42,spacing=None,direct=False):
 p,settings=configure(p,particles,seed,spacing,direct);cap=call('engine.list',{},p['context'])[0];assert cap['availability']=='available',cap['reason'];request={'requestId':str(uuid.uuid4()),'context':p['context'],'requestedBandIds':['band-1000'],'methods':[{'configurationId':'polygon-qualification','capabilityId':cap['capabilityId'],'capabilityVersion':cap['capabilityVersion'],'outputIds':['receiver_echograms','surface_levels'],**p['calculationScope'],'settings':settings}]};t=time.monotonic();j=call('job.submit',{'request':request},p['context']);deadline=time.monotonic()+240
 while time.monotonic()<deadline:
  j=call('job.get',{'jobId':j['jobId']})
  if j['state']in('succeeded','failed','cancelled','interrupted'):break
  time.sleep(.1)
 assert j['state']=='succeeded',j.get('message');p=s.snapshot(p['context']['documentId']);ds=call('result.list',{'runId':j['runId']},p['context']);assert all(d['kind']!='unavailable'for d in ds),ds
 return p,j,ds,time.monotonic()-t
def controls(directory,engine,label,legacy=False,remove=False):
 target=CONTROL_ROOT/label;target.mkdir(parents=True,exist_ok=True);cfg=ET.parse(directory/'config.xml').getroot();cfg.set('workingdirectory',str(target)+os.sep)
 for name in ['mesh.cbin','tetramesh.mbin']:
  source=directory/cfg.find('simulation').get('modelName'if name=='mesh.cbin'else'tetrameshFileName');dest=target/source.relative_to(directory);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
 for node in list(cfg.findall('recepteurss/*')):
  if remove:cfg.find('recepteurss').remove(node)
  elif legacy:
   node.attrib.pop('estimator',None)
   for child in list(node):
    if child.tag=='polygon_sampling':node.remove(child)
 path=target/'config.xml';ET.ElementTree(cfg).write(path,encoding='utf-8',xml_declaration=True)
 t=time.monotonic();r=subprocess.run([str(engine),str(path)],capture_output=True,timeout=240);(target/'stdout.log').write_bytes(r.stdout);(target/'stderr.log').write_bytes(r.stderr);assert r.returncode==0,(label,r.stderr[-1000:]);return target,time.monotonic()-t
def files_named(folder,suffix):return {str(p.relative_to(folder)):p for p in folder.rglob('*')if p.suffix==suffix}
def values(face,count):
 result=[0.]*count
 for tick,value in face.records:result[tick]=value
 return result
try:
 p=call('project.new',{'name':'Polygon acceptance room','geometry':'box','dimensionsM':[10,8,3]})
 for kind,objects in [('source',[{'name':'S','positionM':[2,2,2.5]}]),('point_receiver',[{'name':'R','positionM':[6,5,1.2]}]),('surface_receiver',[{'name':'Triangle','polygonM':[[1,1,1.2],[9,1,1.2],[8,7,1.2]],'spacingM':1},{'name':'Rectangle','polygonM':[[1,1,1.2],[9,1,1.2],[9,7,1.2],[1,7,1.2]],'spacingM':1}])]:p=call('entity.create',{'kind':kind,'objects':objects},p['context'])
 for name,points in [('Slope',[[1,1,.8],[9,1,1.8],[9,7,2.1],[1,7,1.1]]),('Concave',[[1,1,1],[8,1,1],[8,7,1],[1,7,1]]),('Holes and fragments',[[1,1,.7],[9,1,.7],[9,7,.7],[1,7,.7]])]:
  p=call('entity.create',{'kind':'surface_receiver','objects':[{'name':name,'polygonM':points,'spacingM':1}]},p['context']);receiver=next(e for e in p['entities']if e['label']==name)
  if name=='Concave':p=call('workspace.apply',{'action':'set-mapping-polygon','ids':[receiver['ref']['entityId']],'pointsM':[[1,1,1],[8,1,1],[8,3,1],[3,3,1],[3,7,1],[1,7,1]],'holesM':[]},p['context'])
  if name=='Holes and fragments':p=call('workspace.apply',{'action':'set-mapping-polygon','ids':[receiver['ref']['entityId']],'pointsM':points,'holesM':[[[3.4,2.2,.7],[3.6,2.2,.7],[3.6,5.8,.7],[3.4,5.8,.7]]]},p['context'])
 p,j,ds,elapsed=run(p);job=s.jobs[j['jobId']];directory=job['directory'];maps=[d for d in ds if d['kind']=='scalar_band'];check('Native polygon run with finite nonzero cell responses',all(any(v is not None and v>0 for row in s.datasets[d['datasetId']]['rows']for v in row)for d in maps));check('Physical cells separated from display triangles',all(len(_array(s,d['sampleGeometry']['sampleIndices']))>len(d['sampleIds'])for d in maps));check('Sampling identity and measured cell area inspectable',all(inspect(s,d['datasetId'],0)['areaM2']>0 for d in maps))
 check('Native slopes, concavity, holes and disconnected cell fragments',len(maps)==5 and any(d.get('receiverLabel')=='Holes and fragments'and max(_array(s,d['sampleGeometry']['sampleIndices']).count(i)for i in range(len(d['sampleIds'])))>2 for d in maps))
 new,tnew=controls(directory,ENGINE,'polygon');legacy,tlegacy=controls(directory,ENGINE,'legacy-current',legacy=True);old,told=controls(directory,OLD,'legacy-reference',legacy=True);none,_=controls(directory,ENGINE,'no-maps',remove=True)
 a=files_named(new,'.recp');b=files_named(legacy,'.recp');c=files_named(none,'.recp');check('Passive receivers preserve point and total-energy bytes',a and set(a)==set(b)==set(c)and all(sha(a[k])==sha(b[k])==sha(c[k])for k in a));oldfiles=files_named(old,'.recp')|files_named(old,'.csbin');currentfiles=files_named(legacy,'.recp')|files_named(legacy,'.csbin');assert set(oldfiles)==set(currentfiles);serialization=[]
 for name in oldfiles:
  if sha(oldfiles[name])==sha(currentfiles[name]):continue
  assert oldfiles[name].suffix=='.csbin',name
  x,y=read_csbin(oldfiles[name]),read_csbin(currentfiles[name]);assert x.nodes==y.nodes and x.time_count==y.time_count and x.time_step_s==y.time_step_s and x.record_type==y.record_type and x.faces==y.faces,name
  serialization.append(name)
 proof['legacyNonNumericalSerializationDifferences']=serialization;check('Explicit legacy path preserves exact decoded geometry and values')
 tables=[]
 for folder in (new,legacy,none,old):
  table=read_gabe(folder/'SPPS particle statistics.gabe');tables.append([(c.label,list(c.values))for c in table.columns])
 proof['particleLossStatistics']=tables[0];check('Native particle-loss statistics unchanged by recording and legacy engine build',all(t==tables[0]for t in tables))
 cfg=ET.parse(directory/'config.xml').getroot();native_rect=next(n.get('id')for n in cfg.findall('recepteurss/*')if n.get('name')=='Rectangle');definition=json.loads(next(a.get('sampling')for a in cfg.findall('workbench_mapping/area')if a.get('id')==native_rect));nf=next(p for p in new.rglob('*.csbin')if '1000 Hz'in p.parts);lf=legacy/nf.relative_to(new);nr=read_csbin(nf);lr=read_csbin(lf);nfaces=[f for f in nr.faces if f.receiver_id==native_rect];lfaces=[f for f in lr.faces if f.receiver_id==native_rect];index=0;worst=0
 for cell in definition['cells']:
  x=values(nfaces[index],nr.time_count);y=values(lfaces[(cell['row']*definition['gridV']+cell['col'])*2],lr.time_count)
  for u,v in zip(x,y):
   if u!=v:worst=max(worst,abs(u-v)/max(abs(u),abs(v))if u and v else float('inf'))
  index+=len(cell['trianglesUV'])
 proof['rectangleMaxRelativeDelta']=worst;check('Full-rectangle control within frozen 2e-5 tolerance',worst<=2e-5)
 # Different estimator meanings may share units, but never automatic deltas.
 legacy_p=call('workspace.apply',{'action':'set-receiver-estimator','ids':[e['ref']['entityId']for e in p['entities']if e['ref']['kind']=='surface_receiver'],'name':LEGACY},p['context']);legacy_p,lj,_,_=run(legacy_p);definition_cmp={'id':str(uuid.uuid4()),'name':'Estimator comparison','referenceRunId':j['runId'],'alternativeRunId':lj['runId'],'kind':'maps','metric':'total_spl','frequencySelection':{'kind':'single','hz':1000},'groups':None,'referenceReceiverId':None,'alternativeReceiverId':None,'pairing':'matched','view':'side','relative':False,'legend':{'mode':'auto','min':0,'max':100,'differenceLimit':6}};cmp=query(s,definition_cmp,legacy_p['context']['documentId']);check('New/legacy comparisons retain views and reject cell differences',cmp['referenceMap']and cmp['alternativeMap']and not cmp['differenceAvailable'])
 p=call('workspace.apply',{'action':'set-receiver-estimator','ids':[e['ref']['entityId']for e in legacy_p['entities']if e['ref']['kind']=='surface_receiver'],'name':ESTIMATOR},legacy_p['context']);base_ids=[d['datasetId']for d in maps];p=call('workspace.apply',{'action':'derive-maps','ids':base_ids,'format':'c50','bandHz':1000,'text':'{}'},p['context']);saved=files.save(OUT/'Polygon qualification Ω.isimpa',p['context']);other=call('project.new',{'name':'Other open copy','geometry':'box','dimensionsM':[5,4,3]});opened=files.open(OUT/'Polygon qualification Ω.isimpa');p=call('workspace.apply',{'action':'derive-maps','ids':base_ids,'format':'c50','bandHz':1000,'text':json.dumps({'clarityMs':[30,50,80]})},opened['context']);restored=call('result.list',{'runId':j['runId']},p['context']);check('Reopened-document derivation belongs to requesting copy',any(d['kind']=='scalar_band'and d['quantity']['quantityId'].startswith('derived.spps.c50.')for d in restored));check('Save/reopen retains exact measurement identity and areas',all(next(x for x in restored if x['datasetId']==d['datasetId'])['sampling']==d['sampling']for d in maps))
 proof.update(passed=True,nativeRunSeconds=elapsed,controlSeconds={'polygon':tnew,'legacyCurrent':tlegacy,'legacyReference':told},savedStudy=str(OUT/'Polygon qualification Ω.isimpa'),runId=j['runId'])
except Exception as error:proof.update(passed=False,error=str(error));raise
finally:s.close();(OUT/'qualification.json').write_text(json.dumps(proof,indent=2))
