import {validateReflections} from './reflection-data';
import {bandDefinition} from './frequency-capabilities';
import {unzipSync,zip,strFromU8,strToU8,type Zippable} from 'fflate';
import {assertStudyStructure,base64ToBytes,bytesToBase64,sha256,type Study} from './study-model';
import {upgradeProject,validateProject} from './domain';

export const PROJECT_EXTENSION='.isimpa-study';
export function readArchive(bytes:Uint8Array){
 if(bytes.length>64*1024*1024)throw Error('This browser prototype supports project files up to 64 MB.');
 const names=new Set<string>();let total=0;
 return unzipSync(bytes,{filter:entry=>{
  if(!entry.name||entry.name.includes('\\')||entry.name.startsWith('/')||entry.name.split('/').some(p=>p==='..'||p.includes(':'))||names.has(entry.name))throw Error('Invalid or duplicate archive member path.');
  names.add(entry.name);total+=entry.originalSize;if(total>128*1024*1024||entry.originalSize>64*1024*1024||names.size>5000)throw Error('The expanded project exceeds this prototype’s memory budget.');return true;
 }});
}
export function validateStudy(study:Study){
 assertStudyStructure(study);
 for(const s of study.scenarios)validateProject(s.project);
 for(const job of study.calculations||[])validateProject(job.project);
 for(const run of study.runs){
  validateProject(run.project);
  if(run.reflections){validateReflections(run.reflections);if(run.reflections.pairs.some(p=>!run.samples.some(s=>s.id===p.id&&s.position.every((v,i)=>Math.abs(v-p.receiver[i])<1e-6))))throw Error('Saved reflection receiver context is inconsistent.');}
  for(const group of run.calculationPlan||[]){
   if(!Array.isArray(group.bands)||group.bands.some(f=>!Number.isFinite(f)||f<=0)||new Set(group.bands).size!==group.bands.length)throw Error('Invalid captured method bands.');
   const axis=group.frequencyAxis;if(axis&&(axis.capabilityId!=='legacy-third-octave-v1'||axis.representation!=='third-octave'||axis.convention!=='EN ISO 266:1997 / EN 61260-1:2014'||!Array.isArray(axis.requested)||axis.requested.some(f=>!Number.isFinite(f)||f<=0)||group.bands.some(f=>!axis.requested.includes(f))||!Array.isArray(axis.definitions)||axis.definitions.length!==group.bands.length||axis.definitions.some((d,i)=>(['nominal','centre','lower','upper'] as const).some(key=>d?.[key]!==bandDefinition(group.bands[i])[key]))))throw Error('Invalid captured frequency axis.');
  }
  if(run.advancedPreview){
   const preview=run.advancedPreview,input=run.project.designInputs;
   if(preview.schema!==1||preview.execution!=='design-fixture'||typeof preview.title!=='string'||!input||!preview.inputs||preview.kind!==input.kind)throw Error('Invalid captured design fixture.');
   validateProject({...run.project,designInputs:preview.inputs});
   if(Object.keys(input).some(key=>input[key as keyof typeof input]!==preview.inputs[key as keyof typeof input])||Object.keys(preview.inputs).some(key=>!(key in input))||run.samples.length||(run.mappingSamples||[]).length)throw Error('Captured design inputs disagree with their frozen project or contain scalar simulation data.');
  }
  if(!run.id||!run.project.projectId||!run.project.scenarioId||!Array.isArray(run.samples)||!Array.isArray(run.mappingSamples||[]))throw Error('Captured run context or receiver data is missing.');
  if([...run.samples,...(run.mappingSamples||[])].some(s=>!s.id||s.position.length!==3||s.position.some(v=>!Number.isFinite(v))||['total','direct','t20','c50'].some(k=>!Array.isArray(s[k as 'total'])||s[k as 'total'].length!==27||s[k as 'total'].some(v=>!Number.isFinite(v)))))throw Error('Invalid captured result values.');
 }
 for(const asset of study.assets)if(!asset.id||!asset.name||!/^([a-f0-9]{64})$/.test(asset.sha256)||!['cad','legacy-project','attachment'].includes(asset.kind)||typeof asset.dataBase64!=='string')throw Error('Invalid retained asset record.');
}
async function verifyAssets(study:Study){
 const seen=new Map<string,string>();
 for(const project of [...study.scenarios.map(s=>s.project),...study.runs.map(r=>r.project),...(study.calculations||[]).map(j=>j.project)])for(const model of project.sourceModels||[]){
  const previous=seen.get(model.sha256);if(previous!==undefined){if(previous!==model.dataBase64)throw Error('A source hash refers to different bytes.');continue;}
  if(await sha256(base64ToBytes(model.dataBase64))!==model.sha256)throw Error('Source model integrity failed: '+model.filename);seen.set(model.sha256,model.dataBase64);
 }
 for(const asset of study.assets){const bytes=base64ToBytes(asset.dataBase64);if(bytes.length!==asset.size||await sha256(bytes)!==asset.sha256)throw Error('Original asset integrity failed: '+asset.name);}
}
export async function encodeStudy(input:Study):Promise<Uint8Array>{
 const study=structuredClone(input);validateStudy(study);await verifyAssets(study);const entries:Zippable={},files:{path:string;sha256:string;size:number}[]=[];
 const add=async(path:string,bytes:Uint8Array)=>{entries[path]=bytes;files.push({path,sha256:await sha256(bytes),size:bytes.length});};
 for(const asset of study.assets){const bytes=base64ToBytes(asset.dataBase64);if(await sha256(bytes)!==asset.sha256||bytes.length!==asset.size)throw Error('Retained asset integrity failed: '+asset.name);await add('assets/'+asset.sha256,bytes);}
 const runFiles=[];for(let index=0;index<study.runs.length;index++){const path='runs/'+index+'.json';await add(path,strToU8(JSON.stringify(study.runs[index])));runFiles.push(path);}
 const record={...study,runs:runFiles,assets:study.assets.map(({dataBase64:_data,...asset})=>({...asset,path:'assets/'+asset.sha256}))};
 await add('study.json',strToU8(JSON.stringify(record)));
 entries['manifest.json']=strToU8(JSON.stringify({format:study.format,schema:1,exportedAt:new Date().toISOString(),files},null,2));
 return new Promise((resolve,reject)=>zip(entries,{level:6},(error,data)=>error?reject(error):resolve(data)));
}
export async function decodeStudy(bytes:Uint8Array):Promise<Study>{
 const entries=readArchive(bytes);if(!entries['manifest.json'])throw Error('This archive is not a Workbench project file.');
 const manifest=JSON.parse(strFromU8(entries['manifest.json']));
 if(manifest.format!=='isimpa-workbench-study'||manifest.schema!==1)throw Error('This project-file version is not supported.');
 if(!Array.isArray(manifest.files)||manifest.files.length>700||new Set(manifest.files.map((f:{path:string})=>f.path)).size!==manifest.files.length)throw Error('Invalid project integrity manifest.');
 for(const f of manifest.files){const data=entries[f.path];if(!data||data.length!==f.size||await sha256(data)!==f.sha256)throw Error('Project integrity check failed: '+f.path);}
 const declared=new Set(manifest.files.map((f:{path:string})=>f.path));if(!declared.has('study.json')||Object.keys(entries).some(path=>path!=='manifest.json'&&!declared.has(path)))throw Error('Archive contains untracked or missing project data.');
 const record=JSON.parse(strFromU8(entries['study.json']));
 const study={...record,runs:record.runs.map((path:string)=>{if(!declared.has(path))throw Error('A run is missing from the manifest.');return JSON.parse(strFromU8(entries[path]));}),assets:record.assets.map((a:{path:string})=>{if(!declared.has(a.path))throw Error('An asset is missing from the manifest.');const {path,...descriptor}=a;return{...descriptor,dataBase64:bytesToBase64(entries[path])};})} as Study;
 validateStudy(study);await verifyAssets(study);return study;
}
