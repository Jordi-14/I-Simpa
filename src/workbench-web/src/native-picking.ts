export interface NativePickHit { entityId:string; kind:string; distance:number }
/** Match the HTML picker: point glyphs stay easy to target; area objects use depth. */
export function nativePickOrder(hits:NativePickHit[]):string[]{
 const priority=(kind:string)=>kind==='source'||kind==='point_receiver'?0:1;
 const sorted=hits.filter(h=>Number.isFinite(h.distance)&&h.distance>=0).slice().sort((a,b)=>priority(a.kind)-priority(b.kind)||a.distance-b.distance||(a.kind==='surface'?0:1)-(b.kind==='surface'?0:1));
 return [...new Set(sorted.map(h=>h.entityId))];
}
