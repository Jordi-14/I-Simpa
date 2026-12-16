import type {Project} from './domain';
import {calculationRequest,calculationGroups} from './calculation-plan';

export type CalculationStatus='queued'|'preparing'|'meshing'|'running'|'postprocessing'|'complete'|'failed'|'cancelled'|'interrupted';
export type DemoCase='success'|'mesh-failure'|'output-failure'|'interruption';
export interface CalculationLog {at:string;level:'info'|'warning'|'error';stage:CalculationStatus;message:string}
export interface CalculationRecord {
 id:string;name:string;project:Project;status:CalculationStatus;progress:number;
 createdAt:string;updatedAt:string;logs:CalculationLog[];
 failure?:{message:string;action:string;ids?:string[]};resultId?:string;retryOf?:string;archived?:boolean;demoCase?:DemoCase;
}
const terminal=new Set<CalculationStatus>(['complete','failed','cancelled','interrupted']);
const clock=()=>new Date().toISOString();
export const activeCalculation=(record:CalculationRecord)=>!terminal.has(record.status);
export const calculationStatusLabel=(status:CalculationStatus)=>({queued:'Queued',preparing:'Preparing',meshing:'Preparing mesh',running:'Running',postprocessing:'Reading outputs',complete:'Complete',failed:'Failed',cancelled:'Cancelled',interrupted:'Interrupted'}[status]);
export const requiresDemoMesh=(project:Project)=>calculationGroups(project).some(group=>group.configuration.method==='spps-energy');
const log=(record:CalculationRecord,status:CalculationStatus,message:string,level:CalculationLog['level']='info')=>({...record,status,updatedAt:clock(),logs:[...record.logs,{at:clock(),level,stage:status,message}]});

/** A fresh detached snapshot; subsequent stage changes preserve this same snapshot. */
export function createCalculation(project:Project,name:string,demoCase:DemoCase='success',retryOf?:string):CalculationRecord {
 const captured=structuredClone(project);captured.settings.request=calculationRequest(captured);
 const at=clock();return {id:'calculation-'+(globalThis.crypto?.randomUUID?.()||Date.now().toString(36)+Math.random().toString(36).slice(2)),name:name.trim()||'Calculation',project:captured,status:'queued',progress:0,createdAt:at,updatedAt:at,logs:[{at,level:'info',stage:'queued',message:'Input snapshot captured. Demo executor; generated values are synthetic.'}],demoCase,retryOf};
}
function fail(record:CalculationRecord,kind:'mesh-failure'|'output-failure') {
 const mesh=kind==='mesh-failure',message=mesh?(requiresDemoMesh(record.project)?'Demo fixture: mesh preparation failed. No solver was started.':'Demo fixture: scene preparation failed. No solver was started.'):'Demo fixture: an expected receiver output is missing. No result dataset was accepted.';
 const failure={message,action:mesh?'Inspect geometry diagnostics, then retry the captured inputs or use the current scenario after editing.':'Inspect the output log, then retry the captured inputs or revise the current request.',ids:mesh?record.project.entities.filter(e=>e.kind==='surface'&&e.enabled).slice(0,1).map(e=>e.id):[]};
 return {...log(record,'failed',message,'error'),failure,resultId:undefined};
}

/** One serial executor tick. It is intentionally a scripted UI example, never a native engine. */
export function tickCalculation(record:CalculationRecord):CalculationRecord {
 if(!activeCalculation(record))return record;
 if(record.status==='queued')return {...log(record,'preparing','Checking captured request and preparing isolated inputs.'),progress:8};
 if(record.status==='preparing'){
  if(record.demoCase==='mesh-failure'&&!requiresDemoMesh(record.project))return {...fail(record,'mesh-failure'),progress:16};
  return {...log(record,requiresDemoMesh(record.project)?'meshing':'running',requiresDemoMesh(record.project)?'Staging the demonstration mesh. Native meshing is not executed.':'Starting direct-field demonstration.'),progress:20};
 }
 if(record.status==='meshing'){
  if(record.demoCase==='mesh-failure')return {...fail(record,'mesh-failure'),progress:24};
  return {...log(record,'running','Mesh stage accepted by the demo executor. Starting synthetic propagation.'),progress:28};
 }
 if(record.status==='running'){
  const progress=Math.min(84,record.progress+8);
  if(record.demoCase==='interruption'&&progress>=52)return {...stopCalculation({...record,progress},'interrupted'),failure:{message:'Demo fixture: execution was interrupted before completion.',action:'Restart from captured inputs. This demo has no resumable solver checkpoint.'}};
  if(progress>=84)return {...log(record,'postprocessing','Reading and validating the expected demonstration outputs.'),progress:88};
  return {...record,progress,updatedAt:clock()};
 }
 if(record.status==='postprocessing'){
  if(record.demoCase==='output-failure')return {...fail(record,'output-failure'),progress:94};
  if(record.progress<96)return {...record,progress:96,updatedAt:clock()};
  return {...log(record,'complete','Demo execution finished. Synthetic output is ready for result adoption.'),progress:100};
 }
 return record;
}

export function stopCalculation(record:CalculationRecord,status:'cancelled'|'interrupted'):CalculationRecord {
 if(!activeCalculation(record))return record;
 return {...log(record,status,status==='cancelled'?'Cancelled by the user. Captured inputs and logs retained; no result was accepted.':'Execution interrupted. Captured inputs and logs retained; restart is required.','warning'),resultId:undefined};
}
/** Opening a saved active job never claims success or silently restarts it. */
export function recoverCalculations(records:CalculationRecord[]):CalculationRecord[] {
 return records.map(record=>activeCalculation(record)?{...stopCalculation(record,'interrupted'),failure:{message:'The previous browser session ended while this calculation was active.',action:'Review the log and restart captured inputs, or run the current scenario. No solver checkpoint is available.'}}:record);
}
export function calculationLogText(record:CalculationRecord):string {
 return ['I-Simpa Workbench — DEMO EXECUTOR / SYNTHETIC DATA',record.name+' · '+record.project.name+' · '+record.project.scenario,'Calculation ID: '+record.id,'Status: '+calculationStatusLabel(record.status),record.retryOf?'Restart of: '+record.retryOf:'',...record.logs.map(line=>`${line.at}\t${line.level.toUpperCase()}\t${line.stage}\t${line.message}`)].filter(Boolean).join('\n');
}
