import {Vector3,Euler} from 'three';
import type {Entity,Project,Vec3} from './domain';
import {analyseGeometry,pointInSpace,worldPoints,polygonNormal,polygonArea,setWorldPoints} from './geometry';
export interface ReceiverDefinition {description:string;pattern:'omni'|'cardioid'|'figure8';orientation:'vector'|'point'|'linked';direction:Vec3;point:Vec3;targetId?:string}
export interface SceneBinding {kind:'mapping'|'fitting';faceIds:string[];offset:number;inside?:Vec3}
export const defaultReceiver=():ReceiverDefinition=>({description:'',pattern:'omni',orientation:'vector',direction:[1,0,0],point:[0,0,0]});
const vector=(v:unknown)=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);
export function validateAcousticLinks(e:Entity){
 const r=e.receiver;if(r&&(!['omni','cardioid','figure8'].includes(r.pattern)||!['vector','point','linked'].includes(r.orientation)||typeof r.description!=='string'||!vector(r.direction)||!vector(r.point)||(r.targetId!==undefined&&typeof r.targetId!=='string')))throw Error('Invalid receiver orientation/directivity definition.');
 const b=e.binding;if(b&&(!['mapping','fitting'].includes(b.kind)||!Array.isArray(b.faceIds)||!b.faceIds.length||b.faceIds.some(id=>typeof id!=='string')||new Set(b.faceIds).size!==b.faceIds.length||!Number.isFinite(b.offset)||(b.inside!==undefined&&!vector(b.inside))||b.kind==='mapping'&&(e.kind!=='mapping'||b.faceIds.length!==1)||b.kind==='fitting'&&e.kind!=='volume'))throw Error('Invalid scene-bound object definition.');
}
export function receiverDirection(e:Entity,p:Project):Vec3|null {
 const r=e.receiver||defaultReceiver();let v:Vector3;
 if(r.orientation==='vector')v=new Vector3(...r.direction).applyEuler(new Euler(...e.rotation.map(v=>v*Math.PI/180) as Vec3));else{const target=r.orientation==='linked'?p.entities.find(target=>target.id===r.targetId):undefined,points=target&&(target.kind==='surface'||target.kind==='mapping')?worldPoints(target):[];const point=r.orientation==='linked'?(points.length?points.reduce((sum,v)=>sum.map((n,i)=>n+v[i]/points.length) as Vec3,[0,0,0] as Vec3):target?.position):r.point;if(!point)return null;v=new Vector3(...point).sub(new Vector3(...e.position));}
 return v.length()>1e-8?v.normalize().toArray() as Vec3:null;
}
export function bindingGeometry(p:Project,ids:string[]){const index=new Map(p.entities.map(e=>[e.id,e])),faces=ids.map(id=>index.get(id));if(faces.some(e=>!e||e.kind!=='surface'))throw Error('Some bound surfaces are missing. Rebind the object or keep its last geometry as independent.');return analyseGeometry({...p,entities:faces as Entity[]});}
export function bindingProblem(e:Entity,p:Project):string|null {
 const b=e.binding;if(!b)return null;if(b.kind==='mapping'&&e.mappingHoles?.length)return 'Detach this receiver before editing exclusion loops; rebind only after removing independent exclusions.';
 if(b.faceIds.some(id=>!p.entities.some(f=>f.id===id&&f.kind==='surface')))return 'Bound surfaces are missing. Rebind or detach while retaining the last geometry.';
 if(b.kind==='fitting'){try{const report=bindingGeometry(p,b.faceIds);if(report.status!=='closed'||report.spaces.length!==1)return 'The fitting-zone boundary must enclose one volume.';if(!b.inside||!pointInSpace(b.inside,report.spaces[0],p))return 'The fitting-zone inside point is outside its boundary.';}catch(e){return (e as Error).message}}
 return null;
}
export function synchronizeBindings(p:Project){const index=new Map(p.entities.map(e=>[e.id,e]));for(const e of p.entities){if(!e.binding||bindingProblem(e,p))continue;const b=e.binding;if(b.kind==='mapping'){const face=p.entities.find(f=>f.id===b.faceIds[0])!,points=worldPoints(face),normal=polygonNormal(points).normalize();e.position=[0,0,0];e.rotation=[0,0,0];setWorldPoints(e,points.map(v=>v.map((n,i)=>n+normal.getComponent(i)*b.offset) as Vec3));e.floorReference=face.id;e.area=polygonArea(points);}else{const report=bindingGeometry(p,b.faceIds),space=report.spaces[0];e.position=[...b.inside!];e.rotation=[0,0,0];e.size=space.max.map((v,i)=>v-space.min[i]) as Vec3;e.zoneHull=b.faceIds.map(id=>worldPoints(index.get(id)!).map(point=>point.map((n,i)=>n-e.position[i]) as Vec3));}}}
