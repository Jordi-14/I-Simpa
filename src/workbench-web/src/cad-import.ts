import DxfParser from 'dxf-parser';
import {Matrix4,Vector3} from 'three';
import {worldPoints,polygonArea,polygonNormal,setWorldPoints,analyseGeometry,stableHash} from './geometry';
import {clone,type Entity,type Project,type Vec3} from './domain';
import {newIdentity,now,type StudyAsset} from './study-model';

type Point={x:number;y:number;z?:number};
interface RawEntity {type:string;handle?:string;layer?:string;colorIndex?:number;vertices?:Vertex[];position?:Point;name?:string;rotation?:number;xScale?:number;yScale?:number;zScale?:number;columnCount?:number;rowCount?:number;extrusionDirection?:Point;shape?:boolean;is3dPolyline?:boolean;isPolyfaceMesh?:boolean;includesCurveFitVertices?:boolean;includesSplineFitVertices?:boolean}
interface Vertex extends Point {handle?:string;faceA?:number;faceB?:number;faceC?:number;faceD?:number;threeDPolylineMesh?:boolean;polyfaceMeshVertex?:boolean}
export interface CadFace {key:string;stableId:boolean;name:string;layer:string;points:Vec3[];type:string;color?:number}
export interface CadDocument {faces:CadFace[];version:string;declaredUnits:string;units:string;scale:number;missingUnits:boolean;omitted:{type:string;layer:string;count:number;reason:string}[];warnings:string[];bounds:{min:Vec3;max:Vec3};collisions:string[];offset?:Vec3;axisUp?:'z'|'y'}
export const CAD_UNITS:{id:string;name:string;scale:number;code:number}[]=[{id:'m',name:'Metres',scale:1,code:6},{id:'mm',name:'Millimetres',scale:.001,code:4},{id:'cm',name:'Centimetres',scale:.01,code:5},{id:'ft',name:'Feet',scale:.3048,code:2},{id:'in',name:'Inches',scale:.0254,code:1}];
export const faceSignature=(points:Vec3[])=>points.map(p=>p.map(v=>Math.round(v/1e-5)).join(',')).sort().join('|');
const vector=(p?:Point)=>new Vector3(p?.x??0,p?.y??0,p?.z??0);
function ocs(p?:Point){const n=p?vector(p):new Vector3(0,0,1);if(n.length()<1e-10)throw Error('A block has an invalid extrusion axis.');n.normalize();const x=(Math.abs(n.x)<1/64&&Math.abs(n.y)<1/64?new Vector3(0,1,0):new Vector3(0,0,1)).cross(n).normalize(),y=n.clone().cross(x).normalize();return new Matrix4().makeBasis(x,y,n);}
export function readDxf(text:string,unitOverride=''):CadDocument {
 if(text.startsWith('AutoCAD Binary DXF'))throw Error('Binary DXF is not supported by the browser reader. Export an ASCII DXF with 3D faces or polyface meshes.');
 if(text.length>20*1024*1024)throw Error('Use a DXF up to 20 MB in this browser prototype.');
 const lines=text.replace(/^\uFEFF/,'').split(/\r\n|\r|\n/);while(lines.at(-1)==='')lines.pop();if(lines.length%2)throw Error('Malformed DXF group pairs.');
 const raw:{type:string;layer:string;handle?:string}[]=[],supported=new Set(['3DFACE','POLYLINE','INSERT','VERTEX','SEQEND','BLOCK','ENDBLK']);let section='',record:{type:string;layer:string;handle?:string}|null=null;
 for(let i=0;i<lines.length;i+=2){const code=Number(lines[i].trim()),value=lines[i+1].trim();if(!Number.isInteger(code))throw Error('Invalid DXF group code.');if(code===0){if(record&&['ENTITIES','BLOCKS'].includes(section))raw.push(record);record={type:value,layer:'0'};if(value==='ENDSEC')section='';}else if(code===2&&record?.type==='SECTION')section=value;else if(code===8&&record)record.layer=value;else if(code===5&&record)record.handle=value;}
 const physical=raw.filter(e=>['3DFACE','POLYLINE','INSERT'].includes(e.type)),completeHandles=physical.every(e=>!!e.handle),warnings:string[]=[],omitted:CadDocument['omitted']=[];
 const omit=(type:string,layer:string,reason:string,count=1)=>{const old=omitted.find(o=>o.type===type&&o.layer===layer&&o.reason===reason);if(old)old.count+=count;else omitted.push({type,layer,count,reason});};
 raw.filter(e=>!supported.has(e.type)&&!['SECTION','ENDSEC'].includes(e.type)).forEach(e=>omit(e.type,e.layer,'Entity type is outside the supported 3D-surface subset.'));
 if(!completeHandles)warnings.push('Some CAD handles are missing. Automatic generated parser handles are ignored; geometric evidence or manual correspondence is required.');
 const parsed=new DxfParser().parseSync(text) as unknown as {header:Record<string,unknown>;entities:RawEntity[];blocks:Record<string,{position?:Point;entities:RawEntity[];type?:number}>;tables?:{layer?:{layers:Record<string,{colorIndex?:number}>}}};
 if(!parsed?.entities)throw Error('The DXF has no readable entities.');const version=String(parsed.header?.$ACADVER||'Unspecified');
 if(!['AC1009','AC1012','AC1014','AC1015','AC1018','AC1021','AC1024','AC1027','AC1032'].includes(version))throw Error('Unsupported or missing DXF version: '+version+'. Use an ASCII DXF from R12 through 2018.');
 const declared=CAD_UNITS.find(u=>u.code===Number(parsed.header?.$INSUNITS)),unit=CAD_UNITS.find(u=>u.id===unitOverride)||declared||CAD_UNITS[0];
 const faces:CadFace[]=[],keys=new Set<string>(),collisions:string[]=[];
 const add=(entity:RawEntity,points:Point[],matrix:Matrix4,path:string[],suffix='',stable=completeHandles)=>{
  const key=[...path,entity.handle||'missing',suffix].filter(Boolean).join('/'),layer=entity.layer||'0';let world=points.map(p=>vector(p).applyMatrix4(matrix).multiplyScalar(unit.scale).toArray() as Vec3);
  world=world.filter((p,i)=>!i||p.some((v,j)=>Math.abs(v-world[i-1][j])>1e-9));if(world.length>3&&world[0].every((v,j)=>Math.abs(v-world.at(-1)![j])<1e-9))world.pop();
  if(matrix.determinant()<0)world.reverse();
  const normal=polygonNormal(world).normalize();if(world.length<3||world.length>1000||world.some(p=>p.some(v=>!Number.isFinite(v)||Math.abs(v)>1e9))||polygonArea(world)<1e-8||world.some(p=>Math.abs(normal.dot(new Vector3(...p).sub(new Vector3(...world[0]))))>1e-5)){omit(entity.type,layer,'Degenerate, non-planar, over-budget or out-of-range surface.');return;}
  const identity=stable?key:'geometry-'+stableHash(faceSignature(world));if(keys.has(identity))collisions.push(identity);keys.add(identity);
  faces.push({key:identity,stableId:stable,name:layer+' · '+(entity.handle||faces.length+1)+(suffix?' / '+suffix:''),layer,points:world,type:entity.type,color:parsed.tables?.layer?.layers[layer]?.colorIndex!==undefined?Math.abs(parsed.tables.layer.layers[layer].colorIndex!):entity.colorIndex!==undefined?Math.abs(entity.colorIndex):undefined});
 };
 const walk=(entities:RawEntity[],matrix:Matrix4,path:string[],stack:string[],inheritedLayer='0')=>{
  if(stack.length>16)throw Error('Block nesting exceeds 16 levels.');
  for(const raw of entities){const entity={...raw,layer:!raw.layer||raw.layer==='0'?inheritedLayer:raw.layer};
   if(faces.length>5000)throw Error('This prototype supports up to 5,000 geometry faces.');
   if(entity.type==='INSERT'){
    const name=entity.name||'',block=parsed.blocks?.[name];if(!block||stack.includes(name)){omit('INSERT',entity.layer,'Missing, external or cyclic block: '+name);continue;}
    if((entity.columnCount||1)!==1||(entity.rowCount||1)!==1){omit('INSERT',entity.layer,'Array inserts require expansion in CAD.');continue;}
    const basis=ocs(entity.extrusionDirection),position=vector(entity.position).applyMatrix4(basis),scale=[entity.xScale??1,entity.yScale??1,entity.zScale??1];if(scale.some(v=>!Number.isFinite(v)||Math.abs(v)<1e-12)){omit('INSERT',entity.layer,'Invalid block scale.');continue;}
    const transform=new Matrix4().makeTranslation(...position.toArray()).multiply(basis).multiply(new Matrix4().makeRotationZ((entity.rotation||0)*Math.PI/180)).multiply(new Matrix4().makeScale(scale[0],scale[1],scale[2])).multiply(new Matrix4().makeTranslation(...vector(block.position).negate().toArray()));
    walk(block.entities,matrix.clone().multiply(transform),[...path,entity.handle||'missing-insert'],[...stack,name],entity.layer);
   }else if(entity.type==='3DFACE')add(entity,(entity.vertices||[]).filter(v=>typeof v.x==='number'||typeof v.y==='number'||typeof v.z==='number').slice(0,4),matrix,path);
   else if(entity.type==='POLYLINE'){
    if(entity.isPolyfaceMesh){const vertices=(entity.vertices||[]).filter(v=>v.threeDPolylineMesh),records=(entity.vertices||[]).filter(v=>v.faceA!==undefined);for(const [index,face]of records.entries()){const ids=[face.faceA,face.faceB,face.faceC,face.faceD].filter((v):v is number=>!!v).map(v=>Math.abs(v)-1);if(ids.length<3||ids.some(i=>!vertices[i])){omit('POLYLINE',entity.layer,'Invalid polyface indices.');continue;}add(entity,ids.map(i=>vertices[i]),matrix,path,face.handle||'face-'+index,completeHandles&&!!face.handle);}}
    else if(entity.is3dPolyline&&entity.shape&&!entity.includesCurveFitVertices&&!entity.includesSplineFitVertices)add(entity,entity.vertices||[],matrix,path);
    else omit('POLYLINE',entity.layer,'Only closed planar 3D polylines and polyface meshes become acoustic surfaces.');
   }
  }
 };
 walk(parsed.entities,new Matrix4(),[],[]);
 if(!faces.length)throw Error('No usable 3D surfaces were found. Lines, curves, solids and 2D drawings are not automatically converted to a room.');
 const all=faces.flatMap(f=>f.points),min=[0,1,2].map(i=>Math.min(...all.map(p=>p[i]))) as Vec3,max=[0,1,2].map(i=>Math.max(...all.map(p=>p[i]))) as Vec3;
 if(collisions.length)warnings.push('Duplicate CAD surface identities require explicit correspondence; they will not be matched automatically.');
 return{faces,version,declaredUnits:declared?.id||'',units:unit.id,scale:unit.scale,missingUnits:!declared&&!unitOverride,omitted,warnings,bounds:{min,max},collisions};
}
export function transformCad(document:CadDocument,offset:Vec3=[0,0,0],axisUp:'z'|'y'='z'):CadDocument{
 if(offset.some(v=>!Number.isFinite(v)||Math.abs(v)>1e9))throw Error('Use finite CAD offsets in metres, within ±1 billion.');
 const faces=document.faces.map(face=>({...face,points:face.points.map(point=>{const p=axisUp==='y'?[point[0],-point[2],point[1]]:point;return p.map((v,i)=>v+offset[i]) as Vec3})})),all=faces.flatMap(f=>f.points);
 return{...document,faces,offset:[...offset],axisUp,bounds:{min:[0,1,2].map(i=>Math.min(...all.map(p=>p[i]))) as Vec3,max:[0,1,2].map(i=>Math.max(...all.map(p=>p[i]))) as Vec3}};
}

export interface CadMatch {face:CadFace;oldId?:string;parentIds?:string[];group?:string;rearMaterial?:string;status:'unchanged'|'changed'|'new'|'ambiguous';evidence:string;candidates:string[];material:string;role:'boundary'|'panel';acknowledged:boolean}
export interface CadReview {baseKey:string;sourceId:string;document:CadDocument;rows:CadMatch[];removed:Entity[];mode:'import'|'update';replaceAll?:boolean}
const unchanged=(e:Entity,face:CadFace)=>!e.locallyEdited&&faceSignature(worldPoints(e))===faceSignature(face.points)&&polygonNormal(worldPoints(e)).normalize().dot(polygonNormal(face.points).normalize())>1-1e-7;
export function stageCad(project:Project,document:CadDocument,mode:'import'|'update',sourceId:string,replaceAll=false):CadReview{
 const previous=project.entities.filter(e=>e.kind==='surface'&&(replaceAll||mode==='update'&&e.cad?.sourceId===sourceId));
 const byKey=new Map<string,Entity[]>(),byShape=new Map<string,Entity[]>();for(const e of previous){const key=e.cad?.key||'';if(e.cad?.sourceId===sourceId)byKey.set(key,[...(byKey.get(key)||[]),e]);const shape=faceSignature(worldPoints(e));byShape.set(shape,[...(byShape.get(shape)||[]),e]);}
 const reserved=new Set(document.faces.flatMap(face=>{const candidates=face.stableId&&!document.collisions.includes(face.key)?byKey.get(face.key)||[]:[];return candidates.length===1?[candidates[0].id]:[]})),newShapes=new Map<string,number>();document.faces.forEach(face=>{const signature=faceSignature(face.points);newShapes.set(signature,(newShapes.get(signature)||0)+1)});
 const used=new Set<string>();const rows=document.faces.map(face=>{
  const exact=byShape.get(faceSignature(face.points))||[],identified=face.stableId&&!document.collisions.includes(face.key)?byKey.get(face.key)||[]:[];
  const candidates=identified.length?identified:exact.filter(e=>!reserved.has(e.id));const uniqueFallback=(newShapes.get(faceSignature(face.points))||0)===1;const old=candidates.length===1&&!used.has(candidates[0].id)&&(identified.length>0||uniqueFallback)?candidates[0]:undefined;if(old)used.add(old.id);
  return{face,oldId:old?.id,status:old?unchanged(old,face)?'unchanged':'changed':candidates.length||document.collisions.includes(face.key)?'ambiguous':'new',evidence:old?old.locallyEdited?'Incoming CAD replaces a local geometry edit; review this explicitly.':identified.length?'Same source-scoped CAD identity; geometry and orientation checked.':'Exact unique boundary geometry; orientation checked.':candidates.length?'More than one correspondence, or an already claimed face.':'No verified prior identity or boundary match.',candidates:candidates.map(e=>e.id),material:old?.material||'unassigned',role:old?.geometryRole||'boundary',acknowledged:!!old&&unchanged(old,face)} as CadMatch;
 });
 return{baseKey:JSON.stringify(project),sourceId,document,rows,removed:previous.filter(e=>!used.has(e.id)),mode,replaceAll};
}
export function applyCad(project:Project,review:CadReview,asset:StudyAsset,defaultMaterial='unassigned',preview=false):Project{
 if(JSON.stringify(project)!==review.baseKey)throw Error('The project changed after this preview. Reload the CAD file and review it again.');
 if(review.document.missingUnits)throw Error('Confirm the CAD units before applying.');
 if(review.rows.some(r=>r.status==='ambiguous'&&!r.acknowledged||r.status==='changed'&&!r.acknowledged))throw Error('Review changed and ambiguous correspondence before applying.');
 const retained=new Set<string>(),next=clone(project),oldFaces=project.entities.filter(e=>e.kind==='surface'&&(review.replaceAll||e.cad?.sourceId===review.sourceId)),removed=new Set(oldFaces.map(e=>e.id)),lineage=new Map<string,string[]>();
 const faces=review.rows.map(row=>{const old=row.oldId?oldFaces.find(e=>e.id===row.oldId):undefined,parents=(row.parentIds||[]).map(id=>{const parent=oldFaces.find(e=>e.id===id);if(!parent)throw Error('A parent surface is not in this CAD source.');return parent;});if(row.oldId&&!old)throw Error('A correspondence points outside the selected CAD source.');if(parents.length&&(!row.acknowledged||!row.material))throw Error('Confirm split/merge lineage and explicitly resolve the material.');if(parents.length&&row.role==='panel'&&new Set(parents.map(p=>p.rearMaterial||p.material)).size>1&&!row.rearMaterial)throw Error('Explicitly resolve conflicting rear finishes for the merged panel.');if(old){if(retained.has(old.id))throw Error('A prior identity cannot be claimed twice. Use explicit parent lineage for a split.');retained.add(old.id);if(!preview&&old.locked&&(!unchanged(old,row.face)||row.material!==old.material||row.role!==old.geometryRole||row.rearMaterial!==undefined&&row.rearMaterial!==(old.rearMaterial||old.material)))throw Error('Unlock affected CAD surfaces before replacing their geometry or assignments.');}const template=old||parents[0],e:Entity=template?clone(template):{id:newIdentity('surface'),name:row.face.name,kind:'surface',position:[0,0,0],rotation:[0,0,0],visible:true,enabled:true,locked:false,geometryProtected:true,layer:row.face.layer};if(!old)e.id=newIdentity('surface');if(parents.length)e.name=row.face.name;setWorldPoints(e,row.face.points);e.locallyEdited=false;e.material=(row.material||'unassigned')==='unassigned'&&!template?defaultMaterial:row.material||'unassigned';e.geometryRole=row.role;if(row.group!==undefined)e.layer=row.group;if(row.rearMaterial)e.rearMaterial=row.rearMaterial;e.cadColorIndex=row.face.color??template?.cadColorIndex??7;e.cad={sourceId:review.sourceId,key:row.face.key,layer:row.face.layer,revision:asset.sha256,entityType:row.face.type,...(parents.length?{parentEntityIds:parents.map(p=>p.id)}:{})};for(const parent of parents)lineage.set(parent.id,[...(lineage.get(parent.id)||[]),e.id]);return e;});
 next.entities=[...next.entities.filter(e=>!removed.has(e.id)),...faces];
 const retired=[...removed].filter(id=>!retained.has(id));if(!preview&&oldFaces.some(e=>retired.includes(e.id)&&e.locked))throw Error('Unlock surfaces that would be removed or replaced by a split/merge.');next.sets.forEach(set=>{set.ids=[...new Set(set.ids.flatMap(id=>lineage.get(id)||[id]))];const missing=set.ids.filter(id=>retired.includes(id));if(missing.length)(next.unresolvedReferences||=[]).push({id:newIdentity('reference'),type:'selection',targetId:set.id,missingIds:missing,message:'Saved selection “'+set.name+'” contains removed CAD surfaces; '+missing.length+' membership(s) retained for review.',ids:missing});});
 next.entities.filter(e=>e.binding).forEach(e=>{if(e.binding!.kind==='fitting')e.binding!.faceIds=[...new Set(e.binding!.faceIds.flatMap(id=>lineage.get(id)||[id]))];const missing=e.binding!.faceIds.filter(id=>!next.entities.some(f=>f.id===id&&f.kind==='surface'));if(missing.length)(next.unresolvedReferences||=[]).push({id:newIdentity('reference'),type:'binding',targetId:e.id,missingIds:missing,message:e.name+' has missing scene-bound surfaces. Its last region geometry is retained for review.',ids:[e.id]});});
 next.entities.filter(e=>e.kind==='mapping'&&e.floorReference&&retired.includes(e.floorReference)).forEach(e=>(next.unresolvedReferences||=[]).push({id:newIdentity('reference'),type:'mapping',targetId:e.id,missingIds:[e.floorReference!],message:e.name+' refers to a removed or split/merged surface. Its world geometry was kept.',ids:[e.id]}));
 const source={id:review.sourceId,name:asset.name,assetId:asset.id,sha256:asset.sha256,units:review.document.units,version:review.document.version,importedAt:now(),offset:review.document.offset,axisUp:review.document.axisUp};next.cadSources=[...(next.cadSources||[]).filter(s=>s.id!==source.id),source];
 const report={id:newIdentity('geometry-update'),at:now(),filename:asset.name,assetId:asset.id,summary:{unchanged:review.rows.filter(r=>r.status==='unchanged').length,changed:review.rows.filter(r=>r.status==='changed').length,new:review.rows.filter(r=>r.status==='new').length,removed:retired.length,splitMerge:review.rows.filter(r=>r.parentIds?.length).length},details:review.rows.map(r=>({key:r.face.key,oldId:r.oldId,parentIds:r.parentIds,status:r.status,evidence:r.evidence,material:r.material,role:r.role})),previousGeometry:oldFaces};next.geometryUpdates=[...(next.geometryUpdates||[]),report];
 const beforeSpaces=analyseGeometry(project).spaces,afterSpaces=analyseGeometry(next).spaces,unmatched:typeof beforeSpaces=[];
 for(const old of beforeSpaces){const properties=project.room?.spaces[old.id];if(!properties||afterSpaces.some(s=>s.id===old.id))continue;const mapped=new Set(old.faceIds.flatMap(id=>lineage.get(id)||(next.entities.some(e=>e.id===id)?[id]:[]))),matches=afterSpaces.filter(s=>s.faceIds.length===mapped.size&&s.faceIds.every(id=>mapped.has(id)));if(matches.length===1){next.room!.spaces[matches[0].id]=clone(properties)}else unmatched.push(old);}
 if(unmatched.length){const targets=afterSpaces.length?afterSpaces.map(s=>s.id):[undefined];for(const targetId of targets)(next.unresolvedReferences||=[]).push({id:newIdentity('space-review'),type:'space',targetId,missingIds:unmatched.map(s=>s.id),message:'Prior Space names/noise require review after this topology change. No conflicting spectra were averaged.',ids:targetId?afterSpaces.find(s=>s.id===targetId)!.faceIds:[]});}
 const all=next.entities.filter(e=>e.kind==='surface').flatMap(worldPoints);if(all.length){next.origin=[0,1,2].map(i=>Math.min(...all.map(p=>p[i]))) as Vec3;next.dimensions=[0,1,2].map(i=>Math.max(.1,Math.max(...all.map(p=>p[i]))-next.origin![i])) as Vec3;}
 return next;
}
