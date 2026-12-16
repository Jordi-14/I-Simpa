import {initialProject,upgradeProject,type Project,type Vec3,clone} from './domain';
import {worldPoints} from './geometry';
import {createStudy,assetFromBytes,newIdentity,now,type Study} from './study-model';
import {strToU8} from 'fflate';
export function demoDxf(project:Project,revised=false){
 const group=(code:number,value:string|number)=>code+'\n'+value+'\n';let text=group(0,'SECTION')+group(2,'HEADER')+group(9,'$ACADVER')+group(1,'AC1015')+group(9,'$INSUNITS')+group(70,6)+group(0,'ENDSEC')+group(0,'SECTION')+group(2,'ENTITIES');
 const physical=project.entities.filter(e=>e.kind==='surface'),panel=physical.find(e=>e.geometryRole==='panel');
 const add=(handle:string,layer:string,points:Vec3[])=>{if(points.length<=4){const p=[...points];if(p.length===3)p.push(p[2]);text+=group(0,'3DFACE')+group(5,handle)+group(8,layer);p.forEach((v,i)=>v.forEach((n,axis)=>text+=group(10+axis*10+i,n)));}else{text+=group(0,'POLYLINE')+group(5,handle)+group(8,layer)+group(66,1)+group(70,9);points.forEach(p=>{text+=group(0,'VERTEX')+group(8,layer)+group(70,32)+group(10,p[0])+group(20,p[1])+group(30,p[2]);});text+=group(0,'SEQEND');}};
 for(const e of physical){const points=worldPoints(e).map(p=>revised&&e.id===panel?.id?p.map((v,i)=>v+(i===0?.4:i===2?.1:0)) as Vec3:p);add(e.cad?.key||e.id.replace(/^cad-/,''),e.cad?.layer||e.layer.replaceAll('/','_'),points);}
 if(revised)add('CAFE123','New reflector',[[0,7,4.5],[1.6,7,4.5],[1.6,8,4.5],[0,8,4.5]]);
 return text+group(0,'ENDSEC')+group(0,'EOF');
}
export async function lifecycleDemoStudy():Promise<Study>{
 const project=upgradeProject(initialProject());project.name='Laboratori · lifecycle demo';project.scenario='Baseline';const sourceId=newIdentity('cad-source');
 for(const e of project.entities.filter(e=>e.kind==='surface'))e.cad={sourceId,key:e.id.replace(/^cad-/,''),layer:e.layer.replaceAll('/','_'),revision:'',entityType:worldPoints(e).length<=4?'3DFACE':'POLYLINE'};
 const asset=await assetFromBytes('Laboratori lifecycle baseline.dxf','cad',strToU8(demoDxf(project)));project.entities.filter(e=>e.cad).forEach(e=>e.cad!.revision=asset.sha256);
 project.cadSources=[{id:sourceId,name:asset.name,assetId:asset.id,sha256:asset.sha256,units:'m',version:'AC1015',importedAt:now()}];
 const study=createStudy(project);study.assets=[asset];study.origin={description:'Interactive lifecycle example using the existing EASE theatre geometry; all calculations remain synthetic.'};return study;
}
