import type {Entity,Project,Vec3} from './domain';
import {THIRD_OCTAVE_BANDS} from './bands';
export function createTwoShoeboxProject():Project {
 const entities:Entity[]=[];
 function room(prefix:string,x:number,length:number,width:number,height:number){
  const X=x+length;
  const faces:Vec3[][]=[[[x,0,0],[X,0,0],[X,width,0],[x,width,0]],[[x,0,height],[X,0,height],[X,width,height],[x,width,height]],[[x,0,0],[X,0,0],[X,0,height],[x,0,height]],[[x,width,0],[X,width,0],[X,width,height],[x,width,height]],[[x,0,0],[x,width,0],[x,width,height],[x,0,height]],[[X,0,0],[X,width,0],[X,width,height],[X,0,height]]];
  faces.forEach((polygon,i)=>entities.push({id:prefix+'-face-'+i,name:prefix+' · '+['Floor','Ceiling','Front wall','Back wall','Left wall','Right wall'][i],kind:'surface',position:[0,0,0],rotation:[0,0,0],polygon,layer:prefix,visible:true,enabled:true,locked:false,geometryProtected:true,geometryRole:'boundary',role:i===0?'floor':i===1?'roof':'wall',material:i===0?'wood':'plaster'}));
  entities.push({id:prefix+'-source',name:prefix+' source',kind:'source',position:[x+1,1,1.5],rotation:[0,0,0],layer:'Sound system / '+prefix,power:90,visible:true,enabled:true,locked:false});
  entities.push({id:prefix+'-receiver',name:prefix+' receiver',kind:'receiver',position:[x+length/2,width/2,1.2],rotation:[0,0,0],layer:'Listening positions / '+prefix,visible:true,enabled:true,locked:false});
 }
 room('Box A',0,6,4,3);room('Box B',8,4,3,2.5);
 return {schema:2,receiverModelVersion:2,name:'Two shoebox rooms',scenario:'Baseline',origin:[0,0,0],dimensions:[12,4,3],entities,sets:[],room:{noise:THIRD_OCTAVE_BANDS.map(()=>30),spaces:{}},settings:{method:'SPPS',particles:100000,duration:2,bands:[...THIRD_OCTAVE_BANDS],temperature:20,humidity:50,pressure:101325}};
}
