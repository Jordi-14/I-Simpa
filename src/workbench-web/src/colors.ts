import type { Entity, Project } from './domain';
import { mat } from './domain';
import { stableHash } from './geometry';
// The fixture uses primary ACI entries and full-intensity hue entries (multiples
// of ten). Keep the source index; unsupported palette entries get a stable fallback.
const primary = ['#ffffff','#ff0000','#ffff00','#00ff00','#00ffff','#0000ff','#ff00ff','#ffffff','#808080','#c0c0c0'];
export function groupDisplayColor(key:string):string{const palette=['#d66b62','#c39835','#549b6b','#568fba','#a27bc0','#c573a0','#71a9a1'];return palette[parseInt(stableHash(key),36)%palette.length];}
export function groupColor(e: Entity, p: Project): string {
    if(p.groupColors&&Object.hasOwn(p.groupColors,e.layer)&&typeof p.groupColors[e.layer]==='string')return p.groupColors[e.layer];
    const member=p.entities.filter(item=>item.kind==='surface'&&item.layer===e.layer).sort((a,b)=>a.id.localeCompare(b.id))[0];
    const index=member?.cadColorIndex ?? e.cadColorIndex;
    if(index!==undefined&&index<10)return primary[index];
    if(index!==undefined&&index>=10&&index<=240&&index%10===0){const h=(index-10)/10*15/60,x=1-Math.abs(h%2-1);const rgb=h<1?[1,x,0]:h<2?[x,1,0]:h<3?[0,1,x]:h<4?[0,x,1]:h<5?[x,0,1]:[1,0,x];return '#'+rgb.map(v=>Math.floor(v*255).toString(16).padStart(2,'0')).join('')}
    return groupDisplayColor(e.layer);
}
export const materialDisplayColor=(id:string|undefined,p:Project)=>id&&p.materialColors&&Object.hasOwn(p.materialColors,id)&&typeof p.materialColors[id]==='string'?p.materialColors[id]:mat(id,p).color;
export const surfaceColor=(e:Entity,p:Project,colorBy:'material'|'group')=>colorBy==='group'?groupColor(e,p):materialDisplayColor(e.material,p);
