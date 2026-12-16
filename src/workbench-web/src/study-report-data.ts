import {reflectionValue,directReference} from './reflection-data';
import {capturedBands} from './frequency-capabilities';
import {materials} from './domain';
import type {Run,Metric,ResultSample,Vec3} from './domain';
import type {Study} from './study-model';
import {THIRD_OCTAVE_BANDS} from './bands';
import {analyseGeometry} from './geometry';
import {responseDuration,syntheticEnergyResponse} from './synthetic-response';
import {hasEnergyResponse} from './response-comparison-data';

export type ReportQuantity=Metric|'echogram';
export interface ReportDefinition {
 id:string;title:string;notes:string;runIds:string[];quantity:ReportQuantity;band:number;
 receiverId?:string;includeInputs:boolean;includeResults:boolean;includeValues?:boolean;
 legend?:{min:number;max:number};createdAt:string;updatedAt?:string;
}
export const reportQuantityLabel=(quantity:ReportQuantity)=>({direct:'Direct sound level',total:'Total sound level',t20:'T20',c50:'C50',echogram:'Echogram'}[quantity]);
export const reportQuantityUnit=(quantity:ReportQuantity)=>quantity==='t20'?'s':quantity==='echogram'?'dB re own peak':'dB';
export const reportLegend=(quantity:ReportQuantity)=>quantity==='t20'?{min:.3,max:1.8}:quantity==='c50'?{min:-5,max:15}:{min:50,max:85};
export const escapeReport=(value:unknown)=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]!));
export function createReportDefinition(study:Study):ReportDefinition {
 const complete=[...study.runs].reverse().filter(run=>run.status==='complete'),run=complete.find(run=>run.samples.length||run.mappingSamples?.length)||complete[0];
 const quantity:ReportQuantity=run?.reflections?'echogram':run?.project.settings.request?.outputs.includes('total')?'total':run?.project.settings.request?.outputs.includes('direct')?'direct':run&&hasEnergyResponse(run)?'echogram':'total';
 return {id:'report-'+crypto.randomUUID(),title:study.name+' · study report',notes:'',runIds:run?[run.id]:[],quantity,band:run&&capturedBands(run,quantity).includes(1000)?1000:run?capturedBands(run,quantity)[0]||1000:1000,receiverId:run?.samples[0]?.id,includeInputs:true,includeResults:!!(run?.samples.length||run?.mappingSamples?.length),includeValues:false,legend:reportLegend(quantity),createdAt:new Date().toISOString()};
}
export function reportAvailability(run:Run,definition:ReportDefinition):string|null {
 if(run.status!=='complete')return 'This run did not complete.';
 if(!capturedBands(run,definition.quantity).includes(definition.band))return 'This frequency was not captured.';
 if(definition.quantity==='echogram'){
  if(run.reflections)return run.reflections.pairs.some(p=>p.id===definition.receiverId)?null:'Choose a saved source / receiver pair.';
  if(!hasEnergyResponse(run))return 'No energy echogram was captured.';
  const receiver=run.samples.find(s=>s.id===definition.receiverId);if(!receiver)return 'The selected point receiver is absent from this run.';
  if(receiver.availableBands&&!receiver.availableBands.includes(definition.band))return 'This receiver has no data in the selected band.';
  const i=THIRD_OCTAVE_BANDS.indexOf(definition.band);if(!Number.isFinite(receiver.t20[i])||!Number.isFinite(receiver.c50[i])||receiver.t20[i]<=0)return 'Response inputs are incomplete.';
  return null;
 }
 if(run.project.settings.request&&!run.project.settings.request.outputs.includes(definition.quantity))return 'This quantity was not requested in the captured run.';
 if(definition.quantity==='c50'&&!run.timeData)return 'This run has no time-response data for C50.';
 if(!reportSamples(run,definition).some(s=>reportSampleValue(s,definition.quantity as Metric,definition.band)!==null))return 'No valid captured samples are available.';
 return null;
}
export function reportSamples(run:Run,definition:ReportDefinition):ResultSample[]{
 return run.mappingSamples?.length?run.mappingSamples:run.samples;
}
export function reportSampleValue(sample:ResultSample,metric:Metric,band:number):number|null {
 const index=THIRD_OCTAVE_BANDS.indexOf(band);if(index<0||sample.availableBands&&!sample.availableBands.includes(band))return null;
 const result=sample[metric]?.[index];return Number.isFinite(result)?result:null;
}
export function reportProblems(study:Study,definition:ReportDefinition):string[]{
 const problems:string[]=[];
 if(!['direct','total','t20','c50','echogram'].includes(definition.quantity))return ['This saved report quantity is unsupported. Choose a supported quantity.'];
 if(!definition.title.trim())problems.push('Enter a report title.');
 if(!definition.runIds.length)problems.push('Select at least one captured run.');
 if(new Set(definition.runIds).size!==definition.runIds.length)problems.push('A captured run was selected more than once.');
 for(const id of definition.runIds)if(!study.runs.some(run=>run.id===id))problems.push('A saved report refers to a missing run: '+id+'. Remove it or restore the original project file.');
 if(!Number.isFinite(definition.band)||definition.band<=0)problems.push('Choose a valid captured band frequency.');
 if(!definition.includeInputs&&!definition.includeResults)problems.push('Include inputs, results, or both.');
 const legend=definition.legend||reportLegend(definition.quantity);
 if(definition.quantity!=='echogram'&&(!Number.isFinite(legend.min)||!Number.isFinite(legend.max)||legend.min>=legend.max))problems.push('Legend minimum must be below maximum.');
 const selected=study.runs.filter(run=>definition.runIds.includes(run.id));
 if(definition.includeResults&&selected.length&&!selected.some(run=>!reportAvailability(run,definition)))problems.push('The selected quantity and frequency are unavailable in every selected run.');
 return problems;
}
const value=(number:number|null|undefined,digits=2)=>number===null||number===undefined||!Number.isFinite(number)?'Unavailable':number.toLocaleString('en-GB',{maximumFractionDigits:digits});
const pair=(key:string,text:unknown)=>'<div><dt>'+escapeReport(key)+'</dt><dd>'+escapeReport(text)+'</dd></div>';
const table=(headers:string[],rows:unknown[][])=>'<table><thead><tr>'+headers.map(h=>'<th>'+escapeReport(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(cell=>'<td>'+escapeReport(cell)+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
function energyFigure(run:Run,definition:ReportDefinition):string {
 if(run.reflections){const d=run.reflections,pairId=definition.receiverId!,ref=directReference(d,pairId,definition.band),rows=d.paths.filter(p=>p.pairId===pairId&&p.order>0),points=rows.map(p=>({p,...reflectionValue(d,p,definition.band)})),max=Math.max(100,...points.map(p=>p.time)),lo=Math.min(-45,...points.map(p=>p.level-3)),hi=Math.max(14,...points.map(p=>p.level+3)),x=(t:number)=>65+t/max*640,y=(v:number)=>240-(v-lo)/(hi-lo)*200;return '<p>Imported individual saved paths · '+definition.band+' Hz · '+escapeReport(d.bandwidth)+' bandwidth. All paths; no exclusions; Haas off. '+(ref?'Levels and delays relative to direct sound.':'No direct arrival: absolute time and saved levels.')+'</p><svg viewBox="0 0 740 280" role="img" aria-label="Saved reflection echogram">'+[0,.25,.5,.75,1].map(f=>'<text x="'+x(max*f)+'" y="260" text-anchor="middle">'+value(max*f,1)+'</text>').join('')+points.map(p=>'<path d="M'+x(p.time)+' 240V'+y(p.level)+'" stroke="#337ea4" fill="none"><title>'+escapeReport(p.p.id+' · '+p.p.faces.join(' → '))+'</title></path>').join('')+'<text x="65" y="20">'+(ref?'dB relative to direct':'Saved dB')+'</text><text x="600" y="279">Time · ms</text></svg><p class="note">'+escapeReport(d.provenance.file+' · '+d.provenance.sha256)+'<br>'+escapeReport(d.provenance.notes)+'</p>';}

 const receiver=run.samples.find(sample=>sample.id===definition.receiverId)!,points=syntheticEnergyResponse(run,receiver,definition.band),duration=responseDuration(run),x=(time:number)=>55+time/duration*650,y=(db:number)=>20-db/80*200;
 const trace=points.map((point,i)=>(i?'L':'M')+x(point.time)+','+y(point.levelDb)).join('');
 return '<p>'+escapeReport(receiver.name)+' · '+definition.band+' Hz · independent peak normalization, 0 dB · '+duration+' s</p><svg viewBox="0 0 740 270" role="img" aria-label="Synthetic energy response">'+[0,-20,-40,-60,-80].map(db=>'<path d="M55 '+y(db)+'H705" stroke="#dce4eb"/><text x="45" y="'+(y(db)+4)+'" text-anchor="end">'+db+'</text>').join('')+'<path d="'+trace+'" fill="none" stroke="#2476c7" stroke-width="1.4"/>'+[0,.25,.5,.75,1].map(f=>'<text x="'+x(duration*f)+'" y="245" text-anchor="middle">'+Number((duration*f).toFixed(3))+'</text>').join('')+'<text x="12" y="12">dB re own peak</text><text x="650" y="265">Time · s</text></svg>';
}
function scalarFigure(run:Run,definition:ReportDefinition,samples:ResultSample[]):string {
 const i=THIRD_OCTAVE_BANDS.indexOf(definition.band),metric=definition.quantity as Metric,legend=definition.legend||reportLegend(metric);
 const valid=samples.filter(s=>reportSampleValue(s,metric,definition.band)!==null),sources=run.project.entities.filter(e=>e.kind==='source'&&e.enabled&&(!run.project.settings.request||run.project.settings.request.sources.includes(e.id))),positions=[...valid.flatMap(s=>s.cell?.flat()||[s.position]),...sources.map(e=>e.position)];
 if(!positions.length)return '<p class="unavailable">No finite spatial values.</p>';
 const xs=positions.map(p=>p[0]),ys=positions.map(p=>p[1]),minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
 if(maxX-minX<1e-7||maxY-minY<1e-7)return '<p class="unavailable">This domain collapses in an XY projection. Inspect its spatial extent in the 3D view; captured sample values remain available.</p>';
 const scale=Math.min(650/(maxX-minX),310/(maxY-minY)),x=(p:Vec3)=>45+(p[0]-minX)*scale,y=(p:Vec3)=>330-(p[1]-minY)*scale;
 const color=(n:number)=>{const t=Math.max(0,Math.min(1,(n-legend.min)/(legend.max-legend.min)));return `hsl(${197-t*170}, ${38+t*18}%, ${77-t*8}%)`};
 const shapes=valid.map(s=>s.cell?.length?s.cell.map(polygon=>'<path d="M'+polygon.map(p=>x(p)+','+y(p)).join('L')+'Z" fill="'+color(s[metric][i])+'" stroke="'+color(s[metric][i])+'" stroke-width=".3"/>').join(''):'<circle cx="'+x(s.position)+'" cy="'+y(s.position)+'" r="3" fill="'+color(s[metric][i])+'"/>').join('');
 const markers=sources.map(source=>{const px=x(source.position),py=y(source.position);return '<path d="M'+px+' '+(py-5)+'l5 9h-10Z" fill="#aa742b" stroke="#fff"><title>'+escapeReport(source.name)+'</title></path>'}).join('');
 const swatches=Array.from({length:100},(_,j)=>'<rect x="'+(450+j*2.4)+'" y="345" width="2.5" height="10" fill="'+color(legend.min+(legend.max-legend.min)*j/99)+'"/>').join('');
 return '<svg viewBox="0 0 740 390" role="img" aria-label="Captured XY map"><rect width="740" height="390" fill="#fff"/>'+shapes+markers+swatches+'<text x="450" y="375">'+legend.min+'</text><text x="690" y="375" text-anchor="end">'+legend.max+' '+reportQuantityUnit(metric)+'</text><text x="45" y="350">XY projection · metres</text></svg><p class="legend">Fixed legend: '+legend.min+' to '+legend.max+' '+reportQuantityUnit(metric)+' · '+definition.band+' Hz. '+(valid.some(s=>s.cell?.length)?'Captured clipped cell footprints.':'Captured sample positions; no missing coverage was filled.')+'</p>';
}
function inputSection(run:Run):string {
 const p=run.project,geometry=analyseGeometry(p),surfaces=p.entities.filter(e=>e.kind==='surface'),included=(kind:string)=>p.entities.filter(e=>e.kind===kind&&e.enabled&&(!p.settings.request||(kind==='source'?p.settings.request.sources:p.settings.request.receivers).includes(e.id))),byMaterial=new Map<string,{name:string;count:number;area:number}>();
 for(const face of surfaces){const id=face.material||'Unassigned',entry=byMaterial.get(id)||{name:materials(p).find(m=>m.id===id)?.name||id,count:0,area:0};entry.count++;entry.area+=Number.isFinite(face.area)?face.area!:0;byMaterial.set(id,entry)}
 return '<section><h3>Captured inputs</h3><p class="note">'+(p.capturedMaterials?'Used material definitions are retained with this capture.':'Legacy capture: material IDs refer to the catalog; a separate original-definition snapshot was not stored.')+'</p><dl>'+pair('Project / scenario IDs',(p.projectId||'Legacy')+' / '+(p.scenarioId||'Legacy'))+pair('Geometry',geometry.status+' boundary · '+surfaces.length+' surfaces')+pair('Enclosed volume',geometry.volume===null?'Unavailable':value(geometry.volume)+' m³')+pair('Dimensions',p.dimensions.map(n=>value(n)).join(' × ')+' m')+pair('Included sources',included('source').length)+pair('Included point receivers',included('receiver').length)+pair('Included mapping surfaces',included('mapping').length)+pair('Environment',p.settings.temperature+' °C · '+p.settings.humidity+'% RH · '+p.settings.pressure+' Pa')+'</dl><h4>Assigned front finishes</h4>'+table(['Material / ID','Surfaces','Surface area · m²'],[...byMaterial].map(([id,m])=>[m.name+(m.name===id?'':' · '+id),m.count,value(m.area)]))+'<p class="note">Front-face area is listed here. Two-sided rear finishes and complete spectral definitions remain in the captured project inputs; this table is not an absorption calculation.</p><h4>Included sources</h4>'+table(['Source','World XYZ · m','Directivity / asset'],included('source').map(e=>[e.name,e.position.map(n=>value(n,3)).join(', '),e.source?.modelId||e.source?.directivity||'Legacy definition']))+'<h4>Requested methods</h4>'+(run.calculationPlan?.length?table(['Approach','Outputs','Captured settings'],run.calculationPlan.map(group=>[group.label,group.outputs.join(', '),JSON.stringify({settings:group.settings,frequencyAxis:group.frequencyAxis,bands:group.bands})])):'<p>'+escapeReport(p.settings.method)+' · legacy method record</p>')+'<h4>CAD revisions</h4>'+((p.cadSources||[]).length?table(['File','SHA-256'],p.cadSources!.map(source=>[source.name,source.sha256])):'<p>No linked CAD asset in these captured inputs.</p>')+((p.nativeDesign||p.entities.some(e=>e.binding||e.receiver||e.fitting||e.mappingHoles?.length))?'<h4>Captured acoustic definitions</h4><details><summary>Receiver orientation, regions, exclusions and native requests</summary><pre>'+escapeReport(JSON.stringify({objects:p.entities.filter(e=>e.binding||e.receiver||e.fitting||e.mappingHoles?.length).map(e=>({id:e.id,name:e.name,kind:e.kind,receiver:e.receiver,binding:e.binding,fitting:e.fitting,mappingHoles:e.mappingHoles})),nativeDesign:p.nativeDesign},null,2))+'</pre></details><p class="note">Native requests are stored input intent; the browser fixture does not establish their acoustic effect.</p>':'')+(run.advancedPreview?'<h4>Captured design fixture inputs</h4><p class="note">Interface example only; no native calculation was executed.</p><pre>'+escapeReport(JSON.stringify(run.advancedPreview.inputs,null,2))+'</pre>':'')+'</section>';
}
export function buildStudyReportHtml(study:Study,definition:ReportDefinition):string {
 const problems=reportProblems(study,definition);if(problems.length)throw Error(problems.join(' '));
 const selected=definition.runIds.map(id=>study.runs.find(run=>run.id===id)!);
 const runs=selected.map(run=>{
  let results='';if(definition.includeResults){const unavailable=reportAvailability(run,definition);if(unavailable)results='<section><h3>'+escapeReport(reportQuantityLabel(definition.quantity))+'</h3><p class="unavailable">Unavailable: '+escapeReport(unavailable)+'</p></section>';
   else if(definition.quantity==='echogram')results='<section><h3>'+(run.reflections?'Saved reflection echogram':'Energy echogram')+'</h3>'+energyFigure(run,definition)+'</section>';
   else{const metric=definition.quantity as Metric,samples=reportSamples(run,definition),index=THIRD_OCTAVE_BANDS.indexOf(definition.band),valid=samples.filter(s=>reportSampleValue(s,metric,definition.band)!==null),values=valid.map(s=>s[metric][index]);results='<section><h3>'+escapeReport(reportQuantityLabel(metric))+'</h3><dl>'+pair('Definition',definition.band+' Hz · '+reportQuantityUnit(metric)+(metric==='total'||metric==='direct'?' · Z weighting':''))+pair('Valid captured samples',valid.length+' / '+samples.length)+pair('Sample range',value(Math.min(...values))+' to '+value(Math.max(...values))+' '+reportQuantityUnit(metric))+'</dl>'+scalarFigure(run,definition,valid)+(definition.includeValues?'<h4>Captured sample values</h4>'+table(['Sample','Stable ID','X · m','Y · m','Z · m',reportQuantityUnit(metric)],samples.map(sample=>[sample.name,sample.id,...sample.position.map(n=>value(n,4)),value(reportSampleValue(sample,metric,definition.band),4)])):'')+'</section>'}
  }
  return '<article class="run"><h2>'+escapeReport(run.name)+' · '+escapeReport(run.scenario)+'</h2><p class="capture">Captured run '+escapeReport(run.id)+' · '+escapeReport(run.time)+'</p>'+results+(definition.includeInputs?inputSection(run):'')+'</article>';
 }).join('');
 return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:; base-uri \'none\'; form-action \'none\'"><title>'+escapeReport(definition.title)+'</title><style>'+reportStyle+'</style></head><body><header><p class="badge">I-Simpa Workbench · '+(selected.every(r=>r.reflections)?'IMPORTED SAVED REFLECTIONS':selected.some(r=>r.reflections)?'MIXED CAPTURED RESULTS · see each dataset’s provenance':'SYNTHETIC DEMONSTRATION DATA')+'</p><h1>'+escapeReport(definition.title)+'</h1><p>'+escapeReport(study.name)+' · report definition '+escapeReport(definition.id)+'</p><p class="notice">'+(selected.every(r=>r.reflections)?'Imported saved paths and levels. Geometry/material context is a separate snapshot; no new acoustic calculation or source calibration is claimed.':'Synthetic receiver fixtures are labelled in their sections. Imported saved-path data retains its own provenance. These views do not establish qualified native predictions or calibrated pressure responses.')+'</p></header>'+(definition.notes.trim()?'<section class="notes"><h2>Notes</h2><p>'+escapeReport(definition.notes)+'</p></section>':'')+runs+'<footer><p>Built from frozen run inputs. Later editable-model changes do not rewrite this report. Values marked unavailable are never replaced with zero.</p><details><summary>Reproducible report definition</summary><pre>'+escapeReport(JSON.stringify(definition,null,2))+'</pre></details></footer></body></html>';
}
const reportStyle=`:root{font-family:Arial,Helvetica,sans-serif;color:#21394e;background:#eef2f5}*{box-sizing:border-box}body{max-width:980px;margin:24px auto;padding:32px 40px;background:white;line-height:1.5}h1{font-size:28px;margin:12px 0}h2{font-size:21px;margin:20px 0 12px}h3{font-size:17px;margin:18px 0 10px}h4{font-size:14px;margin:16px 0 8px}p{font-size:13px}.badge{font-size:12px;font-weight:bold;color:#775c21;background:#fff4d6;padding:8px 10px}.notice,.unavailable{padding:10px 12px;background:#fff6e8;border-left:3px solid #b77c2e}.run{border-top:1px solid #cdd8e0;padding-top:12px;margin-top:26px}.capture,.note,.legend{color:#5f7180;font-size:12px}.notes p{white-space:pre-wrap}dl{font-size:13px}dl>div{display:grid;grid-template-columns:190px minmax(0,1fr);gap:12px;margin:6px 0}dt{color:#5d7283}dd{margin:0;overflow-wrap:anywhere}table{width:100%;border-collapse:collapse;font-size:12px}th,td{text-align:left;vertical-align:top;padding:6px 8px;border-bottom:1px solid #dfe6ec;overflow-wrap:anywhere}th{background:#f0f4f7}svg{width:100%;height:auto;max-height:420px;border:1px solid #dfe6ec;background:white}svg text{font:12px Arial;fill:#5c7184}footer{border-top:1px solid #cdd8e0;margin-top:30px;padding-top:12px}summary{cursor:pointer;font-size:12px}pre{font-size:11px;white-space:pre-wrap;overflow-wrap:anywhere}@page{size:A4;margin:14mm}@media print{:root{background:white}body{margin:0;padding:0;max-width:none}.run{break-before:page}h2,h3,h4{break-after:avoid}tr,svg,dl>div{break-inside:avoid}thead{display:table-header-group}.badge{-webkit-print-color-adjust:exact;print-color-adjust:exact}details{display:none}}@media(max-width:650px){body{margin:0;padding:20px}dl>div{grid-template-columns:1fr;gap:2px}}`;
