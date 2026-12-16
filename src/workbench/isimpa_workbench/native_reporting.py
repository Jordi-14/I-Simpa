"""Self-contained reports from immutable native captures and comparison queries."""
import copy,hashlib,html,json,math,re
from .wire_contract import validate,ProtocolError
from .native_analysis import query,positions,_array
E=lambda value:html.escape(str(value))

def limits(result):
 spec=result['definition'];finite=[]
 for key in ('referenceMap','alternativeMap'):
  if result[key]:finite.extend(v for s in result[key]['surfaces'] for v in s['levels'] if v is not None)
 if spec['legend']['mode']=='manual':return spec['legend']['min'],spec['legend']['max']
 if any(s['dataset']['quantity']['unit']=='°'for key in('referenceMap','alternativeMap')for s in(result[key]or{}).get('surfaces',[])):return -180,180
 return (math.floor(min(finite)),max(math.floor(min(finite))+1,math.ceil(max(finite)))) if finite else (0,1)

def colour(value,minimum,maximum,difference=False,phase=False):
 if value is None:return '#d7dfe4'
 if phase and not difference:
  import colorsys
  return '#'+''.join(f'{round(v*255):02x}'for v in colorsys.hls_to_rgb(((value+180)%360)/360,.55,.5/.9))
 if difference:
  t=max(-1,min(1,value/max(abs(minimum),abs(maximum),1e-12)));a=(50,109,177) if t<0 else (193,69,55);f=abs(t);return '#'+''.join(f'{round(247+(v-247)*f):02x}' for v in a)
 t=max(0,min(1,(value-minimum)/(maximum-minimum or 1)));stops=[(54,110,179),(64,173,181),(135,194,112),(235,194,77),(201,77,59)];i=min(3,int(t*4));f=t*4-i;return '#'+''.join(f'{round(a+(b-a)*f):02x}' for a,b in zip(stops[i],stops[i+1]))

def map_extent(service,maps,contexts):
 points=[]
 for data in maps:
  if data:
   for surface in data['surfaces']:
    xyz=_array(service,surface['dataset']['sampleGeometry']['positions']);points.extend((xyz[i],xyz[i+1]) for i in range(0,len(xyz),3))
 for ctx in contexts:points.extend(tuple(s['positionM'][:2]) for s in ctx['sources'])
 return (min(p[0] for p in points),max(p[0] for p in points),min(p[1] for p in points),max(p[1] for p in points)) if points else None

def map_svg(service,data,ctx,minimum,maximum,difference=False,extent=None):
 items=[];allpoints=[];quantity=data['surfaces'][0]['dataset']['quantity'] if data['surfaces'] else {};unit='dB' if quantity.get('referenceValue') else quantity.get('unit','native value')
 for surface in data['surfaces']:
  d=surface['dataset'];g=d['sampleGeometry'];xyz=_array(service,g['positions']);tri=_array(service,g['triangles']);allpoints.extend((xyz[i],xyz[i+1]) for i in range(0,len(xyz),3));items.append((surface,xyz,tri))
 allpoints.extend((s['positionM'][0],s['positionM'][1]) for s in ctx['sources'])
 if not allpoints:return '<p>No matching captured surfaces.</p>'
 xmin,xmax,ymin,ymax=extent or (min(p[0] for p in allpoints),max(p[0] for p in allpoints),min(p[1] for p in allpoints),max(p[1] for p in allpoints));scale=min(630/(xmax-xmin or 1),390/(ymax-ymin or 1))
 def xy(x,y):return (35+(x-xmin)*scale,25+(ymax-y)*scale)
 chunks=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 470" role="img" aria-label="Captured native mapping">']
 for surface,xyz,tri in items:
  chunks.append('<metadata>'+E(json.dumps({'datasetId':surface['dataset']['datasetId'],'sampling':surface['dataset'].get('sampling')},sort_keys=True))+'</metadata>')
  vals=surface['differences'] if difference else surface['levels']
  owners=_array(service,surface['dataset']['sampleGeometry']['sampleIndices']) if 'sampleIndices' in surface['dataset']['sampleGeometry'] else range(len(vals))
  for i,owner in enumerate(owners):
   value=vals[owner]
   points=' '.join(','.join(format(v,'.3f') for v in xy(xyz[tri[i*3+j]*3],xyz[tri[i*3+j]*3+1])) for j in range(3));fill=colour(value,minimum,maximum,difference,unit=='°');chunks.append(f'<polygon points="{points}" fill="{fill}" stroke="{fill}" stroke-width=".3"><title>{E(surface["dataset"].get("receiverLabel","Mapping surface"))} · {E(value if value is not None else "Unavailable")}</title></polygon>')
 for index,source in enumerate(ctx['sources']):
  tag=re.match(r'^S\d+\b',source['label'],re.I);tag=tag.group() if tag else source['label'][:12];x,y=xy(*source['positionM'][:2]);chunks.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="4" fill="#b77925" stroke="white"/><text x="{x+7:.3f}" y="{y+(-9 if index%2 else 14):.3f}" font-size="10">{E(tag)}</text>')
 for i in range(180):chunks.append(f'<rect x="{35+i*2}" y="436" width="2.1" height="10" fill="{colour(minimum+(maximum-minimum)*i/179,minimum,maximum,difference,unit=='°')}"/>')
 chunks.append(f'<text x="35" y="464" font-size="12">{minimum:g} {E(unit)}</text><text x="395" y="464" text-anchor="end" font-size="12">{maximum:g} {E(unit)}</text></svg>');return ''.join(chunks)

def response_svg(result,keys=None):
 traces=[];alllevels=[];end=0
 for key in (keys or (('referenceResponse',) if result['definition']['referenceRunId']==result['definition']['alternativeRunId'] else ('referenceResponse','alternativeResponse'))):
  r=result[key]
  if r is None:continue
  finite=[v for v in r['levels'] if v is not None];peak=max(finite) if finite else 0;values=[v-peak if v is not None and result['definition']['relative'] else v for v in r['levels']];alllevels.extend(v for v in values if v is not None);end=max(end,r['times'][-1] if r['times'] else 0);traces.append((r['times'],values))
 low=math.floor(min(alllevels)/10)*10 if alllevels else -80;high=max(low+10,math.ceil(max(alllevels)/10)*10) if alllevels else 0;out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 320" role="img" aria-label="Native energy response overlay">']
 for i in range(5):
  y=25+i*60;out.append(f'<path d="M60 {y}H870" stroke="#d8e2eb"/><text x="52" y="{y+4}" font-size="11" text-anchor="end">{high-(high-low)*i/4:g}</text>')
 for n,(times,values) in enumerate(traces):
  path='';pen=False
  for t,v in zip(times,values):
   if v is None:pen=False;continue
   x=60+t/(end or 1)*810;y=265-(v-low)/(high-low)*240;path+=('L' if pen else 'M')+f'{x:.3f},{y:.3f}';pen=True
  out.append(f'<path d="{path}" fill="none" stroke="{["#236fb4","#c6792d"][n]}" stroke-width="1.3"/>')
 out.append(f'<text x="60" y="300" font-size="12">0 s</text><text x="870" y="300" font-size="12" text-anchor="end">{end:g} s</text></svg>');return ''.join(out)

def _render_one(service,definition,did=None):
 validate(definition,'ReportDefinition');result=query(service,definition['comparison'],did);spec=result['definition'];single=spec['referenceRunId']==spec['alternativeRunId'];a=service.jobs[spec['referenceRunId']]['dto'];b=service.jobs[spec['alternativeRunId']]['dto'];lo,hi=limits(result);band_names=[]
 if result['commonBands']:
  from .native_analysis import _selected
  ds=next((s['dataset'] for s in (result['referenceMap'] or {}).get('surfaces',[])),(result['referenceResponse'] or {}).get('dataset'))
  if ds is None and spec['kind']=='values':ds=next((service.datasets[i]['descriptor'] for i in a['datasetIds'] if service.datasets[i]['descriptor']['kind']=='scalar_band' and service.datasets[i]['descriptor']['receiverDomain']=='point' and (not spec.get('quantityId') or service.datasets[i]['descriptor']['quantity']['quantityId']==spec['quantityId'])),None)
  if ds:
   try:band_names=[band['nominalHz'] for band in _selected(ds,result['commonBands'],spec['frequencySelection'])]
   except (ValueError,ProtocolError):pass
 css='body{font:14px/1.5 system-ui,sans-serif;color:#263c50;margin:30px auto;max-width:1180px;padding:20px}h1{font-size:27px}h2{font-size:19px;border-bottom:1px solid #d5e0e9;padding-bottom:7px;margin-top:28px}h3{font-size:15px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:22px}figure{margin:0}svg{width:100%;height:auto}table{border-collapse:collapse;width:100%;font-size:12px}th,td{text-align:left;padding:7px;border-bottom:1px solid #dce5ed;vertical-align:top;overflow-wrap:anywhere}th{background:#f0f5f8}.notice{padding:10px 14px;background:#f4f7fa;border:1px solid #dce5ed}.mono{font:11px/1.5 ui-monospace,monospace;overflow-wrap:anywhere}.notes{white-space:pre-wrap}.muted{color:#597084}.print{padding:8px 14px}figure,section{break-inside:avoid}@media print{@page{size:A4 landscape;margin:12mm}body{max-width:none;margin:0;padding:0;font-size:11px}.print{display:none}h1{font-size:23px}h2{font-size:16px}.values{break-inside:auto}tr{break-inside:avoid}}'
 chunks=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+E(definition['name'])+'</title><style>'+css+'</style><body><button class="print" onclick="window.print()">Print / Save PDF</button><h1>'+E(definition['name'])+'</h1><p class="muted">Captured native results · original run context</p>']
 if definition['notes']:chunks.append('<p class="notes">'+E(definition['notes'])+'</p>')
 chunks.append('<section><h2>Capture basis</h2><table><tr><th></th><th>Reference A / captured run</th>'+('' if single else '<th>Alternative B</th>')+'</tr>')
 for label,left,right in [('Run',a['runId'],b['runId']),('Scenario',result['referenceContext']['scenarioName'],result['alternativeContext']['scenarioName']),('Sources',len(result['referenceContext']['sources']),len(result['alternativeContext']['sources'])),('Response duration / time step',f"{result['referenceContext']['durationS']} s / {result['referenceContext']['timeStepS']} s",f"{result['alternativeContext']['durationS']} s / {result['alternativeContext']['timeStepS']} s"),('Receiver radius',result['referenceContext']['receiverRadiusM'],result['alternativeContext']['receiverRadiusM']),('Mode',result['referenceContext']['mode'],result['alternativeContext']['mode']),('Input hash',a['capture']['inputHash'],b['capture']['inputHash']),('Engine hash',a['capture']['executableHash'],b['capture']['executableHash'])]:chunks.append('<tr><th>'+E(label)+'</th><td>'+E(left)+'</td>'+('' if single else '<td>'+E(right)+'</td>')+'</tr>')
 chunks.append('</table><p>Selected nominal bands: '+E(', '.join(format(v,'g')+' Hz' for v in band_names))+'</p><p>Groups: '+E('All captured groups' if spec['groups'] is None else ', '.join(spec['groups']) or 'None')+' · '+E(result['windowLabel'])+'</p><p>Eligibility: '+E(result['eligibility']['status'])+'</p></section>')
 notices=result['eligibility']['reasons']+result['eligibility']['notices']
 if notices:chunks.append('<div class="notice">'+''.join('<p>'+E(v)+'</p>' for v in notices)+'</div>')
 if spec['kind']=='maps' and result['referenceMap']:
  extent=map_extent(service,[result['referenceMap'],result['alternativeMap']],[result['referenceContext'],result['alternativeContext']])
  sampling=[{'datasetId':v['dataset']['datasetId'],'definition':v['dataset'].get('sampling')}for key in ('referenceMap','alternativeMap')for v in (result[key]or{}).get('surfaces',[])if v['dataset'].get('sampling')]
  if sampling:chunks.append('<p>Sampling: '+E(', '.join(sorted({v['definition']['estimatorId'] for v in sampling})))+' · values represent physical measurement cells; drawing triangles do not add measurements.</p>')
  if sampling:chunks.append('<details><summary>Receiver sampling definitions</summary><pre class="mono">'+E(json.dumps(sampling,indent=2))+'</pre></details>')
  q=result['referenceMap']['surfaces'][0]['dataset']['quantity']if result['referenceMap']['surfaces']else{};display_unit='dB'if q.get('referenceValue')else q.get('unit','native value')
  chunks.append('<section><h2>Captured level maps</h2><p>'+('Shared legend '+E(lo)+'–'+E(hi)+' '+E(display_unit) if result['sharedScale'] else 'Separate legends: absolute measurement bases differ')+' · grey values are unavailable. Both maps use the same spatial extent.</p><div class="'+('single' if single else 'pair')+'">')
  for key,ctx,title in ([('referenceMap','referenceContext','Captured run')] if single else [('referenceMap','referenceContext','Reference A'),('alternativeMap','alternativeContext','Alternative B')]):
   data=result[key]
   if data is None:continue
   finite=[v for s in data['surfaces'] for v in s['levels'] if v is not None];low,high=(lo,hi) if result['sharedScale'] or not finite else (math.floor(min(finite)),max(math.floor(min(finite))+1,math.ceil(max(finite))))
   chunks.append('<figure><h3>'+title+'</h3>'+map_svg(service,data,result[ctx],low,high,extent=extent)+'</figure>')
  chunks.append('</div></section>')
  if result['differenceAvailable'] and not single:
   values=[abs(v) for s in result['referenceMap']['surfaces'] for v in s['differences'] if v is not None];limit=spec['legend']['differenceLimit'] if spec['legend']['mode']=='manual' else max(1,math.ceil(max(values) if values else 1));chunks.append('<section><h2>Difference B − A</h2><p>'+str(result['matchedSamples'])+' matched finite differences · '+str(result['excludedSamples'])+' unavailable reference patches.</p>'+map_svg(service,result['referenceMap'],result['referenceContext'],-limit,limit,True,extent)+'</section>')
 elif result['referenceResponse']:
  separate=not single and (not result['sharedScale'] or result['referenceContext']['timeStepS']!=result['alternativeContext']['timeStepS'])
  curves=('<p>Separate native bin-energy charts: bin widths or measurement bases differ. No per-bin subtraction or hidden interpolation.</p><div class="pair">'+''.join('<figure><h3>'+title+'</h3>'+response_svg(result,(key,))+'</figure>' for key,title in [('referenceResponse','Reference A'),('alternativeResponse','Alternative B')])+'</div>') if separate else response_svg(result)
  chunks.append('<section><h2>Point receiver energy responses</h2><p>'+('Blue: captured response' if single or separate else 'Blue: reference A · amber: alternative B')+' · '+('each response relative to its own peak' if spec['relative'] else 'absolute dB re 20 µPa')+'. Native bins and timing are retained.</p>'+curves+'</section>')
  chunks.append('<section><h2>Acoustic metrics</h2><table><tr><th>Metric</th><th>Reference A / value</th>'+('' if single else '<th>Alternative B</th><th>B − A</th>')+'<th>Quality / reason</th></tr>')
  for m in result['metrics']:
   fmt=lambda v:'Unavailable' if v is None else format(v,'.5g')
   chunks.append('<tr>'+''.join('<td>'+E(v)+'</td>' for v in ([m['label']+' · '+m['unit'],fmt(m['reference'])]+([] if single else [fmt(m['alternative']),fmt(m['difference'])])+[m['status']+(' · '+m['reason'] if m['reason'] else '')]))+'</tr>')
  chunks.append('</table></section>')
 if spec['kind']=='values':
  chunks.append('<section><h2>Captured band values</h2><table><tr><th>Observation / quantity</th><th>A</th><th>B</th><th>B − A</th><th>Unit / quality</th></tr>')
  for m in result['metrics']:
   chunks.append('<tr>'+''.join('<td>'+E('Unavailable' if v is None else v)+'</td>' for v in [m['label'],m['reference'],m['alternative'],m['difference'],m['unit']+' · '+m['status']+' '+m['reason']])+'</tr>')
  chunks.append('</table></section>')
 if definition['includeInputs']:
  chunks.append('<section class="values"><h2>Changed captured inputs</h2><table><tr><th>Category / item</th><th>Reference A</th><th>Alternative B</th></tr>')
  for c in result['changes']:chunks.append('<tr><td>'+E(c['category']+' · '+c['label'])+'</td><td class="mono">'+E(c['before'])+'</td><td class="mono">'+E(c['after'])+'</td></tr>')
  chunks.append('</table></section>')
 if definition['includeValues'] and result['referenceMap']:
  quantity=result['referenceMap']['surfaces'][0]['dataset']['quantity'] if result['referenceMap']['surfaces'] else {};map_unit='dB' if quantity.get('referenceValue') else quantity.get('unit','native value')
  chunks.append('<section class="values"><h2>Visible reference patches and differences</h2><table><tr><th>Surface / group</th><th>Patch</th><th>A · '+E(map_unit)+'</th><th>B − A · '+E(map_unit)+'</th></tr>')
  for s in result['referenceMap']['surfaces']:
   d=s['dataset']
   for i,(v,delta) in enumerate(zip(s['levels'],s['differences'])):chunks.append('<tr>'+''.join('<td>'+E(x)+'</td>' for x in [d.get('receiverLabel',d['receiverId'])+' / '+d.get('receiverGroupPath','Ungrouped'),i+1,'Unavailable' if v is None else format(v,'.7g'),'Unavailable' if delta is None else format(delta,'.7g')])+'</tr>')
  chunks.append('</table></section>')
 chunks.append('<section><h2>Derivation and provenance</h2><p>Captured native quantities retain their engine, units and measurement support. SPPS datasets retain energy-bin/surface estimators; direct-point datasets retain calibrated discrete-frequency pressure and input coherence. No pressure waveform or phase is inferred from energy. Every sampling definition retains its declared approximation. Receiver/parameter quality guards do not establish convergence or measurement agreement.</p><p class="mono">Definition '+E(json.dumps(definition,ensure_ascii=False,sort_keys=True))+'</p></section></body></html>');return '\n'.join(chunks).encode()

def render(service,definition,did=None):
 primary=copy.deepcopy(definition);sections=primary.pop('sections',[]);data=_render_one(service,primary,did).decode()
 for index,section in enumerate(sections):
  part={**primary,'name':section['name'],'comparison':section,'includeInputs':False}
  body=_render_one(service,part,did).decode().split('<body>',1)[1].rsplit('</body>',1)[0]
  import re
  body=re.sub(r'<button class="print".*?</button>','',body,count=1);body=re.sub(r'<section><h2>Capture basis</h2>.*?</section>','',body,flags=re.S);body=re.sub(r'<section><h2>Derivation and provenance</h2>.*?</section>','',body,flags=re.S);body=body.replace('<h1>','<h2>',1).replace('</h1>','</h2>',1)
  data=data.replace('</body></html>','<section>'+body+'</section></body></html>')
 return data.encode()

def saved_html(service,definition,did=None):
 from .native_study import ensure
 owner=did if did is not None else service.active_document_id
 if owner:
  study=ensure(service,owner)
  for r in study.reports:
   if {k:v for k,v in r.items() if k!='htmlSha256'}=={k:v for k,v in definition.items() if k!='htmlSha256'}:
    data=getattr(study,'report_assets',{}).get(r['id'])
    if data and hashlib.sha256(data).hexdigest()==r['htmlSha256']:return data
 return render(service,definition,did)

def export(service,definition,did=None):
 data=saved_html(service,definition,did);digest=hashlib.sha256(data).hexdigest();path=service.storage/'reports'/digest/'report.html';path.parent.mkdir(parents=True,exist_ok=True)
 if not path.exists():path.write_bytes(data)
 return service.asset(path,'saved_copy',definition['name']+'.html')
