import React, {useEffect, useId, useRef, useState} from 'react';
import type {Project} from './domain';
import {Button} from './components';
import {ContextHelp} from './context-help';
import {sectionRange,sectionInitialPosition,sectionLabel,sectionEquation,isDiagonalSection, type SectionAxis, type SectionState} from './section';
import './section-controls.css';

export interface SectionControlsProps {
 project:Project;
 section:SectionState;
 onChange:(section:SectionState)=>void;
 onClose:()=>void;
}
const format=(position:number)=>String(+position.toFixed(6));

/** Presentation controls only: changes flow to viewport state, never project commands. */
export function SectionControls({project,section,onChange,onClose}:SectionControlsProps) {
 const range=sectionRange(project,section.axis),[draft,setDraft]=useState(format(section.position)),[error,setError]=useState('');
 const cancelled=useRef(false),description=useId();
 useEffect(()=>{setDraft(format(section.position));setError('')},[section.position,section.axis]);
 const commit=()=>{
  if(cancelled.current){cancelled.current=false;return;}
  const position=Number(draft);
  if(!draft.trim()||!Number.isFinite(position)||position<range.min||position>range.max){
   setError(`Enter a position from ${format(range.min)} to ${format(range.max)} m.`);setDraft(format(section.position));return;
  }
  setError('');if(position!==section.position)onChange({...section,position});
 };
 return <div className="section-controls" role="group" aria-label="Section view controls" data-enabled={section.enabled}>
  <div className="section-primary-controls">
   <label className="field section-axis-field"><span>Plane</span><select aria-label="Section plane" value={section.axis} onChange={event=>{
    const axis=event.target.value as SectionAxis;setError('');onChange({...section,axis,position:sectionInitialPosition(project,axis)});
   }}>{(['x','y','z','xy','xny','xz','xnz','yz','ynz'] as const).map(axis=><option key={axis} value={axis}>{sectionLabel(axis)}</option>)}</select></label>
   <label className="field section-position-field"><span className="position-word">{isDiagonalSection(section.axis)?'Offset':'Position'}</span><span className="section-direction" aria-hidden="true">{section.keep==='below'?'≤':'≥'}</span><input aria-describedby={description} type="number" aria-label="Section position" min={range.min} max={range.max} step="any" value={draft} onChange={event=>{setDraft(event.target.value);setError('')}} onBlur={commit} onKeyDown={event=>{
    event.stopPropagation();
    if(event.key==='Enter'){event.preventDefault();event.currentTarget.blur();}
    if(event.key==='Escape'){event.preventDefault();cancelled.current=true;setDraft(format(section.position));setError('');event.currentTarget.blur();}
   }}/><span>m</span></label>
  <input className="section-position-slider" type="range" aria-label="Section position slider" min={range.min} max={range.max} step={Math.max(.001,(range.max-range.min)/1000)} value={section.position} onChange={event=>onChange({...section,position:event.target.valueAsNumber})}/>
  </div>
  <div className="section-actions">
   <div className="section-side"><span id={description} className="section-readout">Keep {sectionEquation(section)}</span><Button type="button" title="Keep the opposite side of the section" onClick={()=>onChange({...section,keep:section.keep==='below'?'above':'below'})}>Flip side</Button></div>
   <label className="section-plane"><input type="checkbox" aria-label="Show section plane" checked={section.showPlane} onChange={event=>onChange({...section,showPlane:event.target.checked})}/>Show plane</label>
   <Button type="button" className="section-power" aria-label={section.enabled?'Show whole model':'Turn section on'} title={section.enabled?'Turn section off and show the whole model':'Turn section on'} onClick={()=>onChange({...section,enabled:!section.enabled})}>{section.enabled?'Off':'On'}</Button>
   <ContextHelp label="Section view"><p>Choose a plane and position, then flip the side to keep. The ≤ or ≥ shows the retained half.</p><p>For a diagonal choice, zero offset is the equality shown in the selector, in world coordinates. Offset is signed perpendicular distance in metres; moving it keeps the plane parallel.</p><p>Off shows the whole model; On restores the section. Close hides the toolbar and keeps an active section available through its badge.</p><p>These controls affect the view. Geometry, materials and calculations stay intact; no cap surface is created.</p></ContextHelp>
   <Button type="button" icon="close" title="Close section controls" onClick={onClose}/>
  </div>
  {error&&<p className="section-error" role="alert">{error}</p>}
 </div>;
}
