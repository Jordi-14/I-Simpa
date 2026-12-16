import React,{useEffect,useMemo,useRef,useState} from 'react';
import {SceneEngine,type SceneOptions} from './scene';
import {NavigationCube} from './navigation-cube';
import {type Project,type Vec3} from './domain';
import {analyseGeometry} from './geometry';
export function CadPreview({before,after,selection,locate,onSelect}:{before:Project;after:Project;selection:string;locate:number;onSelect:(id:string)=>void}){
 const host=useRef<HTMLDivElement>(null),engine=useRef<SceneEngine|null>(null),[ready,setReady]=useState<SceneEngine|null>(null),[which,setWhich]=useState<'before'|'after'>('after'),[error,setError]=useState('');
 const callbacks=useRef(onSelect);callbacks.current=onSelect;
 useEffect(()=>{if(!host.current)return;try{const scene=new SceneEngine(host.current,{select:ids=>callbacks.current(ids[0]||''),context:()=>{},hover:()=>{},measure:()=>{},error:setError,transform:()=>{}},'iso');engine.current=scene;setReady(scene);return()=>{scene.dispose();engine.current=null}}catch(e){setError(e instanceof Error?e.message:String(e))}},[]);
 const project=which==='after'?after:before;
 const options=useMemo<SceneOptions>(()=>({profile:'cad',filter:'surface',tool:'select',style:'xray',grid:true,snap:false,dark:false,showAim:false,colorBy:'group',selectionCycling:false,reviewIds:[],issueEdges:analyseGeometry(project).openEdges}),[project]);
 useEffect(()=>{engine.current?.sync(project,selection?[selection]:[],options)},[project,selection,options]);
 useEffect(()=>{if(locate&&selection)engine.current?.fit([selection])},[locate]);
 useEffect(()=>{if(ready)ready.fit()},[ready]);
 return <div className="cad-preview"><div className="cad-preview-toolbar"><div role="group" aria-label="CAD preview version"><button aria-pressed={which==='before'} onClick={()=>setWhich('before')}>Current geometry</button><button aria-pressed={which==='after'} onClick={()=>setWhich('after')}>Proposed geometry</button></div><button onClick={()=>engine.current?.fit()}>Fit all</button></div><div className="cad-preview-scene"><div ref={host} className="webgl-host"/>{ready&&<NavigationCube engine={ready}/>}<span className="cad-preview-caption">{which==='after'?'Proposed · green new / amber changed / blue retained':'Current project · original geometry'}<br/>Two fingers: pan · Pinch: zoom · Right-drag: orbit</span>{error&&<p role="alert">{error}</p>}</div></div>;
}
