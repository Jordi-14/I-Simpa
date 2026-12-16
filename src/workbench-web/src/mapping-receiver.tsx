import {ContextHelp} from './context-help';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Vector3 } from 'three';
import { Button, useDocument } from './components';
import { Entity, Vec3, doc, parseNumber } from './domain';
import { MappingPolygon, Point2, MAX_MAPPING_SAMPLES, analyseMappingPolygon, completePlanarQuad, regenerateMapping } from './mapping';

type Rows=string[][];
interface Picture {frame:MappingPolygon;left:number;bottom:number;scale:number}
const WIDTH=360,HEIGHT=260,labels=['A','B','C','D'];
const initial:Rows=[['-2','6','1.8'],['2','6','1.8'],['2','10','1.8']];
const coordinates=(p:Vec3)=>p.map(v=>String(+v.toFixed(6)));
const projectPoint=(point:Vec3,frame:MappingPolygon):Point2=>{const d=new Vector3(...point).sub(new Vector3(...frame.origin));return [d.dot(new Vector3(...frame.u)),d.dot(new Vector3(...frame.v))];};
const worldPoint=(point:Point2,frame:MappingPolygon):Vec3=>new Vector3(...frame.origin).addScaledVector(new Vector3(...frame.u),point[0]).addScaledVector(new Vector3(...frame.v),point[1]).toArray() as Vec3;
export function MappingReceiverDialog({onClose,onError}:{onClose:()=>void;onError:(message:string)=>void}) {
    const {project}=useDocument();
    const [name,setName]=useState('New mapping surface'),[rows,setRows]=useState<Rows>(()=>initial.map(row=>[...row])),[spacing,setSpacing]=useState('0.5');
    const [mode,setMode]=useState<'polygon'|'rectangle'|null>(null),[message,setMessage]=useState(''),[dragging,setDragging]=useState(false);
    const form=useRef<HTMLFormElement>(null),svg=useRef<SVGSVGElement>(null),drawPicture=useRef<Picture|null>(null),beforeDraw=useRef<Rows>(initial),drag=useRef<{index:number;picture:Picture}|null>(null);
    useEffect(()=>{
        const dialog=form.current?.closest('dialog');
        const cancel=(event:Event)=>{if(!mode)return;event.preventDefault();event.stopImmediatePropagation();setRows(beforeDraw.current);setMode(null);setMessage('Drawing cancelled. Previous coordinates restored.');};
        dialog?.addEventListener('cancel',cancel,true);return()=>dialog?.removeEventListener('cancel',cancel,true);
    },[mode]);
    const frame=useRef<MappingPolygon>(analyseMappingPolygon(initial.map(row=>row.map(Number) as Vec3)));
    const completion=useMemo(()=>{
        try{
            const values=rows.map((row,i)=>row.map((value,j)=>{if(!value.trim())return null;try{return parseNumber(value,'m');}catch{throw Error('Enter a finite '+labels[i]+' '+['X','Y','Z'][j]+' coordinate.');}}));
            const result=completePlanarQuad(values),effective=rows.map(row=>[...row]);
            if(result.automatic){const a=result.automatic;effective[a.vertex][a.axis]=String(+a.value.toFixed(6));}
            return {rows:effective,automatic:result.automatic,error:''};
        }catch(e){return {rows,automatic:null,error:(e as Error).message};}
    },[rows]);
    const effectiveRows=completion.rows;
    const editCoordinate=(index:number,axis:number,value:string)=>setRows(old=>{
        const auto=completion.automatic,materialize=auto&&((auto.vertex===index&&auto.axis===axis)||!value.trim());
        const next=(materialize?effectiveRows:old).map(row=>[...row]);next[index][axis]=value;return next;
    });
    const preview=useMemo(()=>{
        const points:Vec3[]=[];
        try{
            if(completion.error)throw Error(completion.error);
            effectiveRows.forEach((row,i)=>points.push(row.map((value,j)=>{try{return parseNumber(value,'m');}catch{throw Error('Enter '+labels[i]+' '+['X','Y','Z'][j]+' coordinates.');}}) as Vec3));
            const shape=analyseMappingPolygon(points),resolution=parseNumber(spacing,'m');
            const item={polygon:points,position:[0,0,0],rotation:[0,0,0],resolution} as Entity;regenerateMapping(item);
            const existing=project.entities.reduce((sum,e)=>sum+(e.kind==='mapping'?e.samplingPoints?.length||0:0),0);
            if(existing+item.samplingPoints!.length>MAX_MAPPING_SAMPLES)throw Error('This would exceed 20,000 mapping samples in the project. Increase the spacing.');
            return {points,shape,samples:item.samplingPoints!,resolution,error:''};
        }catch(e){return {points,shape:null,samples:[] as Vec3[],resolution:0,error:(e as Error).message};}
    },[completion,spacing,project]);
    if(preview.shape&&!mode&&!dragging){
        const next=preview.shape,old=frame.current,dot=next.normal.reduce((sum,v,i)=>sum+v*old.normal[i],0),offset=next.origin.reduce((sum,v,i)=>sum+(v-old.origin[i])*old.normal[i],0);
        if(Math.abs(dot)<1-1e-8||Math.abs(offset)>1e-5)frame.current=next;
    }
    const visible=effectiveRows.flatMap((row,index)=>{try{return [{index,point:row.map(v=>parseNumber(v,'m')) as Vec3}];}catch{return [];}});
    const picture:Picture=(()=>{
        if(mode&&drawPicture.current)return drawPicture.current;
        if(drag.current)return drag.current.picture;
        const points=visible.map(item=>projectPoint(item.point,frame.current)),xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
        const minX=Math.min(...xs,0),maxX=Math.max(...xs,4),minY=Math.min(...ys,0),maxY=Math.max(...ys,4),pad=Math.max((maxX-minX)*.15,(maxY-minY)*.15,.5);
        const scale=Math.min((WIDTH-44)/(maxX-minX+2*pad),(HEIGHT-44)/(maxY-minY+2*pad));
        return {frame:frame.current,left:(WIDTH-(maxX-minX)*scale)/2-minX*scale,bottom:(HEIGHT+(maxY-minY)*scale)/2+minY*scale,scale};
    })();
    const screen=(point:Vec3)=>{const p=projectPoint(point,picture.frame);return [picture.left+p[0]*picture.scale,picture.bottom-p[1]*picture.scale] as Point2;};
    const pointer=(event:React.PointerEvent):Point2=>{
        const rect=svg.current!.getBoundingClientRect(),x=(event.clientX-rect.x)*WIDTH/rect.width,y=(event.clientY-rect.y)*HEIGHT/rect.height;
        return [(x-picture.left)/picture.scale,(picture.bottom-y)/picture.scale];
    };
    const beginDraw=(kind:'polygon'|'rectangle')=>{beforeDraw.current=rows.map(row=>[...row]);drawPicture.current=picture;setRows([]);setMode(kind);setMessage(kind==='polygon'?'Click three or four corners in order, then Close boundary.':'Click two opposite corners. Rectangle will explicitly create four vertices.');};
    const finish=()=>{if(preview.error){setMessage(preview.error);return;}setMode(null);setMessage('Boundary closed. Review the vertices and create the receiver.');};
    const addPoint=(event:React.PointerEvent)=>{
        if(!mode||event.button!==0||drag.current)return;
        const point=worldPoint(pointer(event),picture.frame);
        if(mode==='rectangle'&&rows.length===1){
            const a=projectPoint(rows[0].map(Number) as Vec3,picture.frame),b=projectPoint(point,picture.frame);
            setRows([a,[b[0],a[1]],b,[a[0],b[1]]].map(p=>coordinates(worldPoint(p as Point2,picture.frame))));setMode(null);setMessage('Four rectangle corners created. All coordinates remain editable.');
        }else if(rows.length<4)setRows(old=>[...old,coordinates(point)]);
        else setMessage('Four corners entered. Close the boundary or undo the last point.');
    };
    const incomplete=effectiveRows.some(row=>row.some(value=>!value.trim()));
    const stride=Math.max(1,Math.ceil(preview.samples.length/400)),canCreate=!mode&&!preview.error&&!!name.trim();
    return <form ref={form} className="mapping-create" onSubmit={event=>{event.preventDefault();if(!canCreate)return;try{doc.addMappingSurface(name.trim(),preview.points,preview.resolution);onClose();}catch(e){onError((e as Error).message);}}}>
        <div className="mapping-inputs">
            <label className="field"><span>Name</span><input aria-label="Receiver name" value={name} onChange={e=>setName(e.target.value)}/></label>
            <div className="section-heading"><h3>Boundary</h3><ContextHelp label="Mapping surface"><p>Enter three or four corners in order around a flat boundary. For four corners, the final blank coordinate completes automatically if a unique planar solution exists. Otherwise complete it manually.</p><p>Concave quadrilaterals are allowed; crossing edges and duplicate corners are not. Drag vertices in the preview or edit XYZ for inclined planes.</p><p>Grid cells are clipped to the polygon. This is a virtual receiving surface; it adds no wall, absorption or volume.</p></ContextHelp></div>
            <div className="mapping-draw-tools"><Button type="button" disabled={!!mode} onClick={()=>beginDraw('polygon')}>Draw boundary</Button><Button type="button" disabled={!!mode} onClick={()=>beginDraw('rectangle')}>Rectangle</Button></div>
            {effectiveRows.map((row,index)=><section className="mapping-corner" key={index}><header><strong>Vertex {labels[index]} · m</strong><div>
                <Button type="button" title={'Move vertex '+labels[index]+' earlier'} disabled={!!mode||index===0} onClick={()=>setRows(old=>{const next=[...old];[next[index-1],next[index]]=[next[index],next[index-1]];return next;})}>Up</Button>
                <Button type="button" title={'Move vertex '+labels[index]+' later'} disabled={!!mode||index===rows.length-1} onClick={()=>setRows(old=>{const next=[...old];[next[index+1],next[index]]=[next[index],next[index+1]];return next;})}>Down</Button>
                <Button type="button" icon="close" title={'Remove vertex '+labels[index]} disabled={!!mode||rows.length<=3} onClick={()=>setRows(effectiveRows.filter((_,i)=>i!==index))}/>
            </div></header><div className="coordinate-fields">{row.map((value,axis)=>{const automatic=completion.automatic?.vertex===index&&completion.automatic.axis===axis;return <label className="field" key={axis}><span>{['X','Y','Z'][axis]}{automatic&&<small className="mapping-auto-coordinate">Auto</small>}</span><input aria-label={labels[index]+' '+['X','Y','Z'][axis]} data-auto-coordinate={automatic?'true':undefined} title={automatic?'Calculated from the other eleven coordinates. Edit this value to override it.':undefined} value={value} disabled={!!mode} onChange={e=>editCoordinate(index,axis,e.target.value)}/></label>;})}</div></section>)}
            {!mode&&<Button type="button" icon="plus" disabled={rows.length>=4} onClick={()=>{setRows(old=>[...old,['','','']]);setMessage('Enter the fourth corner. List all four corners around the boundary.');}}>Add corner</Button>}
            {mode&&<div className="mapping-draw-tools"><Button type="button" disabled={!rows.length} onClick={()=>setRows(old=>old.slice(0,-1))}>Undo last point</Button><Button type="button" disabled={mode==='rectangle'||!!preview.error} onClick={finish}>Close boundary</Button><Button type="button" onClick={()=>{setRows(beforeDraw.current);setMode(null);setMessage('Drawing cancelled. Previous coordinates restored.');}}>Cancel drawing</Button></div>}
            <label className="field mapping-spacing"><span>Grid spacing · m</span><input aria-label="New grid spacing" value={spacing} onChange={e=>setSpacing(e.target.value)}/></label>
        </div>
        <div className="mapping-preview-column">
            <div className={'mapping-polygon-preview '+(preview.error&&!mode?'invalid':'')}>
                <header><strong>{mode?'Draw in the sampling plane':rows.length===3?'Triangle':rows.length===4?'Quadrilateral':'Receiver boundary'}</strong><span>{rows.length} corners</span></header>
                <svg ref={svg} viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Receiver polygon preview" data-drawing={mode||'none'}
                    onPointerDown={addPoint} onPointerMove={event=>{const active=drag.current;if(!active)return;const point=coordinates(worldPoint(pointer(event),active.picture.frame));setRows(old=>old.map((row,i)=>i===active.index?point:row));}}
                    onPointerUp={()=>{drag.current=null;setDragging(false);}} onPointerCancel={()=>{drag.current=null;setDragging(false);}}>
                    <rect x="0" y="0" width={WIDTH} height={HEIGHT} fill="#f4f8fb"/>
                    {Array.from({length:9},(_,i)=><g key={i} stroke="#e5edf3"><path d={`M${i*45} 0V260`}/><path d={`M0 ${i*32.5}H360`}/></g>)}
                    {visible.length>=2&&(visible.length===rows.length&&!mode?<polygon data-preview-boundary points={visible.map(item=>screen(item.point).join(',')).join(' ')} fill={preview.error?'#b94f3c15':'#2787bf15'} stroke={preview.error?'#ba513e':'#2e86b8'} strokeWidth="2"/>:<polyline points={visible.map(item=>screen(item.point).join(',')).join(' ')} fill="none" stroke="#2e86b8" strokeWidth="2"/>)}
                    {!mode&&!preview.error&&preview.samples.filter((_,i)=>i%stride===0).map((point,i)=>{const [x,y]=screen(point);return <circle key={i} data-preview-sample cx={x} cy={y} r="1.6" fill="#398ebc" opacity=".6"/>;})}
                    {visible.map(item=>{const [x,y]=screen(item.point);return <g key={item.index}><circle data-preview-vertex={labels[item.index]} cx={x} cy={y} r="6" fill="#fff" stroke="#247db1" strokeWidth="2" style={{cursor:mode?'crosshair':'grab'}}
                        onPointerDown={event=>{event.stopPropagation();if(event.button!==0)return;if(mode){if(mode==='polygon'&&item.index===0&&rows.length>=3)finish();return;}drag.current={index:item.index,picture};setDragging(true);event.currentTarget.setPointerCapture(event.pointerId);}}/>
                        <text x={x+10} y={y-9}>{labels[item.index]}</text></g>;})}
                </svg>
                <p className="micro">{mode?'Click in this preview. Drawing stays in the current sampling plane.':'View normal to the sampling plane. Drag a corner to move it within that plane; use XYZ for inclined boundaries.'}</p>
                {!preview.error&&<div className="mapping-preview-stats"><span><strong data-testid="mapping-area">{preview.shape!.area.toFixed(2)}</strong> m²</span><span><strong data-testid="mapping-sample-count">{preview.samples.length}</strong> sample positions</span></div>}
                {stride>1&&!mode&&<p className="micro">Preview shows every {stride}th sample; the receiver keeps all {preview.samples.length} positions.</p>}
            </div>
            {preview.error&&<p className={incomplete||mode&&rows.length<3?'micro':'inline-error'} role={incomplete||mode&&rows.length<3?undefined:'alert'} data-testid="mapping-validation">{preview.error}</p>}
            {message&&<p className="mapping-message" role="status">{message}</p>}
            {completion.automatic&&<p className="mapping-message" role="status">{labels[completion.automatic.vertex]} {['X','Y','Z'][completion.automatic.axis]} is calculated from the other eleven coordinates. It remains editable.</p>}
            
            
        </div>
        <div className="modal-actions"><Button type="button" onClick={onClose}>Cancel</Button><Button className="primary" type="submit" disabled={!canCreate}>Create mapping surface</Button></div>
    </form>;
}
