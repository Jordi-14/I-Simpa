import React,{useEffect,useMemo,useState} from 'react';
import type {Run} from './domain';
import {Button} from './components';
import {ContextHelp} from './context-help';
import {responseDuration} from './synthetic-response';
import {hasEnergyResponse,responseComparisonProblem,commonResponseBands,responseComparisonCsv,responsePoints} from './response-comparison-data';
import './response-comparison.css';

export interface ResponseComparisonProps {
 runs:Run[];leftId:string;rightId:string;onLeft:(id:string)=>void;onRight:(id:string)=>void;onExport:(name:string,text:string,type?:string)=>void;
 band?:number;receiverId?:string;onBand?:(band:number)=>void;onReceiver?:(id:string)=>void;
}
export function ResponseComparison({runs,leftId,rightId,onLeft,onRight,onExport,band:controlledBand,receiverId:controlledReceiver,onBand,onReceiver}:ResponseComparisonProps){
 const left=runs.find(run=>run.id===leftId),right=runs.find(run=>run.id===rightId);
 const [localReceiver,setReceiver]=useState(''),[localBand,setBand]=useState(1000),[error,setError]=useState('');
 const receiverId=controlledReceiver??localReceiver,band=controlledBand??localBand;
 const chooseReceiver=(id:string)=>onReceiver?onReceiver(id):setReceiver(id),chooseBand=(value:number)=>onBand?onBand(value):setBand(value);
 useEffect(()=>{if(!left?.samples.some(s=>s.id===receiverId)){const first=left?.samples.find(s=>right?.samples.some(other=>other.id===s.id))||left?.samples[0];if(first)chooseReceiver(first.id)}},[leftId,rightId,receiverId]);
 const bands=commonResponseBands(left,right,receiverId);
 useEffect(()=>{if(bands.length&&!bands.includes(band))chooseBand(bands.includes(1000)?1000:bands[0])},[leftId,rightId,receiverId,bands.join(',')]);
 const problem=responseComparisonProblem(left,right,receiverId,band),a=left?.samples.find(s=>s.id===receiverId),b=right?.samples.find(s=>s.id===receiverId);
 const traces=useMemo(()=>!problem&&left&&right&&a&&b?[responsePoints(left,a,band),responsePoints(right,b,band)]:[],[left,right,a,b,band,problem]);
 const duration=Math.max(left?responseDuration(left):0,right?responseDuration(right):0,.001),x=(t:number)=>64+t/duration*766,y=(db:number)=>36-db/80*230;
 const path=(points:ReturnType<typeof responsePoints>)=>points.map((point,i)=>(i?'L':'M')+x(point.time)+','+y(point.levelDb)).join('');
 const options=runs.map(run=><option key={run.id} value={run.id} disabled={!hasEnergyResponse(run)}>{run.name} · {run.scenario}{hasEnergyResponse(run)?'':' · no energy response'}</option>);
 return <div className="response-comparison-workspace"><div className="response-comparison-controls">
  <label>Reference<select aria-label="Response reference run" value={leftId} onChange={e=>onLeft(e.target.value)}>{options}</select></label>
  <label>Alternative<select aria-label="Response alternative run" value={rightId} onChange={e=>onRight(e.target.value)}>{options}</select></label>
  <label>Point receiver<select aria-label="Response comparison receiver" value={receiverId} onChange={e=>chooseReceiver(e.target.value)}>{!left?.samples.length&&<option value="">No point receivers</option>}{left?.samples.map(s=><option key={s.id} value={s.id}>{s.name}{right?.samples.some(other=>other.id===s.id)?'':' · absent in alternative'}</option>)}</select></label>
  <label>Frequency<select aria-label="Response comparison band" value={band} disabled={!bands.length} onChange={e=>chooseBand(Number(e.target.value))}>{!bands.length&&<option value={band}>No common bands</option>}{bands.map(value=><option key={value} value={value}>{value>=1000?value/1000+'k':value} Hz</option>)}</select></label>
  <Button icon="download" disabled={!!problem} onClick={()=>{try{onExport('isimpa-synthetic-response-comparison.csv',responseComparisonCsv(left!,right!,receiverId,band),'text/csv');setError('')}catch(e){setError((e as Error).message)}}}>Export responses</Button>
  <ContextHelp label="Response comparison"><p>Compare the same point receiver and frequency in two captured runs. Different response durations share one time axis; neither is truncated.</p><p>Each synthetic energy trace is normalized to its own peak. This compares response shape and timing, not calibrated pressure, absolute SPL or a difference in dB between the traces.</p><p>Measured/reference response import and calibrated native response readers remain separate integration work.</p></ContextHelp>
 </div>
 <div className="response-comparison-canvas"><header><h2>{a?.name||'Energy responses'}</h2><span className="pill amber">Synthetic · relative energy</span></header>
 {error&&<p className="inline-error" role="alert">{error}</p>}
 {problem?<div className="response-comparison-unavailable" role="status"><strong>Response comparison unavailable</strong><p>{problem}</p><p>Capture Energy echogram at matching point receivers to compare response shapes.</p></div>:<>
 <div className="response-comparison-key"><span><i/>{left!.scenario} · {left!.name} · {responseDuration(left!)} s</span><span><i/>{right!.scenario} · {right!.name} · {responseDuration(right!)} s</span></div>
 <svg className="response-comparison-plot" viewBox="0 0 880 320" role="img" aria-label={`${a!.name} energy response overlay at ${band} Hz`} data-time-limit={duration}>
  {[0,-20,-40,-60,-80].map(db=><g key={db}><path d={`M64 ${y(db)}H830`} stroke="#dfe7ee"/><text x="54" y={y(db)+4} textAnchor="end">{db}</text></g>)}
  {[0,.25,.5,.75,1].map(t=><text key={t} x={x(duration*t)} y="289" textAnchor="middle">{Number((duration*t).toFixed(3))}</text>)}
  <path className="response-reference-trace" d={path(traces[0])} fill="none" stroke="#2476c7" strokeWidth="1.5"/><path className="response-alternative-trace" d={path(traces[1])} fill="none" stroke="#b47232" strokeWidth="1.5"/>
  <text x="8" y="18">dB re own peak</text><text x="770" y="314">Time · s</text>
 </svg>
 <div className="response-comparison-facts"><span>{band} Hz · XYZ {a!.position.map(v=>v.toFixed(2)).join(', ')} m</span><span>Independent peak normalization · 0 dB</span></div>
 <details><summary>Captured response definitions</summary>{[left!,right!].map(run=><dl key={run.id}><div><dt>Run</dt><dd>{run.name} · {run.id}</dd></div><div><dt>Project / scenario</dt><dd>{run.project.projectId} / {run.project.scenarioId||'Legacy'}</dd></div><div><dt>Approach</dt><dd>{run.calculationPlan?.find(group=>group.outputs.includes('echogram'))?.label||run.project.settings.method}</dd></div><div><dt>Response window</dt><dd>{responseDuration(run)} s</dd></div></dl>)}</details>
 </>}
 </div></div>;
}
