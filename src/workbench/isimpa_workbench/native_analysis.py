"""Captured inspection and semantic comparisons. No live Model data is consulted."""
from __future__ import annotations
import copy,hashlib,json,math,re,struct,xml.etree.ElementTree as ET
from .wire_contract import validate,ProtocolError
from .frequency_selection import selected_columns,sum_rows
from .acoustic_analysis import analyse
from .model import NS
WB='{'+NS+'}'

def _job(service,run_id):
 if run_id not in service.jobs:raise ProtocolError('Captured run is no longer available',code='not_found')
 service.job(run_id);return service.jobs[run_id]

def config(service,run_id):
 j=_job(service,run_id)
 if '_captured_config' not in j:
  path=j['directory']/'config.xml';raw=path.read_bytes();expected=[a['sha256'] for a in j['dto']['capture']['artifacts'] if a['name']=='config.xml']
  if len(expected)!=1 or hashlib.sha256(raw).hexdigest()!=expected[0]:raise ProtocolError('Captured input configuration integrity is unavailable or changed.')
  j['_captured_config']=ET.fromstring(raw)
 return j['_captured_config']

def _number(value):
 try:return float(value)
 except (ValueError,TypeError):return value

def _properties(node,exclude=()):
 return {k:_number(v) for k,v in sorted(node.attrib.items()) if k not in exclude}

def context(service,run_id):
 j=_job(service,run_id);cfg=config(service,run_id);sim=cfg.find('simulation');mapping=json.loads((j['directory']/'entity-map.json').read_text());labels={}
 path=j['directory']/'project.xml'
 if path.is_file():
  root=ET.parse(path).getroot();labels={n.get(WB+'entity_id'):n.get('name','') for n in root.iter() if n.get(WB+'entity_id')}
 sources=[]
 for n in cfg.findall('sources/source'):
  eid=mapping['sources'].get(n.get('id'))
  if not eid:raise ProtocolError('Captured source identity is unresolved')
  sources.append({'id':eid,'label':labels.get(eid) or n.get('name','Source'),'positionM':[float(n.get(k,'0')) for k in 'xyz'],'direction':[float(n.get(k,'0')) for k in 'uvw']})
 result={'runId':run_id,'scenarioId':j['dto']['capture']['context']['scenarioId'],'scenarioName':j['dto']['capture'].get('scenarioName','Imported scenario'),'sources':sources,'durationS':0 if j['method'].get('methodId')=='ctr' else float(sim.get('duree_simulation')),'timeStepS':0 if j['method'].get('methodId')=='ctr' else float(sim.get('pasdetemps')),'receiverRadiusM':0 if j['method'].get('methodId')=='ctr' else float(sim.get('rayon_recepteurp')),'mode':'Energetic' if sim.get('computation_method')=='1' else 'Random','estimatorId':'spps-native-energy-v1'}
 if j['method'].get('methodId')in('coherent_direct','coherent_early'):result.update(durationS=0,timeStepS=0,receiverRadiusM=0,mode='Coherent direct · discrete frequencies',estimatorId='coherent-direct-point-v1')
 if j['method'].get('methodId')=='coherent_early':result.update(mode='Direct + first-order specular · discrete frequencies',estimatorId='coherent-first-order-v1')
 if j['method'].get('methodId')=='ctr':result.update(durationS=0,timeStepS=0,mode='Classical steady field',estimatorId='classicalTheory-native-v1')
 validate(result,'ResultContext');return result

def _array(service,ref):
 raw=service.buffers[ref['bufferId']];fmt={'float64':'d','float32':'f','uint32':'I','uint8':'B'}[ref['dtype']];return list(struct.unpack('<'+fmt*(len(raw)//struct.calcsize(fmt)),raw))

def positions(service,d):
 if d['kind']=='energy_time' or d.get('receiverDomain')=='point':return [d['positionM']]
 if d.get('samplePositions'):return [list(p)for p in zip(*[iter(_array(service,d['samplePositions']))]*3)]
 xyz=_array(service,d['sampleGeometry']['positions']);tri=_array(service,d['sampleGeometry']['triangles'])
 points=[[sum(xyz[tri[i+j]*3+k] for j in range(3))/3 for k in range(3)] for i in range(0,len(tri),3)]
 if 'sampleIndices' not in d['sampleGeometry']:return points
 owners=_array(service,d['sampleGeometry']['sampleIndices']);sums=[[0.,0.,0.,0.]for _ in d['sampleIds']]
 for face,owner in enumerate(owners):
  a,b,c=[[xyz[tri[3*face+j]*3+k]for k in range(3)]for j in range(3)];u=[b[k]-a[k]for k in range(3)];v=[c[k]-a[k]for k in range(3)];area=math.sqrt(sum(x*x for x in (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])))/2
  for k in range(3):sums[owner][k]+=points[face][k]*area
  sums[owner][3]+=area
 return [[v[k]/v[3]for k in range(3)]for v in sums]

def inspect(service,dataset_id,index):
 record=service.datasets[dataset_id];d=record['descriptor']
 if d['kind']=='unavailable':raise ProtocolError(d['reason'],code='unavailable')
 if d['kind']=='complex_transfer':
  if index!=0:raise ProtocolError('A point transfer has one inspection position')
  values=record['rows'][0];sample_id=d['receiverId']
 elif d['kind']=='energy_time':
  if index!=0:raise ProtocolError('A point receiver has one inspection position')
  rows=record['rows'];values=[None if any(r[k] is None for r in rows) else sum(r[k] for r in rows) for k in range(len(d['bandAxis']['bands']))];sample_id=d['receiverId']
 else:
  if not 0<=index<len(record['rows']):raise ProtocolError('Captured mapping patch is out of range')
  values=record['rows'][index];sample_id=d['sampleIds'][index]
 ref=d['quantity']['referenceValue'];spectrum=[{'band':band,'raw':value,'levelDb':10*math.log10(value/ref) if value is not None and value>0 and ref else None} for band,value in zip(d['bandAxis']['bands'],values)]
 for band in spectrum:
  if band['raw']==0 and ref:band['reason']='No finite level: zero or numerical-zero recorded energy.'
  elif band['raw']is None and d['quantity']['quantityId'].startswith('direct.phase.'):band['reason']='Phase is undefined at a numerical null; no zero angle is assumed.'
 if record.get('qualityReasons'):
  for band in spectrum:band['reason']=record['qualityReasons'][index]
 result={'datasetId':dataset_id,'receiverId':d['receiverId'],'receiverLabel':d.get('receiverLabel',d['receiverId']),'group':d.get('receiverGroupPath',''),'sampleIndex':index,'sampleId':sample_id,'positionM':positions(service,d)[index],'spectrum':spectrum,'unit':d['quantity']['unit'],'referenceValue':ref,'context':context(service,d['runId'])}
 if d.get('sampling'):result.update(estimatorId=d['sampling']['estimatorId'],areaM2=d['sampling']['cellAreasM2'][index])
 validate(result,'ResultInspection');return result

def projection(service,run_id):
 j=_job(service,run_id)
 if '_input_projection' in j:return j['_input_projection']
 cfg=config(service,run_id);mapping=json.loads((j['directory']/'entity-map.json').read_text());out={}
 for category,path,key in [('Sources','sources/source','sources'),('Point receivers','recepteursp/recepteur_ponctuel','point_receivers'),('Mapping surfaces','recepteurss/*','surface_receivers')]:
  for n in cfg.findall(path):
   eid=mapping[key].get(n.get('id'),n.get('id'));record=_properties(n,('name','lbl','id'));record['bands']=[_properties(b) for b in n.findall('bfreq')];out[(category,str(eid))]=(n.get('name',str(eid)),record)
 for category,path,kind in [('Fitting zones','encombrement_enum/encombrement','fitting_zones'),('Volumes','subdomains/volume','volumes')]:
  for n in cfg.findall(path):
   eid=mapping.get(kind,{}).get(n.get('id'),n.get('id'));record=_properties(n,('id','name'));record['bands']=[_properties(b) for b in n.findall('bfreq')];out[(category,str(eid))]=(n.get('name',category+' '+str(eid)),record)
 for n in cfg.findall('surface_absorption_enum/*'):out[('Materials',n.get('idmateriau',n.get('id','')))] = ('Material '+n.get('idmateriau',n.get('id','')),[_properties(b) for b in n])
 source=j['directory']/'project.xml'
 if source.is_file():
  for n in ET.parse(source).getroot().iter():
   eid=n.get(WB+'entity_id');assignment=n.find("p[@name='idmat']")
   if eid and assignment is not None:
    out[('Material assignments',eid)]=(n.get('name','Surface'),dict(assignment.attrib))
    out[('Surface activation',eid)]=(n.get('name','Surface'),n.get(WB+'surface_enabled')!='0')
 sim=cfg.find('simulation')
 for key,value in sim.attrib.items():
  if key in ('workingdirectory','modelName','tetrameshFileName') or 'filename' in key or 'directory' in key or key.endswith('_folder'):continue
  out[('Calculation settings',key)]=(key,_number(value))
 out[('Calculation settings','bands')]=('Calculated bands',[b.get('freq') for b in sim.findall('freq_enum/bfreq') if b.get('docalc')=='1'])
 if j['method'].get('methodId')in('coherent_direct','coherent_early'):
  direct=json.loads((j['directory']/'direct-input.json').read_text())
  out[('Calculation settings','bands')]=('Discrete frequencies · Hz',direct['frequenciesHz'])
  out[('Calculation settings','direct')]=('Direct propagation',direct['settings'])
  if 'earlySettings'in direct:out[('Calculation settings','early')]=('First-order boundary/path settings',direct['earlySettings']);out[('Materials','boundaries')]=('Frozen pressure boundary responses',hashlib.sha256(json.dumps(direct['patches'],sort_keys=True).encode()).hexdigest())
  out[('Environment','conditions')]=('Atmosphere',direct['atmosphere'])
  for source in direct['sources']:
   p={k:v for k,v in source['processing'].items()if k not in ('response','responseCsv')}
   if 'response'in source['processing']:p['complexResponseHash']=hashlib.sha256(json.dumps(source['processing']['response']).encode()).hexdigest()
   out[('Sources',source['id'])]=(source['name'],dict(processing=p,positionM=source['positionM'],emissionDelayS=source['emissionDelayS']))
 for n in cfg.findall('condition_atmospherique'):out[('Environment','conditions')]=('Atmosphere',_properties(n))
 preparation=j['directory']/'preparation.json'
 if preparation.is_file():
  raw=preparation.read_bytes();expected=[a['sha256'] for a in j['dto']['capture']['artifacts'] if a['name']=='preparation.json']
  if len(expected)!=1 or hashlib.sha256(raw).hexdigest()!=expected[0]:raise ProtocolError('Captured air-region preparation integrity is unavailable or changed.')
  recorded=json.loads(raw)
  out[('Geometry','air-regions')]=('Air regions and solid obstacles',{'policy':recorded.get('airRegionPolicy','legacy-filled-shells'),'regions':recorded.get('airRegions',[])})
 out[('Geometry','room')]=('Room geometry',j['dto']['capture']['geometryHash']);j['_input_projection']=out;return out

def changes(service,a,b):
 left=projection(service,a);right=projection(service,b);result=[]
 def text(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')) if value is not None else 'Not present'
 for key in sorted(set(left)|set(right)):
  x=left.get(key);y=right.get(key)
  if x==y:continue
  if x and y and x[1]==y[1]:continue
  result.append({'category':key[0],'label':(y or x)[0],'before':text(x[1] if x else None),'after':text(y[1] if y else None)})
 return result

def _signature(axis,band):return (axis['bandwidth'],json.dumps(axis['convention'],sort_keys=True),band['nominalHz'],band['centreHz'],band['lowerHz'],band['upperHz'])
def common_axis(left,right):
 if not left or not right:return None
 a=left[0]['bandAxis'];b=right[0]['bandAxis'];keys={_signature(b,x) for x in b['bands']};bands=[x for x in a['bands'] if _signature(a,x) in keys]
 return {**a,'bands':bands} if bands else None

def _selected(d,axis,selection):
 fake={**d,'bandAxis':axis};hz=selection.get('hz',selection.get('fromHz'));anchor=next((b['id'] for b in axis['bands'] if b['nominalHz']==hz),axis['bands'][0]['id']);ids=selected_columns(fake,selection,anchor);return [axis['bands'][i] for i in ids]

def _energies(record,bands):
 d=record['descriptor'];columns=[]
 for b in bands:
  index=next((i for i,x in enumerate(d['bandAxis']['bands']) if _signature(d['bandAxis'],x)==_signature(d['bandAxis'],b)),None)
  if index is None:raise ProtocolError('A selected band was not captured')
  columns.append(index)
 from .native_scalar_results import selected_values
 return selected_values(record['rows'],columns,d['quantity'])

def _levels(values,q):
 from .native_scalar_results import display
 return [display(v,q) for v in values]

def quantity_difference(alternative,reference,quantity):
 delta=alternative-reference
 return (delta+180)%360-180 if quantity['unit']=='°' else delta

def _basis(a,b):
 keys=('quantityId','unit','referenceValue','referenceUnit','weighting','normalization','calibration','channelBasis')
 reasons=[]
 if any(a[k]!=b[k] for k in keys):reasons.append('The captured quantity, calibration, weighting or reference differs.')
 if a['calibration'] not in ('declared','qualified') or a['normalization']!='none':reasons.append('A common calibrated absolute basis is unavailable.')
 if {a['sourceBasis'],b['sourceBasis']}-{'single','incoherent_sum','coherent_sum'} or (a['sourceBasis']!=b['sourceBasis'] and 'coherent_sum'in(a['sourceBasis'],b['sourceBasis'])):reasons.append('The source summation/coherence definitions are not established as compatible.')
 return reasons

def _support(service,d):
 cfg=config(service,d['runId']);sim=cfg.find('simulation')
 if _job(service,d['runId'])['method'].get('methodId')in('coherent_direct','coherent_early'):return ('coherent-direct-point-grid-v1',d['sampleIds'],positions(service,d))
 if d['kind']=='energy_time':return ('spps-native-sphere-v1',round(float(sim.get('rayon_recepteurp')),9))
 mapping=json.loads((_job(service,d['runId'])['directory']/'entity-map.json').read_text())['surface_receivers'];native=next((k for k,v in mapping.items() if v==d['receiverId']),None);node=next((n for n in cfg.findall('recepteurss/*') if n.get('id')==native),None)
 if node is None:return None
 # Definition and geometric cells establish support; IDs/names/group labels do not.
 attrs=_properties(node,('id','name','lbl','enabled'));polygon=next((n.get('polygon') for n in cfg.findall('workbench_mapping/area') if n.get('id')==native),None)
 return (node.get('estimator','legacy-cover-grid-clipped-v2'),context(service,d['runId'])['estimatorId'],json.dumps([node.tag,attrs,json.loads(polygon) if polygon else None,[json.loads(n.get('holes','[]')) for n in cfg.findall('workbench_mapping/area') if n.get('id')==native]],sort_keys=True))

def _triangle_keys(service,d):
 if d.get('sampling'):
  return [(sid,round(area,9))for sid,area in zip(d['sampleIds'],d['sampling']['cellAreasM2'])]
 g=d['sampleGeometry'];xyz=_array(service,g['positions']);tri=_array(service,g['triangles']);keys=[tuple(sorted(tuple(round(xyz[tri[i+j]*3+k],6) for k in range(3)) for j in range(3))) for i in range(0,len(tri),3)]
 if 'sampleIndices' not in g:return keys
 owners=_array(service,g['sampleIndices']);groups=[[]for _ in d['sampleIds']]
 for key,owner in zip(keys,owners):groups[owner].append(key)
 return [tuple(sorted(group))for group in groups]

def _surface_window(service,d,bands,end):
 ctx=context(service,d['runId'])
 if d['quantity']['quantityId'].startswith('derived.'):return _energies(service.datasets[d['datasetId']],bands)
 if abs(end-ctx['durationS'])<1e-8:return _energies(service.datasets[d['datasetId']],bands)
 if abs(end/ctx['timeStepS']-round(end/ctx['timeStepS']))>1e-7:raise ProtocolError('A common integration window needs aligned native bin boundaries.')
 j=_job(service,d['runId']);cache=j.setdefault('_window_cache',{});native_map=json.loads((j['directory']/'entity-map.json').read_text())['surface_receivers'];native=next(k for k,v in native_map.items() if v==d['receiverId']);selected=[]
 from .results import read_csbin
 checks={r['relative_path']:r['sha256'] for r in json.loads((j['directory']/'outputs.json').read_text())['artifacts']}
 for band in bands:
  hz=int(band['nominalHz']);key=(hz,end)
  if key not in cache:
   data_by_receiver={}
   for relative,sha in checks.items():
    path=j['directory']/relative
    if path.suffix!='.csbin' or not any(p==str(hz)+' Hz' for p in path.parts):continue
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ProtocolError('Captured surface output integrity mismatch')
    raw=read_csbin(path,j['dto']['runId'])
    if raw.time_count<round(ctx['durationS']/ctx['timeStepS']) or abs(raw.time_step_s-ctx['timeStepS'])>1e-6:raise ProtocolError('The surface archive does not retain the required native time axis.')
    for face in raw.faces:
     # Native records are bin contributions; no extra time-step multiplier.
     values=[v for t,v in face.records if 0<=t*ctx['timeStepS']<end-1e-10]
     value=None if any(v is None or v<0 for v in values) else sum(values)
     if value is not None and d['quantity']['unit']=='Pa²':value*=4e-10/1e-12
     data_by_receiver.setdefault(face.receiver_id,[]).append(value)
   cache[key]=data_by_receiver
  parent=cache[key].get(native)
  if parent is None:raise ProtocolError('Surface time records are unavailable for this window.')
  indices=d.get('sampling',{}).get('sourceFaceIndices')
  selected.append([parent[indices[i]] if indices is not None else parent[int(re.search(r'native-face-(\d+):',sid).group(1))] if sid.startswith('native-face-') else parent[i] for i,sid in enumerate(d['sampleIds'])])
 return [None if any(v is None for v in row) else sum(row) for row in zip(*selected)]

def query(service,definition,did=None):
 validate(definition,'ComparisonDefinition');spec=copy.deepcopy(definition);a=spec['referenceRunId'];b=spec['alternativeRunId'];ja=_job(service,a);jb=_job(service,b);ca=context(service,a);cb=context(service,b);kind=spec['kind'];reasons=[];notices=[]
 left=[d for d in service.result_datasets(a,did) if d['kind']==('scalar_band' if kind in ('maps','values') else 'energy_time')];right=[d for d in service.result_datasets(b,did) if d['kind']==('scalar_band' if kind in ('maps','values') else 'energy_time')]
 if kind in ('maps','values'):
  left=[d for d in left if (d['receiverDomain']=='surface_samples')==(kind=='maps')];right=[d for d in right if (d['receiverDomain']=='surface_samples')==(kind=='maps')]
 if kind in ('maps','values') and left and right:
  common={d['quantity']['quantityId'] for d in right};quantity=spec.get('quantityId') or next((d['quantity']['quantityId'] for d in left if d['quantity']['quantityId'] in common),left[0]['quantity']['quantityId'])
  left=[d for d in left if d['quantity']['quantityId']==quantity];right=[d for d in right if d['quantity']['quantityId']==quantity]
 axis=common_axis(left,right)
 result={'definition':spec,'eligibility':{'status':'unavailable','reasons':[],'notices':[]},'commonBands':axis,'changes':changes(service,a,b),'referenceContext':ca,'alternativeContext':cb,'referenceMap':None,'alternativeMap':None,'referenceResponse':None,'alternativeResponse':None,'metrics':[],'matchedSamples':0,'excludedSamples':0,'differenceAvailable':False,'sharedScale':True,'windowLabel':''}
 if not left or not right:reasons.append('Both captures must contain this result family.')
 if not axis:reasons.append('There are no equivalent captured frequency bands.')
 if reasons:result['eligibility']['reasons']=reasons;return result
 try:bands=_selected(left[0],axis,spec['frequencySelection'])
 except (ProtocolError,ValueError) as error:result['eligibility']['reasons']=[str(error)];return result
 if ja['dto']['capture']['context']['projectId']!=jb['dto']['capture']['context']['projectId']:reasons.append('Cross-project observation correspondence has not been established.')
 if ja['dto']['failureCode'] or jb['dto']['failureCode']:notices.append('A capture has an execution/recovery warning; retain its recorded status.')
 if ja['method'].get('methodId')!=jb['method'].get('methodId'):reasons.append('Propagation and measurement methods differ; no automatic differences are qualified.')
 if ja['dto']['capture']['executableHash']!=jb['dto']['capture']['executableHash']:notices.append('Different engine builds: native estimator definitions are checked independently of the executable hash.')
 if config(service,a).find('simulation').get('direct_calc','0')!=config(service,b).find('simulation').get('direct_calc','0'):reasons.append('The captured propagation-component definitions differ.')
 if len(ca['sources'])!=len(cb['sources']):notices.append('Source count changed; this compares the captured sound-system alternatives without power normalization.')
 if ca['mode']!=cb['mode']:notices.append('Calculation mode differs; sampling variance and late-tail quality may differ.')
 for key,label in [('nbparticules','Particle count'),('random_seed','Random seed'),('trans_epsilon','Extinction threshold')]:
  if config(service,a).find('simulation').get(key)!=config(service,b).find('simulation').get(key):notices.append(label+' differs. A small delta alone does not establish significance.')
 if kind=='values':
  from .native_value_comparison import populate
  return populate(service,result,left,right,bands,reasons,notices)
 if kind=='maps':
  groups=spec['groups'];selected_ids={d['receiverId'] for d in left+right if groups is None or d.get('receiverGroupPath','') in groups};la=[d for d in left if d['receiverId'] in selected_ids];rb=[d for d in right if d['receiverId'] in selected_ids]
  added=[d for d in rb if d['receiverId'] not in {x['receiverId'] for x in la}]
  if added:notices.append(str(len(added))+' alternative-only receiving surfaces are shown without invented baseline values.')
  end=min(ca['durationS'],cb['durationS']);result['windowLabel']='Discrete-frequency direct field · no time integration' if ca['estimatorId']==cb['estimatorId']and ca['estimatorId']in('coherent-direct-point-v1','coherent-first-order-v1') else 'Steady-field level · no time integration' if ca['estimatorId']==cb['estimatorId']=='classicalTheory-native-v1' else '0–'+format(end,'g')+' s integration';values={};window_ok=True
  for d in la+rb:
   try:values[d['datasetId']]=_surface_window(service,d,bands,end)
   except (ProtocolError,ValueError,IndexError) as error:window_ok=False;notices.append(str(error));values[d['datasetId']]=_energies(service.datasets[d['datasetId']],bands)
  if not window_ok:reasons.append('Equivalent integration windows cannot be reconstructed from these captured surface records.')
  elif ca['durationS']!=cb['durationS']:notices.append('Levels recomputed from retained native records over the common integration window; no simulation rerun.')
  ma=[];mb=[];lookup={d['receiverId']:d for d in rb};changed_support=[]
  for d in rb:
   energy=values[d['datasetId']];mb.append({'dataset':d,'energies':energy,'levels':_levels(energy,d['quantity']),'differences':[None]*len(energy),'matched':0,'alternativeEnergies':[None]*len(energy),'alternativeLevels':[None]*len(energy)})
  any_basis=False
  global_block=bool(reasons)
  for d in la:
   other=lookup.get(d['receiverId']);energy=values[d['datasetId']];levels=_levels(energy,d['quantity']);delta=[None]*len(energy);aligned_energy=[None]*len(energy);aligned_levels=[None]*len(energy);matched=0
   if other:
    basis=_basis(d['quantity'],other['quantity']);result['sharedScale']=result['sharedScale'] and not bool(basis)
    if basis:reasons.extend(basis)
    support=_support(service,d)==_support(service,other)
    if not support:changed_support.append(d.get('receiverLabel','Mapping surface'))
    if not basis and support and window_ok and not global_block:
     any_basis=True;keys=_triangle_keys(service,other);by_key={key:i for i,key in enumerate(keys)};other_levels=_levels(values[other['datasetId']],other['quantity'])
     for i,key in enumerate(_triangle_keys(service,d)):
      k=by_key.get(key)
      if k is not None:
       aligned_energy[i]=values[other['datasetId']][k];aligned_levels[i]=other_levels[k]
       if levels[i] is not None and other_levels[k] is not None:delta[i]=quantity_difference(other_levels[k],levels[i],d['quantity']);matched+=1
   ma.append({'dataset':d,'energies':energy,'levels':levels,'differences':delta,'matched':matched,'alternativeEnergies':aligned_energy,'alternativeLevels':aligned_levels});result['matchedSamples']+=matched
  result['referenceMap']={'surfaces':ma,'samples':sum(len(v['energies']) for v in ma)};result['alternativeMap']={'surfaces':mb,'samples':sum(len(v['energies']) for v in mb)};result['excludedSamples']=result['referenceMap']['samples']-result['matchedSamples'];result['differenceAvailable']=result['matchedSamples']>0
  if changed_support:notices.append((changed_support[0] if len(changed_support)==1 else str(len(changed_support))+' mapping surfaces')+': measurement support/grid definitions differ. Both captured views remain available; automatic cell differences are unavailable for those surfaces.')
  if result['excludedSamples']:notices.append(str(result['excludedSamples'])+' reference observations have no automatic B − A value. Each run retains its own captured levels.')
  if not result['differenceAvailable'] and not reasons:reasons.append('No matched measurement cells with finite levels are available. Views retain the separate captured samples.')
 else:
  da=next((d for d in left if d['receiverId']==spec['referenceReceiverId']),left[0]);db=next((d for d in right if d['receiverId']==(spec['alternativeReceiverId'] or da['receiverId'])),right[0]);basis=_basis(da['quantity'],db['quantity']);reasons.extend(basis);result['sharedScale']=not bool(basis)
  same_position=all(abs(x-y)<=1e-5 for x,y in zip(da['positionM'],db['positionM']));same_support=_support(service,da)==_support(service,db)
  if not same_position:
   if spec['pairing']=='explicit':notices.append('Explicit comparison of different receiver positions; this is not a same-seat before/after result.')
   else:reasons.append('Receiver positions differ; choose an explicit location pair for contextual comparison.')
  if da['receiverId']!=db['receiverId'] and spec['pairing']!='explicit':reasons.append('Receiver identities differ; explicit correspondence is required.')
  if not same_support:reasons.append('The receiver sampling volume/radius differs.')
  responses=[]
  for d,ctx in [(da,ca),(db,cb)]:
   record=service.datasets[d['datasetId']];energy=_energies(record,bands);analysis=analyse(energy,record['step'],record['mode'],'direct' in d['quantity']['quantityId']);analysis.update(datasetId=d['datasetId'],runId=d['runId'],bandId=bands[0]['id'],generation=0);
   if record.get('advanced') and 'direct' not in d['quantity']['quantityId']:
    from .native_advanced_parameters import metrics
    extra=metrics(record['advanced'],bands);analysis['metrics']=[m for m in analysis['metrics'] if m['id'] not in {x['id'] for x in extra}]+extra
   if len(ctx['sources'])>1:analysis['warnings'].append('Combined-source excitation: these metrics describe the captured combined response.')
   responses.append({'dataset':d,'times':record['times'],'energies':energy,'levels':_levels(energy,d['quantity']),'analysis':analysis})
  result['referenceResponse'],result['alternativeResponse']=responses;ra,rb=responses;by_id={m['id']:m for m in rb['analysis']['metrics']};common_end=min(len(ra['energies'])*ca['timeStepS'],len(rb['energies'])*cb['timeStepS']);result['windowLabel']='Captured responses · common extent 0–'+format(common_end,'g')+' s'
  if ca['timeStepS']!=cb['timeStepS']:notices.append('Time-bin widths differ. Curves retain their native bins; no per-bin subtraction or hidden dB interpolation is performed.')
  for m in ra['analysis']['metrics']:
   n=by_id[m['id']];va=m['value'];vb=n['value'];reason='';delta=None
   if va is None or vb is None:reason=m['reason'] if va is None else n['reason']
   elif reasons:reason=' '.join(reasons)
   elif m['id']=='total_spl' and ca['durationS']!=cb['durationS']:
    # Exact common-window sums when the boundary belongs to both native grids.
    if all(abs(common_end/ctx['timeStepS']-round(common_end/ctx['timeStepS']))<1e-7 for ctx in (ca,cb)):
     vals=[sum(v for v in response['energies'][:round(common_end/ctx['timeStepS'])] if v is not None) for response,ctx in zip(responses,(ca,cb))]
     if all(v>0 for v in vals):va=10*math.log10(vals[0]/4e-10);vb=10*math.log10(vals[1]/4e-10);delta=vb-va;notices.append('Total SPL uses the common captured integration window; RT/clarity use each retained response and quality checks.')
    else:reason='A common integrated-level window needs aligned native bin boundaries.'
   else:delta=vb-va
   result['metrics'].append({'id':m['id'],'label':m['label'],'unit':m['unit'],'reference':va,'alternative':vb,'difference':delta,'status':'unavailable' if va is None or vb is None else 'context' if delta is None else 'caution' if m['status']=='caution' or n['status']=='caution' else 'available','reason':reason or ''})
  result['differenceAvailable']=any(m['difference'] is not None for m in result['metrics']);result['matchedSamples']=1 if not reasons else 0;result['excludedSamples']=0 if not reasons else 1
  if spec['relative']:notices.append('Each response is shown relative to its own peak for shape inspection; absolute metric values remain explicitly labelled.')
 result['eligibility']={'status':'compatible' if result['differenceAvailable'] and not reasons else 'context' if left and right else 'unavailable','reasons':list(dict.fromkeys(reasons)),'notices':list(dict.fromkeys(notices))};validate(result,'ComparisonResult');return result

def dispatch(service,c,did,doc):
 op,args=c['op'],c['args']
 if op=='result.context':return context(service,args['runId'])
 if op=='result.inspect':return inspect(service,args['datasetId'],args['sampleIndex'])
 if op=='comparison.query':return query(service,args['definition'],did)
 if op=='report.export':
  from .native_reporting import export
  return export(service,args['definition'],did)
 raise ProtocolError('Unknown analysis operation')
