import {frequencyCapability,configurationBands,availableBandUnion} from './frequency-capabilities';
import {mappingCellCount} from './mapping';
import React from 'react';
import {Project,doc,BANDS,bandLabel,issues} from './domain';
import {Button,Field} from './components';
export {outputs,requestProblems,calculationRequest} from './calculation-plan';
import {outputs,requestProblems,calculationRequest,calculationMethods,calculationGroups,methodById,methodDefaults,configurationId,outputConfiguration,outputAvailability,selectedApproachName,toggleRequestedOutput,chooseApproach,needsBandedFrequencies,ParameterValue} from './calculation-plan';
import {MethodSettings,scrollToMethod} from './method-settings';
import {ContextHelp} from './context-help';

export type CalculationSection = 'outputs' | 'scope' | 'method' | 'settings' | 'review';
export interface CalculationFocus { section: CalculationSection; outputId?: string; configurationId?:string }
const sections: {id: CalculationSection; label: string}[] = [
 {id:'outputs',label:'Outputs'}, {id:'scope',label:'Sources & receivers'},
 {id:'method',label:'Method settings'}, {id:'settings',label:'Frequencies'}, {id:'review',label:'Review & run'},
];
export function scrollToCalculationSection(section: CalculationSection) {
 const target=document.getElementById('calculate-'+section);
 if(target)target.style.scrollMarginTop=((target.closest('.calculate-sheet')?.querySelector('.calculation-sections') as HTMLElement)?.offsetHeight||54)+12+'px';
 target?.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
 target?.focus({preventScroll:true});
}
function selectedObjects(project: Project) {
 const request=calculationRequest(project);
 return project.entities.filter(e=>e.enabled&&(e.kind==='source'?request.sources.includes(e.id):request.receivers.includes(e.id)));
}
function methodDescription(project:Project) {const groups=calculationGroups(project);return {name:groups.length?groups.length+' calculation '+(groups.length===1?'group':'groups'):'Choose outputs first',text:groups.length?'Shared outputs use one configuration. Each active group is configured once and retained with the run.':'Select an output to choose its calculation approach.'};}
function approachReason(project:Project,output:string) {
 const request=calculationRequest(project),selection=request.approaches[output],group=calculationGroups(project).find(group=>group.id===selection?.configurationId);
 if(selection?.origin==='legacy')return 'Preserved from the saved study.';
 if(selection?.origin==='explicit')return 'Your choice is kept when other outputs are added.';
 if(group&&group.outputs.length>1)return 'Preselected to share a compatible calculation with '+group.outputs.filter(id=>id!==output).map(id=>outputs.find(o=>o.id===id)?.name||id).join(', ')+'.';
 return outputConfiguration(project,output)?.method==='direct-field'?'Default for direct sound without a full room-energy run.':'Preselected from the compatible approaches; this choice stays when other outputs are removed.';
}

export function CalculateWorkspace({project,onRun,onLocate,onError,focus,onFocus,onExplain,running}:{
 project:Project;onRun:()=>void;onLocate:(ids:string[])=>void;onError:(s:string)=>void;
 focus:CalculationFocus;onFocus:(focus:CalculationFocus)=>void;onExplain?:(focus:CalculationFocus)=>void;running:boolean;
}) {
 const request=calculationRequest(project),[scopeSearch,setScopeSearch]=React.useState('');
 const patch=(value:Partial<typeof request>)=>doc.commit('Edit calculation request',p=>{p.settings.request={...calculationRequest(p),...value}});
 const settings=(value:Partial<Project['settings']>)=>doc.commit('Edit calculation settings',p=>Object.assign(p.settings,value));
 const problems=requestProblems(project),checks=issues(project),blocked=checks.some(c=>c.level==='error')||problems.length>0;
 const toggle=(key:'outputs'|'sources'|'receivers',id:string)=>{if(key==='outputs')doc.commit('Change requested outputs',p=>{p.settings.request=toggleRequestedOutput(p,id)});else patch({[key]:request[key].includes(id)?request[key].filter(v=>v!==id):[...request[key],id]})};
 const entities=(kind:string)=>project.entities.filter(e=>e.kind===kind&&e.enabled);
 const groups=calculationGroups(project);
 const method=methodDescription(project);
 const inspect=(section:CalculationSection,outputId?:string)=>onFocus({section,outputId});
 const showMethod=(id:string)=>{onFocus({section:'method',configurationId:id});scrollToMethod(id)};
 const selectApproach=(output:string,id:string)=>{try{doc.commit('Choose calculation approach',p=>{p.settings.request=chooseApproach(p,output,id)})}catch(e){onError((e as Error).message)}};
 return <div className="calculate-sheet">
  <nav className="calculation-sections" aria-label="Calculation sections">{sections.map(section=><button key={section.id} aria-current={focus.section===section.id?'location':undefined} onClick={()=>{inspect(section.id);scrollToCalculationSection(section.id)}}>{section.label}</button>)}</nav>
  <div className="calculation-main">
   <section id="calculate-outputs" className="calculation-section" tabIndex={-1} aria-labelledby="calculate-outputs-title">
    <div className="section-heading"><h2 id="calculate-outputs-title">Outputs</h2><ContextHelp label="Choosing outputs"><p>Select the quantities to calculate. Each selected output shows its method; Settings opens the shared controls.</p><p>Details explains a quantity in the calculation panel. Planned methods remain selectable for inspection but cannot run in this build.</p><p>The demo solver generates synthetic results. It does not execute native acoustic methods.</p></ContextHelp></div>
    {[...new Set(outputs.map(o=>o.family))].map(family=><div className="output-family" key={family}><h3>{family}</h3><div className="output-choices">{outputs.filter(o=>o.family===family).map(output=><div key={output.id} className={'output-choice '+(request.outputs.includes(output.id)?'selected':'')}>
     <label title={output.detail}><input type="checkbox" aria-label={output.name} checked={request.outputs.includes(output.id)} onFocus={()=>inspect('outputs',output.id)} onChange={()=>{toggle('outputs',output.id);inspect('outputs',output.id)}}/><span><strong>{output.name}</strong>{!output.demo&&<small className="output-availability planned">Planned</small>}</span></label>
     <div className="output-choice-meta"><button className="output-info" aria-label={'Explain '+output.name} onClick={()=>onExplain?onExplain({section:'outputs',outputId:output.id}):inspect('outputs',output.id)}>Details</button></div>
     {request.outputs.includes(output.id)&&(()=>{
      const config=outputConfiguration(project,output.id),compatible=calculationMethods.filter(method=>method.outputs.includes(output.id)),reason=outputAvailability(project,output.id);
      const choices=compatible.flatMap(method=>{const existing=Object.values(request.configurations).filter(config=>config.method===method.id);return existing.length?existing.map(config=>({value:config.id,label:(config.label||method.name)+(existing.length>1?' · '+config.id:'')+(method.demo?'':' · planned')})):[{value:method.id,label:method.name+(method.demo?'':' · planned')}]});
      const shared=groups.find(group=>group.id!==config?.id&&group.method?.demo&&group.method.outputs.includes(output.id));
      return <div className="output-approach" data-output-approach={output.id}>
       <label className="field" title={approachReason(project,output.id)}><span className="approach-label">Method</span>{choices.length>1||!config||!methodById(config.method)?<select aria-label={'Calculation approach · '+output.name} value={request.approaches[output.id]?.configurationId||''} onFocus={()=>inspect('outputs',output.id)} onChange={event=>selectApproach(output.id,event.target.value)}>{!choices.some(choice=>choice.value===request.approaches[output.id]?.configurationId)&&<option value={request.approaches[output.id]?.configurationId||''}>{config?'Unavailable approach: '+config.method:'Choose an approach'}</option>}{choices.map(choice=><option value={choice.value} key={choice.value}>{choice.label}</option>)}</select>:<strong className="single-approach">{selectedApproachName(project,output.id)}</strong>}</label>
       {reason&&<p className="approach-unavailable">{reason}</p>}
       <div className="output-approach-actions">{config&&<button onClick={()=>showMethod(config.id)} aria-label={'Settings for '+output.name}>Settings</button>}{shared&&<button onClick={()=>selectApproach(output.id,shared.id)}>Use shared {shared.configuration.method==='spps-energy'?'SPPS calculation':'calculation'}</button>}</div>
       {output.id==='sti'&&<fieldset className="metric-derivation"><legend>STI derivation</legend><p>IEC 60268-16:2020 · speech and room noise inputs belong to Model. The metric service is not connected.</p>{(['noiseMasking','signalMasking'] as const).map(key=><label key={key}><input type="checkbox" aria-label={key==='noiseMasking'?'STI noise masking':'STI signal masking'} checked={request.metricSettings?.sti?.[key]??true} onChange={event=>patch({metricSettings:{...request.metricSettings,sti:{standard:'IEC 60268-16:2020',noiseMasking:request.metricSettings?.sti?.noiseMasking??true,signalMasking:request.metricSettings?.sti?.signalMasking??true,[key]:event.target.checked}}})}/>{key==='noiseMasking'?'Noise masking':'Signal masking'}</label>)}<p>Both masking effects form the standard evaluation; turning them off is diagnostic.</p></fieldset>}
      </div>;
     })()}
    </div>)}</div></div>)}
   </section>
   <section id="calculate-scope" className="calculation-section" tabIndex={-1} aria-labelledby="calculate-scope-title">
    <div className="section-heading"><h2 id="calculate-scope-title">Sources & receivers</h2><ContextHelp label="Calculation scope"><p>Include the enabled sources and receivers to use for this request. This does not change their Model settings or the room enclosure.</p><p>Point receivers record individual responses and echograms. Mapping surfaces use their existing sampling grids.</p></ContextHelp></div>
    <label className="scope-search"><input type="search" aria-label="Find calculation objects" placeholder="Find a source, receiver or group…" value={scopeSearch} onFocus={()=>inspect('scope')} onChange={e=>setScopeSearch(e.target.value)}/></label>
    <div className="scope-columns">{[['source','Sources','sources'],['receiver','Point receivers','receivers'],['mapping','Mapping surfaces','receivers']].map(([kind,label,key])=>{
     const all=entities(kind),field=key as 'sources'|'receivers',filtered=all.filter(e=>(e.name+' '+e.layer).toLowerCase().includes(scopeSearch.toLowerCase()));
     return <details key={kind} open={scopeSearch?true:undefined} onToggle={event=>{if(event.currentTarget.open)inspect('scope')}}><summary>{label}<span>{all.filter(e=>request[field].includes(e.id)).length} / {all.length}</span></summary>
      <div className="scope-actions"><button onClick={()=>patch({[key]:[...new Set([...request[field],...filtered.map(e=>e.id)])]})}>{scopeSearch?'Include matches':'Include all'}</button><button onClick={()=>patch({[key]:request[field].filter(id=>!filtered.some(e=>e.id===id))})}>{scopeSearch?'Exclude matches':'Exclude all'}</button></div>
      {filtered.map(e=><label className="scope-object" key={e.id}><input type="checkbox" checked={request[field].includes(e.id)} onChange={()=>toggle(field,e.id)}/><span>{e.name}<small>{e.layer}</small></span></label>)}
      {!filtered.length&&<p>{all.length?'No matching objects.':'No enabled objects. Add them in Model.'}</p>}
     </details>;
    })}</div>
   </section>
   <section id="calculate-method" className="calculation-section" tabIndex={-1} aria-labelledby="calculate-method-title" onFocusCapture={()=>inspect('method')}>
    <div className="section-heading"><h2 id="calculate-method-title">Method settings</h2><ContextHelp label="Shared method settings"><p>Outputs with compatible methods can share one calculation. Change the method beside each output; configure each active group here.</p><p>Materials, source definitions, noise and environment come from Model. Sabine/Eyring estimates are in Room Properties.</p></ContextHelp></div>{!groups.length&&<p className="secondary">Select an output first.</p>}
    {groups.map(group=><MethodSettings key={group.id} project={project} group={group} onError={onError}/>)}
   </section>
   <section id="calculate-settings" className="calculation-section" tabIndex={-1} aria-labelledby="calculate-settings-title" onFocusCapture={()=>inspect('settings')}>
    <h2 id="calculate-settings-title">Frequency bands</h2>{(()=>{const available=availableBandUnion(groups.map(g=>frequencyCapability(g.configuration.method)?.bands||[]));const selected=project.settings.bands;const update=(bands:number[])=>doc.commit('Edit shared frequency selection',p=>{const r=calculationRequest(p);r.frequencySelection='shared';p.settings.request=r;p.settings.bands=bands});return <div className="field" data-frequency-selection="shared"><span>⅓-octave bands · Hz · EN base-10 convention</span><div className="scope-actions"><button disabled={!available.length} onClick={()=>update([...available])}>All available bands</button><button onClick={()=>update([])}>Clear</button>{selected.some(b=>!available.includes(b))&&<button onClick={()=>update(selected.filter(b=>available.includes(b)))}>Remove unavailable bands</button>}</div><div className="band-control setup-bands">{[...new Set([...BANDS,...available,...selected])].sort((a,b)=>a-b).map(b=><button key={b} disabled={!available.includes(b)} aria-pressed={selected.includes(b)} className={selected.includes(b)?'active':''} title={!available.includes(b)?selected.includes(b)?'Unsupported selection: click to remove':'Not supported by any active method':groups.filter(g=>frequencyCapability(g.configuration.method)?.bands.includes(b)).map(g=>g.method?.name||g.configuration.method).join(', ')} onClick={()=>update(selected.includes(b)?selected.filter(v=>v!==b):[...selected,b].sort((a,b)=>a-b))}>{bandLabel(b)}{selected.includes(b)&&!available.includes(b)?' · unsupported':''}</button>)}</div><details><summary>Coverage by method</summary>{groups.map(g=><p key={g.id}><strong>{g.method?.name||g.configuration.method}</strong>: {frequencyCapability(g.configuration.method)?configurationBands({...project,settings:{...project.settings,bands:selected,request:{...request,frequencySelection:'shared'}}},g.configuration).map(bandLabel).join(', ')+' Hz':'Frequency capability unavailable until the backend is verified.'}</p>)}</details></div>})()}
    <details><summary>Environment</summary><p>{project.settings.temperature} °C · {project.settings.humidity}% RH · {project.settings.pressure||101300} Pa · from Model</p></details>
   </section>
   <section id="calculate-review" className="calculation-section" tabIndex={-1} aria-labelledby="calculate-review-title" onFocusCapture={()=>inspect('review')}>
    <h2 id="calculate-review-title">Review & run</h2><div className="calculation-work-plan" aria-label="Calculation work plan"><strong>{groups.length} calculation {groups.length===1?'group':'groups'} · {request.outputs.length} requested {request.outputs.length===1?'output':'outputs'}</strong>{groups.map(group=><div key={group.id}><span>{group.configuration.label||group.method?.name||group.configuration.method}</span><small>{group.outputs.map(id=>outputs.find(output=>output.id===id)?.name||id).join(' · ')}</small></div>)}</div>{problems.map(problem=><p className="request-problem" key={problem}>{problem}</p>)}{checks.map(check=><div className={'issue '+check.level} key={check.id}><span>{check.text}</span>{check.ids.length>0&&<Button onClick={()=>onLocate(check.ids)}>Locate in Model</Button>}</div>)}
    <Button className="primary" icon="play" disabled={blocked} onClick={onRun}>{running?'Queue selected outputs · demo':'Run selected outputs · demo'}</Button>
   </section>
  </div>
 </div>;
}

export function CalculationDetails({project,focus,onSection}:{project:Project;focus:CalculationFocus;onSection:(section:CalculationSection)=>void}) {
 const request=calculationRequest(project),chosen=outputs.filter(o=>request.outputs.includes(o.id)),objects=selectedObjects(project);
 const sourceCount=objects.filter(e=>e.kind==='source').length,pointCount=objects.filter(e=>e.kind==='receiver').length,mappings=objects.filter(e=>e.kind==='mapping');
 const focused=outputs.find(o=>o.id===focus.outputId),problems=requestProblems(project),modelErrors=issues(project).filter(issue=>issue.level==='error');
 const method=methodDescription(project),bands=project.settings.bands;
 return <div className="calculation-details">
  <section aria-label="Calculation summary"><h2>Summary</h2>
   {chosen.length?<ul className="requested-outputs">{chosen.map(output=><li key={output.id}><span>{output.name}</span>{outputAvailability(project,output.id)&&<small>Unavailable</small>}</li>)}</ul>:<p className="secondary">No outputs selected.</p>}
   <dl className="calculation-facts"><div><dt>Sources</dt><dd>{sourceCount}</dd></div><div><dt>Point receivers</dt><dd>{pointCount}</dd></div><div><dt>Mapping surfaces</dt><dd>{mappings.length}</dd></div><div><dt>Mapping samples</dt><dd>{mappings.reduce((sum,e)=>sum+mappingCellCount(e),0).toLocaleString()}</dd></div><div><dt>{needsBandedFrequencies(project)?'Frequency bands':'Frequency grid'}</dt><dd>{needsBandedFrequencies(project)?bands.length:'Method-specific'}</dd></div><div><dt>Calculation groups</dt><dd>{calculationGroups(project).length}</dd></div></dl>
   <button className="calculation-text-action" onClick={()=>onSection('scope')}>Edit calculation scope</button>
   <button className={'calculation-readiness '+(problems.length||modelErrors.length?'blocked':'ready')} onClick={()=>onSection('review')}>{problems.length+modelErrors.length?`${problems.length+modelErrors.length} ${problems.length+modelErrors.length===1?'item':'items'} to resolve`:'Ready to run'}</button>
  </section>
  <section className="calculation-context" aria-live="polite" aria-label="Contextual calculation details">
   {focus.section==='outputs'&&focused&&<><h2>{focused.name}</h2><p>{focused.detail}</p><h3>Calculation method</h3><p>{request.outputs.includes(focused.id)?selectedApproachName(project,focused.id):focused.path}</p>{request.outputs.includes(focused.id)&&<>{outputAvailability(project,focused.id)&&<p className="capability-note">{outputAvailability(project,focused.id)}</p>}</>}</>}
   {focus.section==='scope'&&<><h2>Where results are recorded</h2><p>Point receivers record individual responses. Mapping surfaces sample a spatial grid. An echogram needs a point receiver.</p><p>Including or excluding objects here changes only this request. It leaves the complete room enclosure and Model settings intact.</p></>}
   {focus.section==='method'&&<><h2>{method.name}</h2><p>{method.text}</p><ul>{calculationGroups(project).map(group=><li key={group.id}>{group.configuration.label||group.method?.name||group.configuration.method}<small className="requested-approach">Used by {group.outputs.map(id=>outputs.find(output=>output.id===id)?.name||id).join(', ')}</small></li>)}</ul><p>Only compatible configurations share work. Explicit approach choices stay stable when outputs are added.</p></>}
   {focus.section==='settings'&&<><h2>Frequencies</h2><p>{!needsBandedFrequencies(project)?'The selected methods require their own declared frequency grids.':bands.length?`${bandLabel(Math.min(...bands))}–${bandLabel(Math.max(...bands))} Hz · ${bands.length} third-octave bands`:'No frequency bands selected.'}</p><ul>{calculationGroups(project).map(g=><li key={g.id}>{g.method?.name||g.configuration.method}: {frequencyCapability(g.configuration.method)?configurationBands(project,g.configuration).map(bandLabel).join(', ')+' Hz':'Frequency capability unavailable'}</li>)}</ul><p>One shared selection; each method uses its supported selected bands.</p><p>Runtime and memory estimates require backend calibration. This count is not an estimate of execution time.</p></>}
   {focus.section==='review'&&<><h2>{problems.length||modelErrors.length?'Review the request':'Ready to preview'}</h2>{problems.length||modelErrors.length?<ul>{[...problems,...modelErrors.map(issue=>issue.text)].map(message=><li key={message}>{message}</li>)}</ul>:<p>The selected request passes the current browser checks. Native numerical qualification remains separate.</p>}<button className="calculation-text-action" onClick={()=>onSection('review')}>Go to review & run</button></>}
  </section>
 </div>;
}

export function CalculationProjectReference({project,onLocate}:{project:Project;onLocate:(ids:string[])=>void}) {
 const [search,setSearch]=React.useState('');
 const kinds=[['surface','Surfaces'],['source','Sources'],['receiver','Point receivers'],['mapping','Mapping surfaces'],['volume','Volumes']];
 return <div className="calculation-project-reference">
  <label className="scope-search"><input type="search" aria-label="Find reference objects" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Find an object or group…"/></label>
  {kinds.map(([kind,label])=>{const objects=project.entities.filter(e=>e.kind===kind&&(e.name+' '+e.layer).toLowerCase().includes(search.toLowerCase()));return <details key={kind} open={search?true:undefined}><summary>{label}<span>{objects.length}</span></summary>{objects.map(entity=><button className="reference-object" key={entity.id} aria-label={'Locate '+entity.name+' in Model'} onClick={()=>onLocate([entity.id])}><strong>{entity.name}</strong><small>{entity.layer}{!entity.enabled?' · disabled':''}</small></button>)}{!objects.length&&<p>No matching objects.</p>}</details>})}
 </div>;
}
