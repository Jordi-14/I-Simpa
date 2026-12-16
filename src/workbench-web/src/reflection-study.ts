import referenceText from './data/laboratori-reflections.json?raw';
import {blankProject} from './project-primitives';
import {assetFromBytes,createStudy,studyProject} from './study-model';
import {clone,type Entity,type Run,BANDS} from './domain';
import {readReflectionFile,type ReflectionDataset} from './reflection-data';
export async function savedReflectionStudy(text=referenceText,filename='Example Theatre saved reflections.json'){
 const data=readReflectionFile(text),asset=await assetFromBytes(filename,'attachment',new TextEncoder().encode(text));const p=blankProject('Example Theatre · saved reflections');
 p.entities=data.faces.map(f=>({id:f.id,name:f.name,kind:'surface',position:[0,0,0],rotation:[0,0,0],polygon:f.points,layer:f.group,material:'unassigned',visible:true,enabled:true,locked:true,geometryProtected:true,geometryRole:'boundary'} as Entity));
 data.pairs.forEach(pair=>p.entities.push({id:pair.id,name:pair.name,kind:'receiver',position:pair.receiver,rotation:[0,0,0],layer:'Saved source / receiver pairs',visible:true,enabled:true,locked:true}));
 const points=data.faces.flatMap(f=>f.points);p.origin=[0,1,2].map(i=>Math.min(...points.map(p=>p[i]))) as [number,number,number];p.dimensions=[0,1,2].map(i=>Math.max(.1,Math.max(...points.map(p=>p[i]))-Math.min(...points.map(p=>p[i])))) as [number,number,number];p.settings.bands=data.bands.filter(f=>BANDS.includes(f));p.settings.request={outputs:['echogram'],sources:[],receivers:data.pairs.map(p=>p.id)};p.settings.duration=Math.max(.001,...data.paths.map(p=>p.arrivalMs/1000));
 const study=createStudy(p),project=studyProject(study);const run:Run={id:'saved-reflections-'+asset.sha256.slice(0,16),name:'EASE saved paths',scenario:project.scenario,project:clone(project),reflections:data,timeData:false,status:'complete',time:'Imported',samples:data.pairs.map(pair=>({id:pair.id,name:pair.name,position:pair.receiver,area:'Saved pairs',availableBands:data.bands,total:BANDS.map(()=>0),direct:BANDS.map(()=>0),t20:BANDS.map(()=>0),c50:BANDS.map(()=>0)}))};study.runs=[run];study.assets=[asset];study.origin={description:'Read-only saved-path import; no new acoustic calculation. Surface materials are unassigned in the editable model; saved material labels remain reference context.'};return study;
}
