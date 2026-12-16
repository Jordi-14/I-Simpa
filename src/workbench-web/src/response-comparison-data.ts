import {capturedBands,axisComparisonProblem} from './frequency-capabilities';
import type {Run,ResultSample} from './domain';
import {THIRD_OCTAVE_BANDS} from './bands';
import {syntheticEnergyResponse} from './synthetic-response';

export const hasEnergyResponse=(run:Run|undefined)=>!!run&&!run.reflections&&run.status==='complete'&&!!run.timeData&&(!run.project.settings.request||run.project.settings.request.outputs.includes('echogram'));
export function responseComparisonProblem(left:Run|undefined,right:Run|undefined,receiverId:string,band:number):string|null {
 if(!left||!right)return 'Choose two captured runs.';
 if(left.id===right.id)return 'Choose a different alternative run.';
 if(!hasEnergyResponse(left)||!hasEnergyResponse(right))return 'Both runs must contain a completed energy echogram. Request it at point receivers in Calculate.';
 if(!left.project.projectId||!right.project.projectId)return 'Project identities are missing; cross-run correspondence cannot be verified.';
 if(left.project.projectId!==right.project.projectId)return 'These runs belong to different projects. Explicit receiver correspondence has not been established.';
 const axisProblem=axisComparisonProblem(left,right,'echogram',band);if(axisProblem)return axisProblem;
 const a=left.calculationPlan?.find(group=>group.outputs.includes('echogram')),b=right.calculationPlan?.find(group=>group.outputs.includes('echogram'));
 if(!!a!==!!b)return 'A recorded response approach cannot be verified against an older unrecorded definition.';
 if(a&&b&&(a.method!==b.method||a.execution!==b.execution||a.catalogVersion!==b.catalogVersion))return 'The captured response methods or capability definitions differ.';
 if(!a&&!b&&left.project.settings.method!==right.project.settings.method)return 'The legacy response methods differ.';
 if(!THIRD_OCTAVE_BANDS.includes(band)||!capturedBands(left,'echogram').includes(band)||!capturedBands(right,'echogram').includes(band))return 'This frequency was not captured in both runs.';
 const first=left.samples.find(sample=>sample.id===receiverId),second=right.samples.find(sample=>sample.id===receiverId);
 if(!first||!second)return 'The same point receiver identity must be present in both runs.';
 if(first.position.some((v,i)=>!Number.isFinite(v)||!Number.isFinite(second.position[i])||Math.abs(v-second.position[i])>1e-5))return 'The receiver moved between runs. Pointwise response comparison is unavailable.';
 if([first,second].some(sample=>sample.availableBands&&!sample.availableBands.includes(band)))return 'This receiver has no captured data at the selected frequency in one of the runs.';
 const index=THIRD_OCTAVE_BANDS.indexOf(band);
 if([first,second].some(sample=>!Number.isFinite(sample.t20[index])||sample.t20[index]<=0||!Number.isFinite(sample.c50[index])))return 'The selected receiver has incomplete synthetic response inputs.';
 return null;
}
export function commonResponseBands(left:Run|undefined,right:Run|undefined,receiverId?:string):number[] {
 if(!left||!right)return [];
 return THIRD_OCTAVE_BANDS.filter(band=>[left,right].every(run=>capturedBands(run,'echogram').includes(band)&&(!receiverId||!run.samples.find(sample=>sample.id===receiverId)?.availableBands||run.samples.find(sample=>sample.id===receiverId)!.availableBands!.includes(band))));
}
const csvCell=(value:unknown)=>'"'+String(value).replaceAll('"','""')+'"';
export function responseComparisonCsv(left:Run,right:Run,receiverId:string,band:number):string {
 const problem=responseComparisonProblem(left,right,receiverId,band);if(problem)throw Error(problem);
 const rows:(string|number)[][]=[['I-Simpa Workbench — SYNTHETIC ENERGY RESPONSE COMPARISON'],['Normalization','Each run independently peak-normalized; not calibrated pressure or absolute SPL'],['Run ID','Run','Scenario','Receiver ID','Receiver','Band (Hz)','Time (s)','Energy / peak','Level (dB re own peak)']];
 for(const run of [left,right]){const sample=run.samples.find(s=>s.id===receiverId)!;for(const point of syntheticEnergyResponse(run,sample,band))rows.push([run.id,run.name,run.scenario,sample.id,sample.name,band,point.time,point.energy,point.levelDb]);}
 return rows.map(row=>row.map(csvCell).join(',')).join('\r\n');
}
export function responsePoints(run:Run,sample:ResultSample,band:number){return syntheticEnergyResponse(run,sample,band);}
