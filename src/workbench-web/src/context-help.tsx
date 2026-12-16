import React, {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {CircleHelp} from 'lucide-react';

/** Supplemental help stays beside the controls it explains, including in detached windows. */
export function ContextHelp({label,children}:{label:string;children:React.ReactNode}) {
 const ref=useRef<HTMLDetailsElement>(null),[open,setOpen]=useState(false);
 const [position,setPosition]=useState<React.CSSProperties>({});
 useLayoutEffect(()=>{
  const node=ref.current,view=node?.ownerDocument.defaultView;if(!open||!node||!view)return;
  const anchor=node.getBoundingClientRect();let left=8,right=view.innerWidth-8,top=8,bottom=view.innerHeight-8;
  for(let parent=node.parentElement;parent;parent=parent.parentElement){
   const css=view.getComputedStyle(parent),rect=parent.getBoundingClientRect();
   if(/auto|hidden|scroll|clip/.test(css.overflowX)){left=Math.max(left,rect.left+8);right=Math.min(right,rect.right-8)}
   if(/auto|hidden|scroll|clip/.test(css.overflowY)){top=Math.max(top,rect.top+8);bottom=Math.min(bottom,rect.bottom-8)}
  }
  const width=Math.min(350,right-left),above=anchor.top-top,below=bottom-anchor.bottom,up=below<220&&above>below;
  setPosition({width,left:Math.max(left,Math.min(anchor.right-width,right-width))-anchor.left,right:'auto',top:up?'auto':'calc(100% + 5px)',bottom:up?'calc(100% + 5px)':'auto',maxHeight:Math.min(360,Math.max(100,(up?above:below)-10))});
 },[open]);
 useEffect(()=>{
  if(!open||!ref.current)return;
  const node=ref.current,owner=node.ownerDocument;
  const close=(event:PointerEvent)=>{if(!node.contains(event.target as Node))node.open=false};
  const escape=(event:KeyboardEvent)=>{if(event.key==='Escape'){event.preventDefault();event.stopPropagation();node.open=false;node.querySelector('summary')?.focus()}};
  owner.addEventListener('pointerdown',close);node.addEventListener('keydown',escape);
  return()=>{owner.removeEventListener('pointerdown',close);node.removeEventListener('keydown',escape)};
 },[open]);
 return <details ref={ref} className="context-help" data-context-help onToggle={event=>{
  const node=event.currentTarget;
  if(node.open)node.ownerDocument.querySelectorAll<HTMLDetailsElement>('[data-context-help][open]').forEach(other=>{if(other!==node)other.open=false});
  setOpen(node.open);
 }}><summary title={'Help: '+label} aria-label={'Help: '+label}><CircleHelp size={17}/></summary><div className="context-help-content" style={position} role="region" aria-label={label}><strong>{label}</strong>{children}</div></details>;
}
