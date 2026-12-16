import React,{useEffect,useRef} from 'react';
import {createPortal} from 'react-dom';
export function LifecycleModal({title,onClose,children,wide=false,busy=false}:{title:string;onClose:()=>void;children:React.ReactNode;wide?:boolean;busy?:boolean}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const previous=document.activeElement as HTMLElement|null;ref.current?.showModal();return()=>{ref.current?.close();if(previous?.isConnected)previous.focus({preventScroll:true})}},[]);
 return createPortal(<dialog ref={ref} className={'lifecycle-modal '+(wide?'wide':'')} aria-label={title} onCancel={event=>{event.preventDefault();if(!busy)onClose()}}><header><h2>{title}</h2><button type="button" aria-label={'Close '+title} disabled={busy} onClick={onClose}>×</button></header>{children}</dialog>,document.body);
}
