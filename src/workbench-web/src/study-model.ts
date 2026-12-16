import type {DerivedTable,MetricRequest} from './analysis-requests';
import type {ReferenceTrace,NativeResultRecord,ParameterStudy,ExtensionRecord} from './result-tools-model';
import type {CalculationRecord} from './calculation-jobs';
import type {ReportDefinition} from './study-report';
import type {Project,Run} from './domain';

export interface StudyAsset {id:string;name:string;kind:'cad'|'legacy-project'|'attachment';sha256:string;dataBase64:string;size:number;importedAt:string}
export interface StudyScenario {id:string;name:string;project:Project;createdAt:string;parentId?:string}
export interface Study {
 derivedTables?:DerivedTable[];analysisRequests?:MetricRequest[];
 runPresentation?:Record<string,{name?:string;archived?:boolean}>;references?:ReferenceTrace[];nativeResults?:NativeResultRecord[];parameterStudies?:ParameterStudy[];extensions?:ExtensionRecord[];
 calculations?:CalculationRecord[];reportDefinitions?:ReportDefinition[];
 format:'isimpa-workbench-study';schema:1;id:string;name:string;createdAt:string;modifiedAt:string;revision:number;
 activeScenarioId:string;scenarios:StudyScenario[];runs:Run[];assets:StudyAsset[];
 origin?:{projectId?:string;filename?:string;sha256?:string;description:string};
}
export type StudyInputs=Pick<Study,'name'|'activeScenarioId'|'scenarios'>;
export const newIdentity=(prefix:string)=>prefix+'-'+crypto.randomUUID();
export const now=()=>new Date().toISOString();
export const canonicalJson=(value:unknown)=>JSON.stringify(value,(_key,item)=>item&&typeof item==='object'&&!Array.isArray(item)?Object.fromEntries(Object.entries(item).sort(([a],[b])=>a.localeCompare(b))):item);
export function createStudy(input:Project):Study {
 const project=structuredClone(input),id=newIdentity('project'),scenarioId=newIdentity('scenario'),time=now();
 project.projectId=id;project.scenarioId=scenarioId;project.scenario||='Baseline';
 return {format:'isimpa-workbench-study',schema:1,id,name:project.name,createdAt:time,modifiedAt:time,revision:1,activeScenarioId:scenarioId,scenarios:[{id:scenarioId,name:project.scenario,project,createdAt:time}],runs:[],assets:[]};
}
export const studyProject=(study:Study)=>study.scenarios.find(s=>s.id===study.activeScenarioId)!.project;
export const studyInputs=(study:Study):StudyInputs=>({name:study.name,activeScenarioId:study.activeScenarioId,scenarios:study.scenarios});
export function replaceActiveInput(study:Study,project:Project):StudyInputs {
 const name=project.name.trim();if(!name)throw Error('Enter a project name.');
 if(!project.scenario.trim())throw Error('Enter a scenario name.');
 if(study.scenarios.some(s=>s.id!==study.activeScenarioId&&s.name.toLowerCase()===project.scenario.trim().toLowerCase()))throw Error('Another scenario already has that name.');
 project={...project,name,scenario:project.scenario.trim(),projectId:study.id,scenarioId:study.activeScenarioId};
 return {name,activeScenarioId:study.activeScenarioId,scenarios:study.scenarios.map(s=>s.id===study.activeScenarioId?{...s,name:project.scenario,project}:s.project.name===name?s:{...s,project:{...s.project,name}})};
}
export function copyStudy(input:Study,name=input.name+' copy'):Study {
 const study=structuredClone(input),original=study.id;study.id=newIdentity('project');study.name=name;study.createdAt=study.modifiedAt=now();study.revision=1;
 const ids=new Map(study.scenarios.map(s=>[s.id,newIdentity('scenario')]));study.activeScenarioId=ids.get(study.activeScenarioId)!;
 study.scenarios=study.scenarios.map(s=>({...s,id:ids.get(s.id)!,parentId:s.parentId?ids.get(s.parentId):undefined,project:{...s.project,name,projectId:study.id,scenarioId:ids.get(s.id)!}}));
 // Historical inputs keep their captured original identity and names.
 study.origin={projectId:original,description:'Independent copy; historical runs retain their original captured context.'};return study;
}
export function assertStudyStructure(value:unknown):asserts value is Study {
 const s=value as Study;
 if(!s||s.format!=='isimpa-workbench-study'||s.schema!==1)throw Error('This project-file version is not supported. The current project has not changed.');
 if(typeof s.id!=='string'||!s.id||typeof s.name!=='string'||!s.name.trim()||!Number.isInteger(s.revision)||s.revision<1||!Array.isArray(s.scenarios)||!s.scenarios.length||s.scenarios.length>100||!Array.isArray(s.runs)||s.runs.length>100||!Array.isArray(s.assets)||s.assets.length>500)throw Error('Invalid project manifest.');
 const statuses=['queued','preparing','meshing','running','postprocessing','complete','failed','cancelled','interrupted'];
 const timestamp=(value:unknown)=>typeof value==='string'&&Number.isFinite(Date.parse(value));
 if(s.calculations!==undefined&&(!Array.isArray(s.calculations)||s.calculations.length>100||new Set(s.calculations.map(j=>j?.id)).size!==s.calculations.length||s.calculations.some(j=>!j||typeof j.id!=='string'||!j.id||typeof j.name!=='string'||!j.name||!j.project?.projectId||!j.project?.scenarioId||!statuses.includes(j.status)||!Number.isFinite(j.progress)||j.progress<0||j.progress>100||!timestamp(j.createdAt)||!timestamp(j.updatedAt)||!Array.isArray(j.logs)||j.logs.length>1000||j.logs.some(l=>!l||typeof l.message!=='string'||!['info','warning','error'].includes(l.level)||!statuses.includes(l.stage)||!timestamp(l.at)))))throw Error('Invalid calculation journal.');
 if(s.calculations?.some(j=>(j.resultId!==undefined&&typeof j.resultId!=='string')||(j.retryOf!==undefined&&typeof j.retryOf!=='string')||(j.archived!==undefined&&typeof j.archived!=='boolean')||(j.demoCase!==undefined&&!['success','mesh-failure','output-failure','interruption'].includes(j.demoCase))||(j.failure!==undefined&&(!j.failure||typeof j.failure.message!=='string'||typeof j.failure.action!=='string'||(j.failure.ids!==undefined&&(!Array.isArray(j.failure.ids)||j.failure.ids.some(id=>typeof id!=='string')))))))throw Error('Invalid calculation recovery context.');
 if(s.reportDefinitions!==undefined&&(!Array.isArray(s.reportDefinitions)||s.reportDefinitions.length>100||s.reportDefinitions.some(d=>!d.id||typeof d.title!=='string'||typeof d.notes!=='string'||!Array.isArray(d.runIds)||d.runIds.some(id=>typeof id!=='string')||!Number.isFinite(d.band))))throw Error('Invalid saved report definitions.');
 if(s.runPresentation&&Object.values(s.runPresentation).some(v=>!v||v.name!==undefined&&typeof v.name!=='string'||v.archived!==undefined&&typeof v.archived!=='boolean'))throw Error('Invalid run presentation.');
 if(s.references&&(!Array.isArray(s.references)||s.references.length>100||s.references.some(r=>!r.id||!r.projectId||!r.assetId||typeof r.name!=='string'||typeof r.receiverId!=='string'||typeof r.calibration!=='string'||typeof r.unit!=='string'||!['energy','pressure','level'].includes(r.quantity)||!Number.isFinite(r.band)||!Array.isArray(r.position)||r.position.length!==3||!r.position.every(Number.isFinite)||!Array.isArray(r.points)||r.points.length<2||r.points.length>20000||r.points.some((p,i)=>!Number.isFinite(p.time)||p.time<0||!Number.isFinite(p.value)||r.quantity==='energy'&&p.value<0||i>0&&p.time<=r.points[i-1].time))))throw Error('Invalid reference trace.');
 if(s.nativeResults&&(!Array.isArray(s.nativeResults)||s.nativeResults.some(r=>!r.id||!r.assetId||typeof r.name!=='string'||typeof r.format!=='string'||r.status!=='unavailable')))throw Error('Invalid native result catalog.');
 if(s.parameterStudies&&(!Array.isArray(s.parameterStudies)||s.parameterStudies.some(d=>!d.id||!d.name||!['trim','delay'].includes(d.parameter)||!Array.isArray(d.values)||d.values.length>16||d.values.some(v=>!Number.isFinite(v))||!Array.isArray(d.scenarioIds)||d.scenarioIds.length!==d.values.length)))throw Error('Invalid parameter study.');
 if(s.extensions&&(!Array.isArray(s.extensions)||s.extensions.some(e=>!e.id||!e.assetId||typeof e.name!=='string'||!['manual','before-run','after-run'].includes(e.hook)||typeof e.enabled!=='boolean'||e.status!=='unavailable')))throw Error('Invalid extension configuration.');
 if(s.derivedTables&&(!Array.isArray(s.derivedTables)||s.derivedTables.some(t=>!t.id||typeof t.name!=='string'||t.kind!=='user-derived'||typeof t.sourceRunId!=='string'||typeof t.receiverId!=='string'||typeof t.unit!=='string'||typeof t.notes!=='string'||!['direct','total','t20','c50'].includes(t.metric)||!Array.isArray(t.rows)||t.rows.length>27||t.rows.some(r=>!Number.isFinite(r.frequency)||r.frequency<=0||r.value!==null&&(!Number.isFinite(r.value)||t.metric==='t20'&&r.value<0)))))throw Error('Invalid derived table.');
 if(s.analysisRequests&&(!Array.isArray(s.analysisRequests)||s.analysisRequests.some(r=>!r.id||!r.sourceRunId||typeof r.receiverId!=='string'||typeof r.metric!=='string'||typeof r.standard!=='string'||typeof r.message!=='string'||!['invalid','unavailable'].includes(r.status)||![r.band,r.fitStart,r.fitEnd,r.noiseFloor].every(Number.isFinite))))throw Error('Invalid analysis request.');
 for(const rows of [s.derivedTables,s.analysisRequests,s.references,s.nativeResults,s.parameterStudies,s.extensions])if(rows&&(rows.length>200||new Set(rows.map(r=>r.id)).size!==rows.length))throw Error('Duplicate or excessive workflow records.');
 const ids=new Set<string>();for(const scenario of s.scenarios){if(!scenario.id||ids.has(scenario.id)||!scenario.name?.trim()||scenario.project?.projectId!==s.id||scenario.project.scenarioId!==scenario.id||scenario.project.scenario!==scenario.name||scenario.project.name!==s.name)throw Error('Scenario identity or project context is inconsistent.');ids.add(scenario.id);}
 if(!ids.has(s.activeScenarioId)||new Set(s.scenarios.map(s=>s.name.toLowerCase())).size!==s.scenarios.length)throw Error('Choose a valid active scenario with unique names.');
 if(new Set(s.runs.map(r=>r.id)).size!==s.runs.length||new Set(s.assets.map(a=>a.id)).size!==s.assets.length)throw Error('Duplicate run or asset identity in project.');
}

export function bytesToBase64(bytes:Uint8Array){let text='';for(let i=0;i<bytes.length;i+=32768)text+=String.fromCharCode(...bytes.subarray(i,i+32768));return btoa(text);}
export function base64ToBytes(text:string){const value=atob(text);return Uint8Array.from(value,c=>c.charCodeAt(0));}
export async function sha256(bytes:Uint8Array){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes.slice().buffer))].map(b=>b.toString(16).padStart(2,'0')).join('');}
export async function assetFromBytes(name:string,kind:StudyAsset['kind'],bytes:Uint8Array):Promise<StudyAsset>{const hash=await sha256(bytes);return{id:'asset-'+hash,name,kind,sha256:hash,size:bytes.length,dataBase64:bytesToBase64(bytes),importedAt:now()};}
