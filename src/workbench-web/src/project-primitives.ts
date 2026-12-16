import {BANDS,upgradeProject,type Project,type Vec3,type Entity} from './domain';
import {polygonArea} from './geometry';
export interface RoomDimensions {length:number;width:number;height:number;material:string}
export function blankProject(name:string,room?:RoomDimensions):Project {
 if(!name.trim())throw Error('Enter a project name.');
 const entities:Entity[]=[],dimensions:Vec3=room?[room.length,room.width,room.height]:[12,8,4];
 if(dimensions.some(v=>!Number.isFinite(v)||v<.1||v>1000))throw Error('Use room dimensions from 0.1 to 1,000 metres.');
 if(room){const [x,y,z]=dimensions,polygons:Vec3[][]=[[[0,0,0],[x,0,0],[x,y,0],[0,y,0]],[[0,0,z],[x,0,z],[x,y,z],[0,y,z]],[[0,0,0],[x,0,0],[x,0,z],[0,0,z]],[[x,y,0],[0,y,0],[0,y,z],[x,y,z]],[[0,y,0],[0,0,0],[0,0,z],[0,y,z]],[[x,0,0],[x,y,0],[x,y,z],[x,0,z]]];
  polygons.forEach((polygon,index)=>entities.push({id:'room-face-'+index,name:['Floor','Ceiling','Front wall','Back wall','Left wall','Right wall'][index],kind:'surface',position:[0,0,0],rotation:[0,0,0],visible:true,enabled:true,locked:false,layer:'Room boundary',polygon,area:polygonArea(polygon),role:index===0?'floor':index===1?'roof':'wall',material:room.material,geometryProtected:true,geometryRole:'boundary'}));
 }
 return upgradeProject({schema:2,receiverModelVersion:2,name:name.trim(),scenario:'Baseline',origin:[0,0,0],dimensions,entities,sets:[],customMaterials:[],sourceModels:[],sourceSpectra:[],room:{noise:BANDS.map(()=>null),spaces:{}},settings:{method:'SPPS',particles:100000,duration:2,bands:[...BANDS],temperature:20,humidity:50,pressure:101325}});
}
