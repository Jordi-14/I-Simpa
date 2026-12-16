import {useEffect,useRef,useSyncExternalStore} from 'react';
export interface PendingDraft {id:string;label:string;owner?:string;apply?:()=>void;discard:()=>void;edit:()=>void}
const entries=new Map<string,PendingDraft>(),listeners=new Set<()=>void>();let revision=0;
const publish=()=>{revision++;listeners.forEach(fn=>fn())};
export const pendingDrafts=()=>[...entries.values()];
export const subscribeDrafts=(fn:()=>void)=>{listeners.add(fn);return()=>{listeners.delete(fn)}};
export const useDraftRevision=()=>useSyncExternalStore(subscribeDrafts,()=>revision);
export function useDraftRegistration(id:string,dirty:boolean,entry:Omit<PendingDraft,'id'>){
 const ref=useRef(entry);ref.current=entry;
 useEffect(()=>{if(!dirty)return;entries.set(id,{id,label:entry.label,owner:entry.owner,apply:entry.apply?()=>ref.current.apply?.():undefined,discard:()=>ref.current.discard(),edit:()=>ref.current.edit()});publish();return()=>{entries.delete(id);publish()};},[id,dirty,entry.label,entry.owner,!!entry.apply]);
}
