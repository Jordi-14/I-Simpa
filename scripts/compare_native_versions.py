#!/usr/bin/env python3
"""Compare retained legacy/native engines on identical cloned frozen inputs.

This solver-only lane deliberately holds meshing/export constant. It does not
establish old-GUI, exporter, changed-polygon or full scientific equivalence.
"""
from pathlib import Path
import sys,json,hashlib,shutil,subprocess,xml.etree.ElementTree as ET,math
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.results import read_gabe
OUT=ROOT/'build/version-comparison';OUT.mkdir(parents=True,exist_ok=True)
APP=ROOT/'build/desktop-alpha-final/I-Simpa Alpha.app/Contents/Resources/engines'
SPPS_OLD=ROOT/'build/native-web/laboratori-preflight/e451db19-2d5c-4f47-9b76-9ca0e3b69e30/engine/spps'
CTR_SOURCE=ROOT/'build/native-web/postrepair-20261210-calculations/restored/100a6577-e03b-4dea-9edf-97b03350be3c/2063f53d-fbd7-49a3-854e-0763577f44c8'
SPPS_SOURCE=ROOT/'build/desktop-qa/automated-session/session/runs/54cecb91-afdb-4d62-adf9-7fdddc460053'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
BANDS=[125,250,500,1000,2000,4000,8000]
def clone(source,name,seed=None,sparse=False):
 d=OUT/name
 if d.exists():shutil.rmtree(d)
 shutil.copytree(source,d)
 for p in list(d.rglob('*')):
  if p.is_file() and p.suffix.lower() in ('.recp','.gabe','.gap','.csbin','.rpi','.pbin'):p.unlink()
 cfg=d/'config.xml';cfg.chmod(0o644);t=ET.parse(cfg)
 for node in t.getroot().iter():
  for k,v in list(node.attrib.items()):
   if v.startswith(str(source)):node.set(k,str(d)+v[len(str(source)):])
 t.getroot().set('workingdirectory',str(d)+'/')
 sim=t.getroot().find('simulation')
 if seed is not None:sim.set('random_seed',str(seed));sim.set('nbparticules','12000');sim.set('duree_simulation','0.8')
 for band in sim.findall('freq_enum/bfreq'):band.set('docalc','1' if int(band.get('freq')) in ([1000] if sparse else BANDS) else '0')
 if sparse:
  for source in t.getroot().findall('sources/source'):
   for band in list(source.findall('bfreq')):
    if int(band.get('freq')) not in [500,1000,2000]:source.remove(band)
 t.write(cfg,encoding='utf-8',xml_declaration=True)
 # Effective input comparison permits only the output working-directory prefix.
 n=ET.parse(cfg);n.getroot().set('workingdirectory','<CASE>/');fingerprint=hashlib.sha256(ET.tostring(n.getroot())).hexdigest()
 return d,fingerprint

def run(exe,d):
 if Path(ET.parse(d/'config.xml').getroot().get('workingdirectory','')).resolve()!=d.resolve():raise RuntimeError('Comparison output directory escaped its case')
 import os
 if not os.access(exe,os.X_OK):
  target=d/'reference-executable';shutil.copy2(exe,target);target.chmod(0o755);exe=target
 p=subprocess.run([str(exe),str(d/'config.xml')],cwd=d,capture_output=True,timeout=180);(d/'engine.stdout.log').write_bytes(p.stdout);(d/'engine.stderr.log').write_bytes(p.stderr)
 if p.returncode:raise RuntimeError(str(exe)+': '+p.stderr.decode(errors='replace')[-1000:])
def files(d,suffix):
 result={}
 labels={n.get('name') for n in ET.parse(d/'config.xml').getroot().findall('recepteursp/recepteur_ponctuel')}
 for p in d.rglob('*'+suffix):
  name=p.relative_to(d).as_posix();parts=name.split('/')
  if len(parts)>1 and parts[-2].endswith('0') and parts[-2][:-1] in labels and parts[-2] not in labels:parts[-2]=parts[-2][:-1]
  result['/'.join(parts)]=p
 return result

def compare(a,b,suffix):
 aa,bb=files(a,suffix),files(b,suffix);rows=[]
 for name in sorted(set(aa)|set(bb)):
  if name not in aa or name not in bb:rows.append({'file':name,'status':'missing'});continue
  left,right=read_gabe(aa[name]),read_gabe(bb[name]);errors=[];count=0;maximum=0.0;relative=0.0;old_positive=0;new_positive=0
  if len(left.columns)!=len(right.columns):rows.append({'file':name,'status':'shape_mismatch'});continue
  for x,y in zip(left.columns,right.columns):
   if x.label!=y.label or len(x.values)!=len(y.values):errors.append('axis/column mismatch');continue
   for v,w in zip(x.values,y.values):
    if isinstance(v,(float,int)) and isinstance(w,(float,int)):
     count+=1;maximum=max(maximum,abs(v-w));relative=max(relative,abs(v-w)/max(abs(v),abs(w),1e-300));old_positive+=v>0;new_positive+=w>0
     if not math.isclose(v,w,rel_tol=1e-6,abs_tol=0.0):errors.append(abs(v-w))
    elif v!=w:errors.append('label/validity mismatch')
  rows.append({'file':name,'status':'stable' if not errors else 'different','numericValues':count,'maxAbsoluteDelta':maximum,'maxSymmetricRelativeDelta':relative,'oldPositiveValues':old_positive,'newPositiveValues':new_positive,'byteIdentical':aa[name].read_bytes()==bb[name].read_bytes(),'maxOutsideTolerance':max([x for x in errors if isinstance(x,(int,float))],default=0),'columnOrValidityDifferences':sum(isinstance(e,str) for e in errors)})
 return rows

def main():
 before={str(s/'config.xml'):sha(s/'config.xml') for s in [SPPS_SOURCE,CTR_SOURCE]};cases=[]
 for seed in [42,54321]:
  a,ha=clone(SPPS_SOURCE,f'spps-old-{seed}',seed);b,hb=clone(SPPS_SOURCE,f'spps-new-{seed}',seed);assert ha==hb
  run(SPPS_OLD,a);run(APP/'spps/spps',b);rows=compare(a,b,'.recp');cases.append({'name':f'SPPS dense spectra, fixed seed {seed}','bandsHz':BANDS,'effectiveInputHash':ha,'expectation':'stability','rows':rows,'stable':bool(rows) and all(r['status']=='stable' for r in rows)})
  # Same-seed replay measures repeatability separately from old/new agreement.
  c,hc=clone(SPPS_SOURCE,f'spps-repeat-{seed}',seed);run(APP/'spps/spps',c);repeat=compare(b,c,'.recp');cases.append({'name':f'New-engine same-seed replay {seed}','bandsHz':BANDS,'expectation':'repeatability','rows':repeat,'stable':bool(repeat) and all(r['status']=='stable' for r in repeat)})
 a,ha=clone(CTR_SOURCE,'ctr-old');b,hb=clone(CTR_SOURCE,'ctr-new');assert ha==hb;run(CTR_SOURCE/'engine/classicalTheory',a);run(APP/'ctr/classicalTheory',b);rows=compare(a,b,'.gabe');cases.append({'name':'Classical theory direct/Sabine/Eyring tables','bandsHz':BANDS,'effectiveInputHash':ha,'expectation':'stability','rows':rows,'stable':bool(rows) and all(r['status']=='stable' for r in rows)})
 a,ha=clone(SPPS_SOURCE,'sparse-old',54321,True);b,hb=clone(SPPS_SOURCE,'sparse-new',54321,True);assert ha==hb;run(SPPS_OLD,a);run(APP/'spps/spps',b);rows=compare(a,b,'.recp');cases.append({'name':'Known sparse-spectrum frequency alignment fix','bandsHz':[1000],'expectation':'intentional difference; old zero-energy bug must not be preserved','rows':rows,'stable':None})
 control=[]
 for name,exe in [('dense-oneband-old',SPPS_OLD),('dense-oneband-new',APP/'spps/spps')]:
  folder,_=clone(SPPS_SOURCE,name,54321);cfg=folder/'config.xml';t=ET.parse(cfg)
  for n in t.getroot().findall('simulation/freq_enum/bfreq'):n.set('docalc','1' if n.get('freq')=='1000' else '0')
  t.write(cfg,encoding='utf-8',xml_declaration=True);run(exe,folder)
 control=compare(OUT/'dense-oneband-old',OUT/'dense-oneband-new','.recp')+compare(OUT/'dense-oneband-new',OUT/'sparse-new','.recp')
 assert all(r['byteIdentical'] for r in control)
 assert all(sha(Path(p))==h for p,h in before.items())
 data={'reference':'Retained earlier I-Simpa1.4-derived binaries, not an independently downloaded official GUI release','scope':'solver-only matching frozen input lane','tolerance':{'absolute':0.0,'relative':1e-6,'reason':'tight regression screen; not a universal acoustic acceptance tolerance'},'versions':{str(p):sha(p) for p in [SPPS_OLD,APP/'spps/spps',CTR_SOURCE/'engine/classicalTheory',APP/'ctr/classicalTheory']},'cases':cases,'sparseCorrectionControl':{'passed':True,'rows':control},'originalConfigsUnchanged':True,'limits':['Same frozen meshes; exporter/mesher parity not established','Point/bin responses and classical tables; changed polygon mapping excluded','UI usability improvements need separate task-based acceptance','No broad scientific or convergence qualification']}
 (OUT/'results.json').write_text(json.dumps(data,indent=2));print(json.dumps([(c['name'],c['stable'],len(c['rows'])) for c in cases],indent=2))
if __name__=='__main__':main()
