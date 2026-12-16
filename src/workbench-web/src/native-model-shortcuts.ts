import {useEffect} from 'react';
/** Model commands are shared by the main document and forwarded panel-window keys. */
export function useNativeModelShortcuts({workspace,busy,onCommand}:{workspace:string;busy:boolean;onCommand:(command:string)=>void}){
 useEffect(()=>{
  const key=(event:KeyboardEvent)=>{
   if(event.defaultPrevented||busy)return;
   const target=((event as KeyboardEvent&{panelTarget?:HTMLElement}).panelTarget||event.target) as HTMLElement;
   const typing=!!target?.closest?.('input,textarea,select,[contenteditable=true]');
   let command:string|undefined;
   if((event.metaKey||event.ctrlKey)&&!event.altKey){if(event.key.toLowerCase()==='n')command='new-project';if(event.key.toLowerCase()==='k')command='command-input'}
   else if(workspace==='model'&&!typing&&!event.altKey&&!target?.closest?.('dialog,[role=dialog],[role=menu]')&&!document.querySelector('dialog[open],[role=dialog]')){
    if(event.code==='Space'&&event.shiftKey)command='choose-behind';
    else if(!event.shiftKey)command=({m:'move',r:'rotate',c:'copy',a:'array',v:'select',h:'pan',o:'orbit',z:'zoom',f:'fit-selection',Escape:'escape',F3:'snap',F7:'grid'} as Record<string,string>)[event.key.length===1?event.key.toLowerCase():event.key];
   }
   if(!command)return;event.preventDefault();event.stopImmediatePropagation();if(!event.repeat)onCommand(command);
  };
  window.addEventListener('keydown',key,true);return()=>window.removeEventListener('keydown',key,true);
 },[workspace,busy,onCommand]);
}
