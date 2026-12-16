import {PropagationEnvironment} from './native-settings';
import {ContextHelp} from './context-help';
import { Spectrum, majorBand } from './bands';
import React, { useMemo, useState } from 'react';
import { BANDS, Project, bandLabel, doc, parseNumber } from './domain';
import { Button, Field, useDocument } from './components';
import { analyseGeometry, projectedFloorArea, spaceName } from './geometry';
import { roomStatistics, roomStatisticsKey } from './room-statistics';
import { NoiseSpectrumEditor } from './noise-spectrum';
import easeReference from './data/ease-material-bindings.json';

type RoomCalculation = { key: string; statistics: ReturnType<typeof roomStatistics> };
const number=(n:number|null)=>n===null?'Missing':n.toLocaleString('en-GB',{maximumFractionDigits:2});
const time=(n:number|null)=>n===null?'Unavailable':Number.isFinite(n)?n.toFixed(2):'∞';
export function RoomProperties({onLocate}:{onLocate:(ids:string[])=>void}) {
    const {project} = useDocument(), report = useMemo(() => analyseGeometry(project), [project]);
    const [tab,setTab] = useState('geometry'), [scope,setScope] = useState('all');
    const selected = report.spaces.find(s => s.id === scope), space = selected || (report.spaces.length === 1 ? report.spaces[0] : undefined);
    const [calculations,setCalculations] = useState<Record<string,RoomCalculation>>({});
    const keys = useMemo(() => report.status === 'closed' ? Object.fromEntries(report.spaces.map(s => [s.id,roomStatisticsKey(project,s)])) : {},[project,report]);
    const targets = selected ? [selected] : report.spaces;
    const hasCalculation = targets.some(s => calculations[s.id]);
    const current = report.status === 'closed' && targets.length > 0 && targets.every(s => calculations[s.id]?.key === keys[s.id]);
    const statistics = report.status === 'closed' && space ? calculations[space.id]?.statistics : undefined;
    const calculate = () => {
        if(report.status !== 'closed')return;
        const next = {...calculations};
        targets.forEach(s => { next[s.id] = {key:keys[s.id],statistics:roomStatistics(project,s)}; });
        setCalculations(next);
    };
    const [error,setError] = useState('');
    const update=(label:string,mutate:(p:Project)=>void)=>{try{doc.commit(label,mutate);setError('')}catch(e){setError((e as Error).message)}};
    const settings=(patch:Partial<Project['settings']>,label:string)=>update(label,p=>Object.assign(p.settings,patch));
    const noise=selected ? project.room?.spaces[selected.id]?.noise || project.room!.noise : project.room!.noise;
    const inherited=!!selected&&!project.room?.spaces[selected.id]?.noise;
    return <div className="room-properties"><div className="room-heading"><label className="field"><span>Scope</span><select aria-label="Room scope" value={selected?.id || 'all'} onChange={e=>setScope(e.target.value)}><option value="all">Whole project</option>{report.spaces.length>1&&report.spaces.map((s,i)=><option key={s.id} value={s.id}>{spaceName(project,s,i)}</option>)}</select></label><ContextHelp label="Room properties"><p>Geometry and volume update automatically. Absorption and Sabine/Eyring estimates refresh only when you choose Calculate or Recalculate.</p><p>Spaces are separate enclosed air volumes. Layers and freestanding panels do not create Spaces. Floor area counts each level separately.</p><p>Noise uses unweighted third-octave levels, independent of predicted source noise. Replace the example levels with study data.</p><p>Environment is shared with Calculate. Changing temperature, humidity or pressure marks room estimates as stale.</p></ContextHelp></div>
    <div className="room-tabs" role="tablist">{[['geometry','Geometry'],['absorption','Absorption'],['rt','Reverberation'],['noise','Noise'],['environment','Environment']].map(([id,label])=><button key={id} role="tab" data-room-tab={id} aria-selected={tab===id} className={tab===id?'active':''} onClick={()=>setTab(id)}>{label}</button>)}</div>
    <div className="room-tab-content">{error&&<p role="alert" className="inline-error">{error}</p>}
    <div className={'room-status '+(report.status==='closed'?'closed':'open')} data-testid="room-status"><strong>{report.status==='closed'?'Closed boundary detected':report.status==='open'?'Open enclosure · room estimates unavailable':'Geometry needs attention'}</strong>{report.status!=='closed'&&<><p>{report.problems.join(' ')||`${report.openEdges.length} open boundary edges. Re-enable the missing faces or complete the surrounding enclosure.`}</p><Button onClick={()=>onLocate(report.issueIds)}>Locate boundary issues</Button></>}</div>
    {(tab==='absorption'||tab==='rt')&&<div className={'room-calculation '+(current?'current':hasCalculation?'stale':'empty')}
        data-testid="room-calculation" data-state={report.status!=='closed'?'invalid':current?'current':hasCalculation?'stale':'empty'}>
        <div role="status"><strong>{report.status!=='closed'?'Room estimates unavailable':current?'Up to date':hasCalculation?'Inputs changed':'Not calculated'}</strong>
        {!current&&<p>{report.status!=='closed'?'Close the enclosure to calculate.':hasCalculation?'Previous estimates shown. Recalculate to update.':'Absorption · Sabine · Eyring'}</p>}</div>
        <Button className="primary" data-testid="calculate-room" disabled={report.status!=='closed'||current} onClick={calculate}>{hasCalculation?'Recalculate':'Calculate'}</Button>
    </div>}
    {tab==='geometry'&&<><div className="room-stats"><div><span>{selected?'Space volume':'Total enclosed volume'}</span><strong data-testid="room-volume">{report.status==='closed'?number((selected?.volume??report.volume)!):'Unavailable'} <small>m³</small></strong></div><div><span>Enclosing surface area</span><strong>{report.status==='closed'?number(selected?.area??report.spaces.reduce((n,s)=>n+s.area,0)):'Unavailable'} <small>m²</small></strong></div></div>
    <div className="property-pair"><span>Floor area · plan projection</span><strong>{report.status==='closed'?number((selected?[selected]:report.spaces).reduce((sum,s)=>sum+projectedFloorArea(project,s),0)):'Unavailable'} m²</strong></div>{report.status==='closed'&&report.spaces.length>1&&<section><h3>Detected Spaces</h3>{report.spaces.map((s,i)=><div className="space-row" key={s.id}><Field label={'Space '+(i+1)+' name'} value={spaceName(project,s,i)} onError={setError} onCommit={name=>update('Rename Space',p=>{if(!name.trim())throw Error('Enter a space name.');p.room!.spaces[s.id]={...p.room!.spaces[s.id],name:name.trim()}})}/><strong>{number(s.volume)} m³</strong><Button onClick={()=>onLocate(s.faceIds)}>Select boundary</Button></div>)}</section>}
    {report.status==='closed'&&report.spaces.length===1&&<Button onClick={()=>onLocate(report.spaces[0].faceIds)}>Select room boundary</Button>}
    <details><summary>Geometry check details</summary><p>Planar boundary and edge checks use a 0.01 mm tolerance and preserve the original CAD coordinates. This is a prototype geometry check; full meshing, intersections and production geometry qualification remain separate.</p></details></>}
    {tab==='absorption'&&(statistics?<>
        {!current&&<p className="previous-estimate">Previous calculation · inputs changed</p>}
        <div className="property-pair"><span>Total exposed surface area</span><strong>{number(statistics.area)} m²</strong></div>
        <table className="data-table"><thead><tr><th>Material</th><th>Exposed area · m²</th></tr></thead><tbody>{statistics.byMaterial.map((m,i)=><tr key={i}><td>{m.name}</td><td>{number(m.area)}</td></tr>)}</tbody></table>
        <table className="data-table"><thead><tr><th>Hz</th><th>Mean α</th><th>Absorption · m²</th></tr></thead><tbody>{BANDS.map((band,i)=><tr key={band}><td>{bandLabel(band)}</td><td>{statistics.average[i]===null?'Missing':statistics.average[i]!.toFixed(3)}</td><td>{number(statistics.absorption[i])}</td></tr>)}</tbody></table>
        
        {space&&space.faceIds.length===565&&space.faceIds.every(id=>id in easeReference.bindings)&&<details><summary>EASE material comparison</summary><p>Current calculated absorption versus the verified EASE face/material data. Each panel rear is counted separately. CAD panel outlines differ by up to 7 mm; these two columns contain surface absorption only; atmospheric loss is added separately to RT.</p><table className="data-table"><thead><tr><th>Hz</th><th>Current A · m²</th><th>EASE A · m²</th><th>Difference</th></tr></thead><tbody>{easeReference.frequencies_hz.map((frequency,i)=>{const current=statistics.absorption[BANDS.indexOf(frequency)],reference=easeReference.referenceAbsorption_m2[i];return <tr key={frequency}><td>{bandLabel(frequency)}</td><td>{number(current)}</td><td>{number(reference)}</td><td>{current===null?'Missing':((current-reference)/reference*100).toFixed(4)+'%'}</td></tr>})}</tbody></table><p className="micro">This compares input absorption, not an archived EASE ray-tracing result. Recalculate after changing assignments.</p></details>}
    </>:<p className="secondary">{report.status!=='closed'?'An open or invalid enclosure cannot supply a room estimate.':space?'Click Calculate to inspect this room’s absorption.':'Select a Space to inspect its absorption.'}</p>)}
    {tab==='rt'&&<>{statistics?<>
        <span className="pill">{current?'Statistical estimate':'Previous calculation · inputs changed'} · seconds</span>
        <RTPlot a={statistics.sabine} b={statistics.eyring}/>
        <table className="data-table rt-table"><thead><tr><th>Hz</th><th>Sabine · s</th><th>Eyring · s</th></tr></thead><tbody>{BANDS.map((band,i)=><tr key={band}><td>{bandLabel(band)}</td><td data-sabine={band}>{time(statistics.sabine[i])}</td><td data-eyring={band}>{time(statistics.eyring[i])}</td></tr>)}</tbody></table>
        <details><summary>Calculation assumptions</summary><p>Diffuse-field statistical estimates from the geometry and material coefficients captured by Calculate. Sabine: 0.163 V / [ΣSα + 4mV]. Eyring: 0.163 V / [−S ln(1−mean α) + 4mV]. Atmospheric attenuation follows ISO 9613-1 at the stored temperature, humidity and pressure. The energy-loss coefficient m = attenuation in dB/m × ln(10)/10. The 0.163 coefficient follows the existing I-Simpa CTR convention. Background noise does not enter these formulas. They are separate from simulated receiver decay results and are not a qualified SPPS/TCR run.</p></details>
    </>:report.status==='closed'&&report.spaces.length>1?<>
        <p>Select a Space for its curves. Calculate at Whole project scope to refresh every Space. There is no combined project RT.</p>
        <table className="data-table space-rt-table"><thead><tr><th>Space</th><th>Sabine 1 kHz</th><th>Eyring 1 kHz</th></tr></thead><tbody>{report.spaces.map((s,i)=>{
            const calculation=calculations[s.id], stat=calculation?.statistics;
            return <tr key={s.id}><td><button onClick={()=>setScope(s.id)}>{spaceName(project,s,i)}</button><small>{!calculation?'Not calculated':calculation.key===keys[s.id]?'Up to date':'Inputs changed'}</small></td><td>{stat?time(stat.sabine[BANDS.indexOf(1000)])+' s':'Not calculated'}</td><td>{stat?time(stat.eyring[BANDS.indexOf(1000)])+' s':'Not calculated'}</td></tr>;
        })}</tbody></table>
    </>:<p>{report.status==='closed'?'Click Calculate to show Sabine and Eyring estimates.':'Close the enclosure to calculate Sabine and Eyring estimates.'}</p>}</>}
    {tab==='noise'&&<><div className="property-pair"><span>Unweighted band levels</span><strong>dB SPL</strong></div>
        {selected&&<label className="check-field"><input type="checkbox" aria-label="Use project default noise" checked={inherited} onChange={e=>update('Change Space noise inheritance',p=>{const item=p.room!.spaces[selected.id]||{};p.room!.spaces[selected.id]={...item,noise:e.target.checked?undefined:[...p.room!.noise]}})}/>Use project default</label>}
        <NoiseSpectrumEditor key={selected?.id||'project'} value={noise} inherited={inherited} onError={setError} onChange={(values,label)=>update(label,p=>{
            if(selected){const item=p.room!.spaces[selected.id]||{};p.room!.spaces[selected.id]={...item,noise:values};}
            else p.room!.noise=values;
        })}/>
        
    </>}
    {tab==='environment'&&<><PropagationEnvironment project={project}/><Button onClick={()=>settings({temperature:25,humidity:60,pressure:101300},'Use EASE report atmosphere')}>Use EASE report conditions</Button><Field label="Temperature" value={project.settings.temperature} unit="°C" onError={setError} onCommit={v=>settings({temperature:parseNumber(v)},'Edit temperature')}/><Field label="Relative humidity" value={project.settings.humidity} unit="%" onError={setError} onCommit={v=>settings({humidity:parseNumber(v)},'Edit humidity')}/><Field label="Atmospheric pressure" value={project.settings.pressure||101325} unit="Pa" onError={setError} onCommit={v=>settings({pressure:parseNumber(v)},'Edit pressure')}/></>}
    </div></div>;
}
function RTPlot({a,b}:{a:Spectrum;b:Spectrum}) {
 const finite=(v:number|null):v is number=>v!==null&&Number.isFinite(v),max=Math.max(...a.filter(finite),...b.filter(finite),1)*1.15;
 const path=(values:Spectrum)=>{let d='';values.forEach((v,i)=>{if(v===null)return;d+=(i===0||values[i-1]===null?'M':'L')+(40+i/(BANDS.length-1)*320)+','+(140-Math.min(max,Number.isFinite(v)?v:max)/max*110)});return d};
 return <svg className="rt-plot" viewBox="0 0 400 180" aria-label="Third-octave Sabine and Eyring statistical reverberation time"><path d="M40 20V140H370" stroke="#afbbc4" fill="none"/>{[.25,.5,.75,1].map(t=><g key={t}><path d={`M40 ${140-t*110}H370`} stroke="#e6ebef"/><text x="34" y={144-t*110} textAnchor="end">{(max*t).toFixed(1)}</text></g>)}<path d={path(a)} stroke="#2c84c7" strokeWidth="2" fill="none"/><path d={path(b)} stroke="#3b8e67" strokeWidth="2" fill="none"/>{BANDS.map((band,i)=>majorBand(i)?<text key={band} x={40+i/(BANDS.length-1)*320} y="157" textAnchor="middle">{bandLabel(band)}</text>:null)}<text x="60" y="176" fill="#2c84c7">Sabine</text><text x="180" y="176" fill="#3b8e67">Eyring</text><text x="352" y="176">Hz</text></svg>;
}
