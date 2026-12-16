import type {Entity,ResultSample,Run,Vec3} from './domain';
import {mappingWorldCells} from './mapping';
export interface DisplayCell {sample:ResultSample;surface:Entity;pieces:Vec3[][]}
export function displayMappingCells(run:Run,samples:ResultSample[]):DisplayCell[] {
 const surfaces=new Map(run.project.entities.filter(entity=>entity.kind==='mapping').map(entity=>[entity.id,entity]));
 const legacy=new Map<string,Map<number,Vec3[][]>>();
 return samples.flatMap(sample=>{
  const surface=surfaces.get(sample.mappingId||'');if(!surface)return [];
  if(sample.cell)return [{sample,surface,pieces:sample.cell}];
  // Old runs only display cells which actually have recorded values. Missing
  // boundary cells stay missing until rerun; never nearest-fill an archive.
  let cells=legacy.get(surface.id);if(!cells){cells=new Map(mappingWorldCells(surface).filter(cell=>cell.originalIndex!==undefined).map(cell=>[cell.originalIndex!,cell.pieces]));legacy.set(surface.id,cells)}
  const prefix=surface.id+'-p',index=sample.id.startsWith(prefix)?Number(sample.id.slice(prefix.length))-1:NaN,pieces=cells.get(index);
  return pieces?[{sample,surface,pieces}]:[];
 });
}
export function resultColor(value:number,min:number,max:number){if(!Number.isFinite(value))return "#d6dee3";const t=Math.max(0,Math.min(1,(value-min)/(max-min)));return `hsl(${197-t*170}, ${38+t*18}%, ${77-t*8}%)`}
