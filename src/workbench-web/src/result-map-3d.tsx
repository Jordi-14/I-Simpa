import React from 'react';
import type {Run} from './domain';
import {bandLabel,clone} from './domain';
import type {Query} from './analysis';
import {resultFrequencyLabel,queryBands,filteredSamples,metricLabel,metricUnit,resultValue,resultSupportsMetric} from './analysis';
import {displayMappingCells,resultColor} from './result-mapping';
import {SceneEngine,SceneOptions} from './scene';
import {NavigationCube} from './navigation-cube';
import {Button} from './components';
export function ResultMap3D({run,query,onReceiver}:{run:Run;query:Query;onReceiver:(id:string)=>void}) {
 const host=React.useRef<HTMLDivElement>(null),[engine,setEngine]=React.useState<SceneEngine|null>(null),[error,setError]=React.useState(''),[roomContext,setRoomContext]=React.useState(true);
 const pick=React.useRef(onReceiver);pick.current=onReceiver;
 const down=React.useRef<{x:number;y:number;navigation:boolean}|null>(null),space=React.useRef(false);
 const samples=React.useMemo(()=>filteredSamples(run,query),[run,query.domain,query.area,query.mappingGroups,query.mappingId]);
 const cells=React.useMemo(()=>displayMappingCells(run,samples),[run,samples]);
 const contextProject=React.useMemo(()=>{const project=clone(run.project);for(const entity of project.entities){entity.visible=entity.enabled&&(entity.kind==='surface'?roomContext:entity.kind==='source'&&(!project.settings.request||project.settings.request.sources.includes(entity.id)));}return project},[run.project,roomContext]);
 React.useEffect(()=>{
  let scene:SceneEngine;try{scene=new SceneEngine(host.current!,{select:()=>{},hover:()=>{},context:()=>{},transform:()=>{},measure:()=>{},error:setError},'iso','results');scene.orient([1,-1,.8]);setEngine(scene);if(import.meta.env.DEV)(window as unknown as {__resultScene:SceneEngine}).__resultScene=scene;}
  catch{setError('3D results could not start. Try enabling WebGL.');return;}
  const canvas=scene.renderer.domElement;canvas.setAttribute('aria-label','Read-only 3D mapping. Right-drag to orbit; two-finger movement to pan; pinch to zoom; Space-drag also pans; click a cell to inspect.');
  const keyDown=(event:KeyboardEvent)=>{if(event.code==='Space')space.current=true},keyUp=(event:KeyboardEvent)=>{if(event.code==='Space')space.current=false},blur=()=>{space.current=false;down.current=null};
  canvas.addEventListener('keydown',keyDown);window.addEventListener('keyup',keyUp);window.addEventListener('blur',blur);
  return()=>{canvas.removeEventListener('keydown',keyDown);window.removeEventListener('keyup',keyUp);window.removeEventListener('blur',blur);scene.dispose();if(import.meta.env.DEV)delete (window as unknown as {__resultScene?:SceneEngine}).__resultScene;};
 },[]);
 React.useEffect(()=>{if(!engine)return;const options:SceneOptions={profile:'cad',filter:'mapping',tool:'select',style:'wire',grid:false,snap:false,dark:false,showAim:false,colorBy:'material',issueEdges:[],reviewIds:[],selectionCycling:false};engine.sync(contextProject,[],options);},[engine,contextProject]);
 React.useEffect(()=>{if(!engine)return;engine.setResultCells(queryBands(query).every(b=>resultSupportsMetric(run,query.metric,b))?cells.map(cell=>({id:cell.sample.id,pieces:cell.pieces,color:resultColor(resultValue(cell.sample,query),query.min,query.max)})):[],query.receiverId)},[engine,cells,run,query.metric,query.band,query.min,query.max,query.receiverId,query.frequencySelection,query.frequencyBands]);
 React.useEffect(()=>{if(engine)engine.fitResultCells()},[engine,cells]);
 return <div className="heatmap result-map-3d">
  <div ref={host} className="result-webgl-host" onPointerCancel={()=>{down.current=null}} onPointerDownCapture={event=>{if(event.button===0)down.current={x:event.clientX,y:event.clientY,navigation:event.altKey||space.current};}} onPointerMoveCapture={event=>{if(down.current&&Math.hypot(event.clientX-down.current.x,event.clientY-down.current.y)>5)down.current.navigation=true}} onPointerUpCapture={event=>{const start=down.current;down.current=null;if(start&&!start.navigation&&event.button===0){const id=engine?.pickResultCell(event.clientX,event.clientY);if(id)pick.current(id)}}}/>
  <div className="result-3d-actions"><label><input type="checkbox" checked={roomContext} onChange={event=>setRoomContext(event.target.checked)}/>Room context</label><Button icon="fit" title="Fit mapping results" onClick={()=>engine?.fitResultCells()}/></div>
  {engine&&<NavigationCube engine={engine}/>}
  <div className="map-overlay-label"><span>{metricLabel(query.metric)} · {resultFrequencyLabel(query)} · {samples.length} calculated cells</span></div>
  <div className="color-legend"><section>{metricUnit(query.metric)}</section><div className="legend-gradient"/><div><span>{query.min}</span><span>{query.max}</span></div></div>
  {error&&<div className="result-3d-error" role="alert">{error}</div>}
 </div>;
}
