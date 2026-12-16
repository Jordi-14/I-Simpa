export type SelectionIntent='replace'|'add'|'toggle'|'remove';
export interface SelectionModifiers {ctrlKey?:boolean;metaKey?:boolean;shiftKey?:boolean;altKey?:boolean}
// One selection convention for all model views, object lists and obstructed-object choices.
export function selectionIntent(event:SelectionModifiers,box=false):SelectionIntent {
 if(event.shiftKey||box&&event.altKey)return 'remove';
 return event.ctrlKey||event.metaKey?box?'add':'toggle':'replace';
}
export function objectSelectionIntent(ids:string[],selected:string[],event:SelectionModifiers):SelectionIntent {
 const intent=selectionIntent(event);
 // A partly selected group is extended as a whole; clicking a fully selected group toggles it off.
 return intent==='toggle'&&ids.length>1?ids.every(id=>selected.includes(id))?'remove':'add':intent;
}
