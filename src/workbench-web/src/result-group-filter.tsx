import React,{useEffect,useId,useRef,useState} from 'react';
import {createPortal} from 'react-dom';
import {ChevronDown,Search} from 'lucide-react';
import {resultGroupSelectionLabel,type ResultGroupOption,type ResultGroupSelection} from './result-group-selection';
import './result-group-filter.css';
export function ResultGroupFilter({groups,value,onChange,label='Mapping groups',ariaLabel='Mapping groups'}:{groups:ResultGroupOption[];value:ResultGroupSelection;onChange:(value:ResultGroupSelection)=>void;label?:string;ariaLabel?:string}){
 const trigger=useRef<HTMLButtonElement>(null),menu=useRef<HTMLDivElement>(null),id=useId(),[open,setOpen]=useState(false),[search,setSearch]=useState(''),[position,setPosition]=useState({left:0,top:0,width:300,maxHeight:400});
 const close=(focus=false)=>{setOpen(false);if(focus)trigger.current?.focus({preventScroll:true})};
 useEffect(()=>{
  if(!open)return;const doc=trigger.current!.ownerDocument,win=doc.defaultView!;
  const place=()=>{const r=trigger.current!.getBoundingClientRect(),width=Math.min(Math.max(290,r.width),win.innerWidth-16),height=Math.min(440,win.innerHeight-24),below=win.innerHeight-r.bottom-12,above=r.top-12,useAbove=below<240&&above>below,maxHeight=Math.min(height,useAbove?above:below);setPosition({left:Math.max(8,Math.min(r.left,win.innerWidth-width-8)),top:useAbove?Math.max(8,r.top-maxHeight-6):r.bottom+6,width,maxHeight})};place();
  const outside=(e:PointerEvent)=>{if(!menu.current?.contains(e.target as Node)&&!trigger.current?.contains(e.target as Node))close()};
  const blur=(e:FocusEvent)=>{if(!menu.current?.contains(e.target as Node)&&!trigger.current?.contains(e.target as Node))close()};
  doc.addEventListener('pointerdown',outside);doc.addEventListener('focusin',blur);win.addEventListener('resize',place);win.addEventListener('scroll',place,true);
  const timer=win.setTimeout(()=>menu.current?.querySelector<HTMLInputElement>('input')?.focus({preventScroll:true}),0);
  return()=>{doc.removeEventListener('pointerdown',outside);doc.removeEventListener('focusin',blur);win.removeEventListener('resize',place);win.removeEventListener('scroll',place,true);win.clearTimeout(timer)};
 },[open]);
 const selected=value===null?groups.map(g=>g.id):value,shown=groups.filter(g=>g.label.toLocaleLowerCase().includes(search.toLocaleLowerCase()));
 return <div className="result-group-control"><span className="result-group-label">{label}</span><button ref={trigger} type="button" className="result-group-trigger" aria-label={ariaLabel} aria-haspopup="dialog" aria-expanded={open} aria-controls={open?id:undefined} title={value===null?'All captured groups':groups.filter(g=>selected.includes(g.id)).map(g=>g.label).join(', ')||'No groups selected'} onClick={()=>{setSearch('');setOpen(v=>!v)}}>{resultGroupSelectionLabel(value,groups)}<ChevronDown size={15}/></button>{open&&createPortal(<div ref={menu} id={id} role="dialog" aria-label={ariaLabel+' selection'} className="result-group-menu" style={position} onKeyDown={e=>{e.stopPropagation();if(e.key==='Escape'){e.preventDefault();close(true)}}}>
 <div className="result-group-actions"><span>{groups.filter(g=>selected.includes(g.id)).length} / {groups.length}</span><button type="button" onClick={()=>onChange(null)}>All</button><button type="button" onClick={()=>onChange([])}>Clear</button></div>
 {groups.length>8&&<label className="result-group-search"><Search size={14}/><input aria-label="Find mapping group" type="search" placeholder="Find a group…" value={search} onChange={e=>setSearch(e.target.value)}/></label>}
 <div className="result-group-options">{shown.map(g=><div className="result-group-row" key={g.id} data-result-group={g.id}><label><input type="checkbox" aria-label={'Show group '+g.label} checked={selected.includes(g.id)} onChange={()=>onChange(selected.includes(g.id)?selected.filter(id=>id!==g.id):[...selected,g.id])}/><span title={g.label}>{g.label}</span><small title={g.count+' captured mapping surfaces'}>{g.count}</small></label><button type="button" aria-label={'Show only group '+g.label} onClick={()=>onChange([g.id])}>Only</button></div>)}{!shown.length&&<p>No matching groups.</p>}</div>
 </div>,trigger.current!.ownerDocument.body)}</div>
}
