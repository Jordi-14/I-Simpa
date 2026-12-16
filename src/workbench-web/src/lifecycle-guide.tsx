import React,{useCallback,useEffect,useLayoutEffect,useRef,useState} from 'react';
import {useLifecycle} from './project-context';
import {Icon,useDocument} from './components';
const steps=[
 {title:'Save the baseline',text:'Use File → Save project file. The portable file includes inputs, scenarios, captured runs and original CAD.',action:'save',button:'Save project file'},
 {title:'Capture a baseline run',text:'In Calculate, select Direct sound level and Total sound level, then Run demo. Inspect the completed results. The run captures these baseline inputs.',action:'calculate',button:'Open Calculate'},
 {title:'Create an alternative',text:'Use File → Scenarios and copy the current scenario as “Roof treatment”. The baseline and its run stay intact.',action:'scenarios',button:'Open Scenarios'},
 {title:'Change the roof material',text:'Select the roof treatment faces, choose ROCKWOOL 3 in Assigned material, and Assign to selection. Geometry protection stays on.',action:'select-roof-demo',button:'Select roof faces'},
 {title:'Review the revised CAD',text:'Use File → Update geometry, then Use included revised DXF. A reflector moves and one is added. Confirm the changed face. Give the new face a material and choose Two-sided panel, then Apply.',action:'update-geometry',button:'Update geometry'},
 {title:'Try Undo and Redo',text:'Undo restores the preceding geometry and assignments together. Redo restores the accepted update. Old captured runs keep their original room. The original CAD revisions are retained.',action:'model',button:'Return to Model'},
 {title:'Capture the alternative',text:'Run the same outputs for the treatment scenario. In Results, compare its captured run with the baseline. These solver values are synthetic; this demo checks the workflow.',action:'calculate',button:'Open Calculate'},
 {title:'Save and reopen the complete study',text:'Save the project file again. Use File → Open project file and choose it. Review the scenario/run/asset counts, then Open project. Your full study should return.',action:'save',button:'Save complete project'},
 {title:'Inspect recovery',text:'Use File → Recovery. Earlier revisions can be recovered as separate projects, preserving the current version. File → Original imports downloads the exact CAD/native files.',action:'recovery',button:'Open Recovery'},
];
export function LifecycleGuide(){
 const lifecycle=useLifecycle(),snapshot=useDocument(),[step,setStep]=useState(0),[collapsed,setCollapsed]=useState(false),[seenUndo,setSeenUndo]=useState(false),[recoveryVisited,setRecoveryVisited]=useState(false),[demoId,setDemoId]=useState(snapshot.study.id);
 const panel=useRef<HTMLElement>(null),positionRef=useRef<{x:number;y:number}|null>(null),drag=useRef<{id:number;x:number;y:number;left:number;top:number}|null>(null);
 const [position,setPosition]=useState<{x:number;y:number}|null>(null),[dragging,setDragging]=useState(false);
 const place=useCallback((x:number,y:number)=>{
  const node=panel.current,view=node?.ownerDocument.defaultView;if(!node||!view)return;
  const rect=node.getBoundingClientRect(),next={x:Math.max(8,Math.min(view.innerWidth-rect.width-8,x)),y:Math.max(8,Math.min(view.innerHeight-rect.height-8,y))};
  if(positionRef.current?.x===next.x&&positionRef.current?.y===next.y)return;
  positionRef.current=next;setPosition(next);
 },[]);
 const resetPosition=useCallback(()=>{
  const node=panel.current,view=node?.ownerDocument.defaultView;if(!node||!view)return;
  place(view.innerWidth>1000?245:20,view.innerHeight-node.getBoundingClientRect().height-(view.innerWidth>1000?70:48));
 },[place]);
 useLayoutEffect(()=>{
  const node=panel.current,view=node?.ownerDocument.defaultView;if(!lifecycle.guide||!node||!view)return;
  const constrain=()=>{const current=positionRef.current;if(current)place(current.x,current.y);else resetPosition()};
  constrain();const observer=new ResizeObserver(constrain);observer.observe(node);view.addEventListener('resize',constrain);
  return()=>{observer.disconnect();view.removeEventListener('resize',constrain);drag.current=null};
 },[lifecycle.guide,place,resetPosition]);
 const startDrag=(event:React.PointerEvent<HTMLDivElement>)=>{
  if(event.button!==0)return;
  event.preventDefault();event.currentTarget.focus({preventScroll:true});
  const rect=panel.current!.getBoundingClientRect();drag.current={id:event.pointerId,x:event.clientX,y:event.clientY,left:rect.left,top:rect.top};
  event.currentTarget.setPointerCapture(event.pointerId);setDragging(true);
 };
 const move=(event:React.PointerEvent<HTMLDivElement>)=>{const start=drag.current;if(start&&event.pointerId===start.id)place(start.left+event.clientX-start.x,start.top+event.clientY-start.y)};
 const stopDrag=(event:React.PointerEvent<HTMLDivElement>)=>{if(drag.current?.id!==event.pointerId)return;drag.current=null;setDragging(false);if(event.currentTarget.hasPointerCapture(event.pointerId))event.currentTarget.releasePointerCapture(event.pointerId)};
 const moveWithKeys=(event:React.KeyboardEvent<HTMLDivElement>)=>{
  const directions:Record<string,[number,number]>={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  if(event.key!=='Home'&&!directions[event.key])return;
  event.preventDefault();event.stopPropagation();
  if(event.key==='Home'){resetPosition();return;}
  const rect=panel.current!.getBoundingClientRect(),delta=event.shiftKey?40:10,axis=directions[event.key];place(rect.left+axis[0]*delta,rect.top+axis[1]*delta);
 };
 useEffect(()=>{if(lifecycle.guide){setStep(0);setCollapsed(false);setSeenUndo(false);setRecoveryVisited(false);setDemoId(snapshot.study.id)}},[lifecycle.guide]);
 useEffect(()=>{if(lifecycle.guide&&lifecycle.manager==='recovery')setRecoveryVisited(true)},[lifecycle.guide,lifecycle.manager]);
 useEffect(()=>{if(step===5&&snapshot.redoLabel.includes('Update geometry'))setSeenUndo(true)},[snapshot.redoLabel,step]);
 if(!lifecycle.guide)return null;const current=steps[step],study=snapshot.study,project=snapshot.project;
 const roof=project.sets.find(s=>s.id==='ceiling-treatment')?.ids||[],validProject=study.id===demoId||study.origin?.projectId===demoId;
 const facts=[lifecycle.exportedRevision>0,study.runs.some(r=>['direct','total'].every(output=>r.project.settings.request?.outputs.includes(output))),study.scenarios.length>1,roof.length>0&&roof.every(id=>project.entities.find(e=>e.id===id)?.material==='panel'),!!project.geometryUpdates?.some(r=>r.summary.new>0&&r.summary.changed>0),seenUndo&&!!project.geometryUpdates?.length,new Set(study.runs.map(r=>r.project.scenarioId)).size>=2,lifecycle.lastOpenedFile?.projectId===study.id&&lifecycle.lastOpenedFile.scenarios>=2&&lifecycle.lastOpenedFile.runs>=2,recoveryVisited];
 return <aside ref={panel} className={'lifecycle-guide '+(collapsed?'collapsed':'')} aria-label="Project lifecycle demo" style={position?{left:position.x,top:position.y,bottom:'auto'}:undefined}>
 <header><div className="guide-drag-handle" role="group" tabIndex={0} aria-label="Move lifecycle guide" title="Drag to move · arrow keys move · Shift moves faster · Home resets position" data-dragging={dragging||undefined} onPointerDown={startDrag} onPointerMove={move} onPointerUp={stopDrag} onPointerCancel={stopDrag} onLostPointerCapture={()=>{drag.current=null;setDragging(false)}} onKeyDown={moveWithKeys}><Icon name="move" size={14}/><strong>Lifecycle demo · {step+1} / {steps.length}</strong></div><div className="guide-window-actions"><button type="button" aria-label={collapsed?'Expand lifecycle guide':'Minimize lifecycle guide'} aria-expanded={!collapsed} onClick={()=>setCollapsed(v=>!v)}><Icon name="down" size={15}/></button><button type="button" aria-label="Close lifecycle guide" onClick={()=>lifecycle.setGuide(false)}><Icon name="close" size={15}/></button></div></header>
 {!collapsed&&(validProject?<><h3>{current.title}</h3><p>{current.text}</p><button type="button" className="guide-action" onClick={()=>lifecycle.action?.(current.action)}>{current.button}</button><div className="guide-live-state">{facts[step]?'✓ Step observed in this project':'Follow the action above, then continue when ready.'}</div><footer><button disabled={step===0} onClick={()=>setStep(v=>v-1)}>Previous</button><button className="primary" onClick={()=>step===steps.length-1?lifecycle.setGuide(false):setStep(v=>v+1)}>{step===steps.length-1?'Finish demo':'Next step'}</button></footer></>:<><h3>Another project is open</h3><p>Return to the lifecycle example through Recent projects to continue this guide.</p><button type="button" className="guide-action" onClick={()=>lifecycle.setManager('recent')}>Open Recent projects</button></>)}</aside>;
}
