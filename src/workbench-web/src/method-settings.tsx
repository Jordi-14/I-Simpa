import {NativeTransportOptions,NativeClassicalOptions} from './native-settings';
import React from 'react';
import {Button,Field} from './components';
import type {Project} from './domain';
import {doc} from './domain';
import {CalculationGroup,ParameterValue,calculationRequest,methodDefaults,outputById} from './calculation-plan';
import {ContextHelp} from './context-help';
export const methodElementId=(id:string)=>'method-configuration-'+id;
export function scrollToMethod(id:string) {
 const target=document.getElementById(methodElementId(id));if(target)target.style.scrollMarginTop=((target.closest('.calculate-sheet')?.querySelector('.calculation-sections') as HTMLElement)?.offsetHeight||54)+12+'px';target?.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});target?.focus({preventScroll:true});
}
export function MethodSettings({project,group,onError}:{project:Project;group:CalculationGroup;onError:(message:string)=>void}) {
 const {configuration:config,method}=group,settings=config.settings;
 const commit=(patch:Record<string,ParameterValue>)=>doc.commit('Edit '+(method?.name||'method')+' settings',p=>{const request=calculationRequest(p);request.configurations[group.id].settings={...request.configurations[group.id].settings,...patch};p.settings.request=request;});
 const numeric=(key:string,label:string,unit='')=><Field key={key} label={label} unit={unit} value={Number(settings[key]??0)} onError={onError} onCommit={text=>{const value=Number(text),rule=method?.parameters[key];if(!rule||!Number.isFinite(value)||rule.integer&&!Number.isInteger(value)||rule.min!==undefined&&value<rule.min||rule.max!==undefined&&value>rule.max)throw Error(`${label}: enter ${rule?.integer?'an integer':'a number'} between ${rule?.min} and ${rule?.max}.`);commit({[key]:value})}}/>;
 return <article className="method-configuration" id={methodElementId(group.id)} tabIndex={-1} data-method={config.method} data-configuration={group.id}>
  <header><h3>{config.label||method?.name||'Unknown approach: '+config.method}</h3><ContextHelp label={method?.name||'Calculation method'}><p>{method?.description||'This approach is not recognized by this build. Choose another method beside the output.'}</p><p>Settings are captured with the run. Shared outputs use one configuration.</p></ContextHelp><Button onClick={()=>{if(!method)return;doc.commit('Restore method defaults',p=>{const request=calculationRequest(p);request.configurations[group.id].settings=methodDefaults(config.method,p,true);p.settings.request=request})}} disabled={!method}>Restore defaults</Button></header>
  <p className="method-used-by"><strong>Used by</strong> {group.outputs.map(id=>outputById(id)?.name||id).join(' · ')}</p>
  {['direct-field','coherent-direct'].includes(config.method)&&<label className="method-checkbox"><input type="checkbox" aria-label={'Account for obstructions · '+group.id} checked={settings.shadowing===true} onChange={event=>commit({shadowing:event.target.checked})}/>Account for geometric obstructions</label>}
  {config.method==='spps-energy'&&<NativeTransportOptions project={project} id={group.id}/>}
  {config.method==='spps-energy'&&<div className="two-fields">{numeric('particles','Particles per source / band')}{numeric('duration','Response duration','s')}</div>}
  {config.method==='statistical-room'&&!group.outputs.every(output=>output==='direct')&&<label className="field"><span>Reverberant-field model</span><select aria-label={'Reverberant-field model · '+group.id} value={String(settings.reverberation)} onChange={event=>commit({reverberation:event.target.value})}><option value="eyring">Eyring</option><option value="sabine">Sabine</option></select></label>}
  {config.method==='statistical-room'&&<NativeClassicalOptions project={project} id={group.id}/>}
  {config.method==='coherent-early'&&<div className="two-fields">{numeric('reflectionOrder','Maximum reflection order')}{numeric('duration','Early-response duration','s')}</div>}
  {config.method==='wave'&&<div className="two-fields">{numeric('upperFrequency','Upper frequency','Hz')}{numeric('meshSize','Target mesh size','m')}</div>}
  {!method?.demo&&<p className="method-execution-note unavailable">{method?.unavailable||'Execution is unavailable for this approach.'}</p>}
 </article>;
}
