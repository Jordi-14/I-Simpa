import React,{useEffect,useRef,useState} from 'react';
import {Button} from './components';

/** Record displayed frames; each encoder session owns and releases its stream. */
export function NativeViewRecording({canvas,provenance}:{canvas:()=>HTMLCanvasElement|null;provenance:Record<string,unknown>}){
 const [recording,setRecording]=useState(false),[error,setError]=useState('');
 const active=useRef<{recorder:MediaRecorder;stream:MediaStream;owner:Window;frame:number;timer:ReturnType<typeof setTimeout>|null}|null>(null);
 const metadata=useRef(provenance),mounted=useRef(true);metadata.current=provenance;
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false;const session=active.current;if(!session)return;if(session.timer)clearTimeout(session.timer);session.owner.cancelAnimationFrame(session.frame);if(session.recorder.state!=='inactive')session.recorder.stop();session.stream.getTracks().forEach(track=>track.stop())}},[]);
 const start=()=>{
  let pendingStream:MediaStream|null=null,frame=0,owner:Window=window;
  try{
   const element=canvas();if(!element||!element.captureStream)throw Error('Open the 3D view before recording.');
   const mime=['video/webm;codecs=vp8','video/mp4','video/webm'].find(t=>MediaRecorder.isTypeSupported(t));if(!mime)throw Error('This browser has no supported canvas video encoder.');
   owner=element.ownerDocument.defaultView||window;
   const composite=element.ownerDocument.createElement('canvas');composite.width=element.width;composite.height=element.height+48;
   const context=composite.getContext('2d');if(!context)throw Error('The browser could not prepare the video canvas.');
   const started=performance.now(),startMetadata={...metadata.current},chunks:BlobPart[]=[];let bytes=0,endMetadata={...startMetadata},stopReason='user_or_limit';
   const stream=composite.captureStream(20);pendingStream=stream;
   const r=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:2_000_000});
   const session={recorder:r,stream,owner,frame:0,timer:null as ReturnType<typeof setTimeout>|null};
   const cleanup=()=>{if(session.timer)clearTimeout(session.timer);session.owner.cancelAnimationFrame(session.frame);stream.getTracks().forEach(track=>track.stop());if(active.current===session){active.current=null;if(mounted.current)setRecording(false)}};
   const draw=()=>{
    try{
     if(canvas()!==element||metadata.current.sourceSha256!==startMetadata.sourceSha256){stopReason='view_changed';if(mounted.current)setError('Recording stopped because the displayed data changed.');if(r.state!=='inactive')r.stop();cleanup();return}
     context.fillStyle='white';context.fillRect(0,0,composite.width,composite.height);
     const scale=Math.min(composite.width/element.width,(composite.height-48)/element.height),width=element.width*scale,height=element.height*scale;
     context.drawImage(element,(composite.width-width)/2,48+(composite.height-48-height)/2,width,height);
     context.fillStyle='#263e51';context.font='16px system-ui';const current=metadata.current;endMetadata={...current};
     context.fillText((current.timeS===undefined?'':('t = '+Number(current.timeS).toFixed(4)+' s · '))+(current.unit||'Recorded native view')+' · '+String((current.notices as string[]|undefined)?.at(-1)||''),12,29,composite.width-24);
     session.frame=owner.requestAnimationFrame(draw);frame=session.frame;
    }catch(cause){if(mounted.current)setError(cause instanceof Error?cause.message:String(cause));if(r.state!=='inactive')r.stop();cleanup()}
   };
   r.ondataavailable=event=>{if(event.data.size){chunks.push(event.data);bytes+=event.data.size}if(bytes>64*1024**2&&r.state==='recording')r.stop()};
   r.onstop=()=>{
    cleanup();r.ondataavailable=null;r.onstop=null;r.onerror=null;
    if(!chunks.length)return;
    const download=(blob:Blob,name:string)=>{const url=URL.createObjectURL(blob),a=element.ownerDocument.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)};
    download(new Blob(chunks,{type:mime}),'isimpa-recorded-view.'+(mime.includes('mp4')?'mp4':'webm'));
    download(new Blob([JSON.stringify({kind:'recorded_display_frames',start:startMetadata,end:endMetadata,durationS:(performance.now()-started)/1000,...endMetadata,stopReason,exportedAt:new Date().toISOString()},null,2)],{type:'application/json'}),'isimpa-recorded-view.json');
   };
   r.onerror=()=>{if(mounted.current)setError('The browser video encoder failed.');cleanup();if(r.state!=='inactive')r.stop()};
   active.current=session;r.start(250);pendingStream=null;setRecording(true);setError('');session.timer=setTimeout(()=>{if(r.state==='recording')r.stop()},60000);draw();
  }catch(cause){owner.cancelAnimationFrame(frame);pendingStream?.getTracks().forEach(track=>track.stop());const session=active.current;if(session){session.stream.getTracks().forEach(track=>track.stop());active.current=null}setRecording(false);setError(cause instanceof Error?cause.message:String(cause))}
 };
 if(typeof MediaRecorder==='undefined')return null;
 return <span><Button onClick={()=>recording?active.current?.recorder.stop():start()}>{recording?'Stop recording':'Record view'}</Button>{error&&<span role="alert">{error}</span>}</span>
}
