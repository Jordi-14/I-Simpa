/** Display-only union of captured receiver groups. null = all; [] = none. */
export type ResultGroupSelection=string[]|null;
export interface ResultGroupOption {id:string;label:string;count:number}
export const matchesResultGroup=(selection:ResultGroupSelection,id:string|undefined)=>selection===null||selection.includes(id||'');
export const resultGroupSelectionKey=(selection:ResultGroupSelection)=>selection===null?'all':JSON.stringify([...selection].sort());
export function resultGroupOptions(items:{group?:string;surfaceId:string}[]):ResultGroupOption[]{
 const groups=new Map<string,Set<string>>();
 for(const item of items){const key=item.group||'';if(!groups.has(key))groups.set(key,new Set());groups.get(key)!.add(item.surfaceId)}
 return [...groups].sort(([a],[b])=>a.localeCompare(b,undefined,{numeric:true})).map(([id,surfaces])=>({id,label:id||'Ungrouped',count:surfaces.size}));
}
export function resultGroupSelectionLabel(selection:ResultGroupSelection,groups:ResultGroupOption[]){
 if(selection===null)return 'All groups';
 const shown=groups.filter(g=>selection.includes(g.id));return shown.length===0?'No groups':shown.length===1?shown[0].label:shown.length+' groups';
}
