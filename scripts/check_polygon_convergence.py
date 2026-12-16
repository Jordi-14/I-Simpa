#!/usr/bin/env python3
"""Serial direct-field solid-angle oracle and particle/grid refinement.

This checks normal intensity (SPPS mode 0), for which the integral of a point
source over a triangle is independently known from its solid angle. Pressure
incidence and normalization retain separate deterministic/legacy controls.
"""
from pathlib import Path
import sys,os,math,json,time,subprocess,shutil,copy,statistics,resource,uuid,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.polygon_sampling import cells,write_config
from isimpa_workbench.results import read_csbin
OUT=ROOT/'build/polygon-sampling-20261215';BASE=Path(json.loads((OUT/'qualification.json').read_text())['controlsRoot'])/'polygon';ENGINE=ROOT/'build/legacy/src/spps/spps'

def sub(a,b):return [x-y for x,y in zip(a,b)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def solid_angle(tri,origin):
 a,b,c=[sub(v,origin)for v in tri];la,lb,lc=[math.sqrt(dot(v,v))for v in (a,b,c)]
 return 2*math.atan2(abs(dot(a,cross(b,c))),la*lb*lc+dot(a,b)*lc+dot(b,c)*la+dot(c,a)*lb)

base=ET.parse(BASE/'config.xml').getroot();original=next(n for n in base.findall('recepteurss/*')if n.get('name')=='Triangle');area_node=next(a for a in base.findall('workbench_mapping/area')if a.get('id')==original.get('id'));polygon=json.loads(area_node.get('polygon'));source=base.find('sources/source');position=[float(source.get(k))for k in 'xyz'];power=1e-12*10**(float(next(n.get('db')for n in source.findall('bfreq')if n.get('freq')=='1000'))/10)
area=math.sqrt(dot(cross(sub(polygon[1],polygon[0]),sub(polygon[2],polygon[0])),cross(sub(polygon[1],polygon[0]),sub(polygon[2],polygon[0]))))/2;probability=solid_angle(polygon,position)/(4*math.pi);expected=power*probability/area
case_root=OUT/'convergence'/uuid.uuid4().hex
report={'caseRoot':str(case_root),'oracle':'Exact direct normal-intensity integral W*solidAngle/(4*pi*area); no atmosphere, no reflections','expectedWm2':expected,'domainAreaM2':area,'crossingProbability':probability,'scope':'Integrated field and grid invariance; per-cell finite-particle uncertainty remains explicit','cases':[],'groups':[]};seeds=[101,202,303]
for count in (8000,32000):
 for spacing in (1.,.5):
  observations=[]
  for seed in seeds:
   target=case_root/f'n{count}-h{spacing}-seed{seed}';target.mkdir(parents=True,exist_ok=True);cfg=copy.deepcopy(base);cfg.set('workingdirectory',str(target)+os.sep);sim=cfg.find('simulation');sim.set('nbparticules',str(count));sim.set('random_seed',str(seed));sim.set('surf_receiv_method','0');sim.set('direct_calc','1');sim.set('abs_atmo_calc','0');sim.set('duree_simulation','.2');atmo=cfg.find('condition_atmospherique');atmo.set('disable_absatmo_computation','1');atmo.set('absatmo','0')
   container=cfg.find('recepteurss');container.clear();receiver=ET.fromstring(ET.tostring(original));receiver.set('resolution',str(spacing));receiver.remove(receiver.find('polygon_sampling'));metadata=ET.Element('area');a,b,c=[[float(receiver.get(p+k))for k in 'xyz']for p in 'abc'];definition=cells(polygon,[],a,b,c,spacing);write_config(receiver,metadata,definition);container.append(receiver)
   for key in ('modelName','tetrameshFileName'):
    src=BASE/sim.get(key);dest=target/sim.get(key);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
   config=target/'config.xml';ET.ElementTree(cfg).write(config,encoding='utf-8',xml_declaration=True);start=time.monotonic()
   p=subprocess.run([str(ENGINE),str(config)],capture_output=True,timeout=120);(target/'stdout.log').write_bytes(p.stdout);(target/'stderr.log').write_bytes(p.stderr);assert p.returncode==0,p.stderr[-1000:]
   native=read_csbin(next(path for path in target.rglob('*.csbin')if '1000 Hz'in path.parts));faces=[f for f in native.faces if f.receiver_id==receiver.get('id')];total=0;face=0;values=[]
   for cell in definition['cells']:
    value=sum(v for t,v in faces[face].records);values.append(value);total+=value*cell['areaM2'];face+=len(cell['trianglesUV'])
   assert face==len(faces);observed=total/definition['areaM2'];observations.append(observed);item={'particles':count,'spacingM':spacing,'seed':seed,'observedWm2':observed,'relativeError':(observed-expected)/expected,'zeroCells':sum(v==0 for v in values),'cells':len(values),'seconds':time.monotonic()-start,'childPeakRSSCumulativeBytes':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss};report['cases'].append(item);(OUT/'convergence.json').write_text(json.dumps(report,indent=2));print(json.dumps(item),flush=True)
  mean=statistics.mean(observations);standard_error=power/area*math.sqrt(probability*(1-probability)/(count*len(seeds)));bound=3*standard_error+expected*2e-5;passed=abs(mean-expected)<=bound;report['groups'].append({'particles':count,'spacingM':spacing,'meanWm2':mean,'observedSeedStdDev':statistics.stdev(observations),'independentStandardError':standard_error,'acceptanceBoundWm2':bound,'passed':passed});assert passed,report['groups'][-1]
for count in (8000,32000):
 for seed in seeds:
  x,y=[c for c in report['cases']if c['particles']==count and c['seed']==seed];assert abs(x['observedWm2']-y['observedWm2'])<=expected*2e-5,('Grid changed the integrated measurement',x,y)
report.update(passed=True,gridIntegralInvariant=True);(OUT/'convergence.json').write_text(json.dumps(report,indent=2));print('PASS independent solid-angle and refinement controls')
