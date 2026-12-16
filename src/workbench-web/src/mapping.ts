import { Vector3, Quaternion, Euler, ShapeUtils, Vector2 } from 'three';
import type { Entity, Vec3 } from './domain';
import { faceTriangles, polygonArea, GEOMETRY_TOLERANCE } from './geometry';
export const MAX_MAPPING_SAMPLES=20000;
export type Point2=[number,number];
export interface MappingPolygon {
 origin:Vec3;u:Vec3;v:Vec3;normal:Vec3;xy:Point2[];area:number;min:Point2;max:Point2;
}
export function completePlanarQuad(values:(number|null)[][]):{values:(number|null)[][];automatic:{vertex:number;axis:number;value:number}|null} {
 const result=values.map(point=>[...point]);
 if(values.length!==4)return {values:result,automatic:null};
 const missing:{vertex:number;axis:number}[]=[];
 values.forEach((point,vertex)=>{if(point.length!==3)throw Error('Every corner needs X, Y and Z.');point.forEach((value,axis)=>{if(value===null)missing.push({vertex,axis});else if(!Number.isFinite(value))throw Error('Every entered coordinate must be finite.');});});
 if(missing.length!==1)return {values:result,automatic:null};
 const {vertex,axis}=missing[0];
 let plane:MappingPolygon;
 try{plane=analyseMappingPolygon(values.filter((_,i)=>i!==vertex) as Vec3[]);}catch{return {values:result,automatic:null};}
 const denominator=plane.normal[axis],residual=plane.normal.reduce((sum,n,i)=>i===axis?sum:sum+n*(values[vertex][i]!-plane.origin[i]),0);
 if(Math.abs(denominator)<1e-8)return {values:result,automatic:null};
 const value=plane.origin[axis]-residual/denominator;
 if(!Number.isFinite(value))return {values:result,automatic:null};
 result[vertex][axis]=value;return {values:result,automatic:{vertex,axis,value}};
}
const cross=(a:Point2,b:Point2,c:Point2)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const onEdge=(p:Point2,a:Point2,b:Point2)=>Math.abs(cross(a,b,p))<=GEOMETRY_TOLERANCE*Math.max(1,Math.hypot(b[0]-a[0],b[1]-a[1]))&&p.every((v,i)=>v>=Math.min(a[i],b[i])-GEOMETRY_TOLERANCE&&v<=Math.max(a[i],b[i])+GEOMETRY_TOLERANCE);
export function pointInMappingPolygon(point:Point2,xy:Point2[]) {
 let inside=false;
 for(let i=0,j=xy.length-1;i<xy.length;j=i++){
  const a=xy[i],b=xy[j];if(onEdge(point,a,b))return true;
  if((a[1]>point[1])!==(b[1]>point[1])&&point[0]<(b[0]-a[0])*(point[1]-a[1])/(b[1]-a[1])+a[0])inside=!inside;
 }
 return inside;
}
export function analyseMappingPolygon(points:Vec3[]):MappingPolygon {
 if(points.length<3)throw Error('Enter at least three boundary corners.');
 if(points.some(p=>!Array.isArray(p)||p.length!==3||p.some(v=>!Number.isFinite(v))))throw Error('Every corner needs finite X, Y and Z coordinates.');
 for(let i=0;i<points.length;i++)for(let j=i+1;j<points.length;j++)if(Math.hypot(...points[i].map((v,k)=>v-points[j][k]))<=GEOMETRY_TOLERANCE)throw Error('Boundary corners must be distinct. Remove duplicate corners.');
 const origin=new Vector3(...points[0]),u=new Vector3(...points[1]).sub(origin).normalize(),normal=new Vector3();
 for(let i=2;i<points.length;i++){normal.crossVectors(u,new Vector3(...points[i]).sub(origin));if(normal.length()>GEOMETRY_TOLERANCE)break;}
 if(normal.length()<=GEOMETRY_TOLERANCE)throw Error('The boundary must have a non-zero area; its corners cannot all lie on a line.');
 normal.normalize();
 if(points.some(p=>Math.abs(normal.dot(new Vector3(...p).sub(origin)))>GEOMETRY_TOLERANCE))throw Error('Mapping surface corners must remain planar. Put all corners in the same plane.');
 const v=normal.clone().cross(u).normalize(),xy=points.map(p=>{const d=new Vector3(...p).sub(origin);return [d.dot(u),d.dot(v)] as Point2;});
 for(let i=0;i<xy.length;i++)for(let j=i+1;j<xy.length;j++){
  if(j===i+1||i===0&&j===xy.length-1)continue;
  const a=xy[i],b=xy[(i+1)%xy.length],c=xy[j],d=xy[(j+1)%xy.length];
  const epsilon=GEOMETRY_TOLERANCE*Math.max(1,Math.hypot(b[0]-a[0],b[1]-a[1]),Math.hypot(d[0]-c[0],d[1]-c[1]));
  const sign=(n:number)=>Math.abs(n)<=epsilon?0:Math.sign(n),p=sign(cross(a,b,c)),q=sign(cross(a,b,d)),r=sign(cross(c,d,a)),s=sign(cross(c,d,b));
  if(p*q<0&&r*s<0||p===0&&onEdge(c,a,b)||q===0&&onEdge(d,a,b)||r===0&&onEdge(a,c,d)||s===0&&onEdge(b,c,d))throw Error('Boundary edges cross or touch. Enter the corners in order around the polygon.');
 }
 const area=Math.abs(xy.reduce((sum,p,i)=>{const q=xy[(i+1)%xy.length];return sum+p[0]*q[1]-q[0]*p[1];},0))/2;
 if(area<1e-8)throw Error('The receiver boundary must have a non-zero area.');
 return {origin:origin.toArray() as Vec3,u:u.toArray() as Vec3,v:v.toArray() as Vec3,normal:normal.toArray() as Vec3,xy,area,min:[Math.min(...xy.map(p=>p[0])),Math.min(...xy.map(p=>p[1]))],max:[Math.max(...xy.map(p=>p[0])),Math.max(...xy.map(p=>p[1]))]};
}
export function mappingWorldSamples(e: Entity): Vec3[] {
 const q=new Quaternion().setFromEuler(new Euler(...e.rotation.map(v=>v*Math.PI/180) as Vec3));
 return (e.samplingPoints||[]).map(p=>new Vector3(...p).applyQuaternion(q).add(new Vector3(...e.position)).toArray() as Vec3);
}

export interface MappingCell {
 key:string;
 sample:Vec3;
 pieces:Vec3[][];
 area:number;
 boundary:boolean;
 originalIndex?:number;
}
const area2=(polygon:Point2[])=>Math.abs(polygon.reduce((sum,p,i)=>{const q=polygon[(i+1)%polygon.length];return sum+p[0]*q[1]-q[0]*p[1]},0))/2;
function clipToSquare(polygon:Point2[],x0:number,y0:number,x1:number,y1:number):Point2[] {
 let result=polygon;
 for(const [axis,edge,sign] of [[0,x0,1],[0,x1,-1],[1,y0,1],[1,y1,-1]]){
  const next:Point2[]=[];
  for(let i=0;i<result.length;i++){
   const a=result[i],b=result[(i+1)%result.length],insideA=sign*(a[axis]-edge)>=-1e-12,insideB=sign*(b[axis]-edge)>=-1e-12;
   if(insideA)next.push(a);
   if(insideA!==insideB){const t=(edge-a[axis])/(b[axis]-a[axis]);const point:Point2=[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])];point[axis]=edge;next.push(point)}
  }
  result=next.filter((p,i)=>i===0||Math.hypot(p[0]-next[i-1][0],p[1]-next[i-1][1])>1e-12);
  if(!result.length)break;
 }
 return result;
}
export function mappingLocalCells(entity:Entity,preserveSamples=true):MappingCell[] {
 const spacing=entity.resolution??.5;
 if(!Number.isFinite(spacing)||spacing<.1||spacing>5)throw Error('Mapping spacing must be between 0.1 and 5 m.');
 const points=entity.polygon||[],shape=analyseMappingPolygon(points);
 const nativeXY=(entity.samplingGrid==='xy'||!entity.samplingGrid&&entity.samplingSource?.startsWith('Original EASE'))&&Math.abs(shape.normal[2])>1e-7;
 const origin=new Vector3(...shape.origin),u=new Vector3(...shape.u),v=new Vector3(...shape.v);
 const project=(point:Vec3):Point2=>{if(nativeXY)return [point[0],point[1]];const delta=new Vector3(...point).sub(origin);return [delta.dot(u),delta.dot(v)]};
 const lift=(point:Point2):Vec3=>nativeXY?[point[0],point[1],shape.origin[2]-(shape.normal[0]*(point[0]-shape.origin[0])+shape.normal[1]*(point[1]-shape.origin[1]))/shape.normal[2]]:origin.clone().addScaledVector(u,point[0]).addScaledVector(v,point[1]).toArray() as Vec3;
 const polygon=points.map(project),min:Point2=[Math.min(...polygon.map(p=>p[0])),Math.min(...polygon.map(p=>p[1]))],max:Point2=[Math.max(...polygon.map(p=>p[0])),Math.max(...polygon.map(p=>p[1]))];
 // Native EASE XY grids keep their original phase. Authored grids use metres
 // in the receiver's plane, anchored at the polygon bounds.
 const phase:Point2=nativeXY&&entity.samplingPoints?.length?project(entity.samplingPoints[0]):[min[0]+spacing/2,min[1]+spacing/2];
 const start=min.map((value,i)=>Math.floor((value-phase[i])/spacing+.5+1e-10));
 const end=max.map((value,i)=>Math.ceil((value-phase[i])/spacing+.5-1e-10));
 if((end[0]-start[0])*(end[1]-start[1])>MAX_MAPPING_SAMPLES)throw Error('This spacing produces too many demo grid samples. Increase spacing.');
 const originals=new Map<string,{index:number;point:Vec3}>();
 if(preserveSamples)(entity.samplingPoints||[]).forEach((point,index)=>{const p=project(point),key=p.map((value,i)=>Math.floor((value-phase[i])/spacing+.5+1e-10)).join(':');if(!originals.has(key))originals.set(key,{index,point})});
 const triangles=mappingTriangles(entity).map(world=>{
  const xy=world.map(project),[a,b,c]=xy;
  const denominator=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  const liftTriangle=(point:Point2):Vec3=>{const u=((point[0]-a[0])*(c[1]-a[1])-(point[1]-a[1])*(c[0]-a[0]))/denominator,v=((b[0]-a[0])*(point[1]-a[1])-(b[1]-a[1])*(point[0]-a[0]))/denominator;return world[0].map((value,i)=>value+u*(world[1][i]-value)+v*(world[2][i]-value)) as Vec3};
  return {xy,lift:liftTriangle};
 }),cells:MappingCell[]=[];
 for(let row=start[1];row<end[1];row++)for(let col=start[0];col<end[0];col++){
  const center:Point2=[phase[0]+col*spacing,phase[1]+row*spacing],x0=center[0]-spacing/2,y0=center[1]-spacing/2;
  const records=triangles.map(triangle=>({triangle,xy:clipToSquare(triangle.xy,x0,y0,x0+spacing,y0+spacing)})).filter(piece=>piece.xy.length>=3&&area2(piece.xy)>1e-12);
  if(!records.length)continue;
  const pieces=records.map(record=>record.xy.map(record.triangle.lift)),area=pieces.reduce((sum,piece)=>sum+polygonArea(piece),0),key=col+':'+row,original=originals.get(key);
  const largest=records.reduce((a,b)=>area2(a.xy)>=area2(b.xy)?a:b),containing=records.find(record=>pointInMappingPolygon(center,record.xy));
  const interior:Point2=largest.xy.reduce((sum,p)=>[sum[0]+p[0]/largest.xy.length,sum[1]+p[1]/largest.xy.length] as Point2,[0,0] as Point2);
  // Barycentric lifting preserves the original triangles, including tiny CAD
  // rounding differences in nominally planar imported quadrilaterals.
  const validOriginal=original&&records.some(record=>pointInMappingPolygon(project(original.point),record.xy))?original:undefined;
  const sample=validOriginal?.point||(containing?containing.triangle.lift(center):largest.triangle.lift(interior));
  cells.push({key,sample,pieces,area,boundary:records.reduce((sum,record)=>sum+area2(record.xy),0)<spacing*spacing*(1-1e-8),originalIndex:validOriginal?.index});
 }
 return cells.sort((a,b)=>(a.originalIndex??Infinity)-(b.originalIndex??Infinity));
}
export function mappingTriangles(entity:Entity):Vec3[][] {
 const points=entity.polygon||[],shape=analyseMappingPolygon(points),holes=entity.mappingHoles||[];if(!holes.length)return faceTriangles(points).map(indices=>indices.map(i=>points[i]));
 if(holes.length>100||holes.flat().length>2000)throw Error('Use at most 100 exclusion loops and 2,000 exclusion vertices.');
 const project=(p:Vec3):Point2=>{const d=p.map((n,i)=>n-shape.origin[i]);return[d.reduce((s,n,i)=>s+n*shape.u[i],0),d.reduce((s,n,i)=>s+n*shape.v[i],0)]};
 const loops=holes.map(hole=>{analyseMappingPolygon(hole);if(hole.some(p=>Math.abs(p.reduce((s,n,i)=>s+(n-shape.origin[i])*shape.normal[i],0))>GEOMETRY_TOLERANCE))throw Error('Exclusion loops must lie in the receiver plane.');return hole.map(project)});
 const intersects=(a:Point2,b:Point2,c:Point2,d:Point2)=>{const x=cross(a,b,c),y=cross(a,b,d),u=cross(c,d,a),v=cross(c,d,b);return x*y<0&&u*v<0||onEdge(a,c,d)||onEdge(b,c,d)||onEdge(c,a,b)||onEdge(d,a,b)};
 const edgesCross=(a:Point2[],b:Point2[])=>a.some((p,i)=>b.some((q,j)=>intersects(p,a[(i+1)%a.length],q,b[(j+1)%b.length])));
 for(let i=0;i<loops.length;i++){if(loops[i].some(p=>!pointInMappingPolygon(p,shape.xy))||edgesCross(loops[i],shape.xy))throw Error('Keep each exclusion strictly inside the outer boundary.');for(let j=0;j<i;j++)if(edgesCross(loops[i],loops[j])||pointInMappingPolygon(loops[i][0],loops[j])||pointInMappingPolygon(loops[j][0],loops[i]))throw Error('Exclusion loops must not touch or overlap.');}
 const all=[...points,...holes.flat()],indices=ShapeUtils.triangulateShape(shape.xy.map(p=>new Vector2(...p)),loops.map(loop=>loop.map(p=>new Vector2(...p))));return indices.map(triangle=>triangle.map(i=>all[i]));
}
const cellCache=new WeakMap<Entity,{key:string;cells:MappingCell[]}>();
export function mappingWorldCells(entity:Entity):MappingCell[] {
 const key=JSON.stringify([entity.polygon,entity.mappingHoles,entity.position,entity.rotation,entity.resolution,entity.samplingGrid,entity.samplingSource,entity.samplingPoints]),cached=cellCache.get(entity);
 if(cached?.key===key)return cached.cells;
 const q=new Quaternion().setFromEuler(new Euler(...entity.rotation.map(value=>value*Math.PI/180) as Vec3));
 const world=(p:Vec3)=>new Vector3(...p).applyQuaternion(q).add(new Vector3(...entity.position)).toArray() as Vec3;
 const cells=mappingLocalCells(entity).map(cell=>({...cell,sample:world(cell.sample),pieces:cell.pieces.map(piece=>piece.map(world))}));
 cellCache.set(entity,{key,cells});return cells;
}
export const mappingCellCount=(entity:Entity)=>mappingWorldCells(entity).length;
export function regenerateMapping(entity:Entity) {
 const cells=mappingLocalCells({...entity,samplingGrid:'plane',samplingPoints:[]},false);
 if(!cells.length)throw Error('No sampling cells intersect this boundary.');
 entity.samplingGrid='plane';entity.samplingPoints=cells.map(cell=>cell.sample);entity.area=cells.reduce((sum,cell)=>sum+cell.area,0);entity.samplingSource='Edited in prototype · intersecting grid cells clipped to polygon';
}
