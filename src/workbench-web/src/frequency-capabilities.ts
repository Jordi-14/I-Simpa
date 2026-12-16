import {THIRD_OCTAVE_BANDS} from './bands';
import type {Project,Run} from './domain';
import type {MethodConfiguration} from './calculation-plan';
export const frequencyCapability=(method:string)=>['direct-field','spps-energy','statistical-room'].includes(method)?{id:'legacy-third-octave-v1',representation:'third-octave' as const,bands:[...THIRD_OCTAVE_BANDS],convention:'EN ISO 266:1997 / EN 61260-1:2014',qualification:'Verified legacy frequency grid; native physics qualification remains separate'}:null;
export const supportedSelection=(requested:number[],supported:number[])=>requested.filter(f=>supported.includes(f));
export const availableBandUnion=(capabilities:number[][])=>[...new Set(capabilities.flat())].sort((a,b)=>a-b);
export const configurationBands=(p:Project,c:MethodConfiguration)=>supportedSelection(p.settings.bands,frequencyCapability(c.method)?.bands||[]);
export function capturedBands(run:Run,output:string){if(run.reflections)return output==='echogram'?[...run.reflections.bands]:[];const group=run.calculationPlan?.find(g=>g.outputs.includes(output));return [...(group?group.bands:run.project.settings.bands)];}
export function bandDefinition(nominal:number){const centre=1000*10**(Math.round(10*Math.log10(nominal/1000))/10);return{nominal,centre,lower:centre/10**.05,upper:centre*10**.05};}
export function frequencyProblems(p:Project,c:MethodConfiguration){const capability=frequencyCapability(c.method);if(!capability)return [];const bands=configurationBands(p,c);return !bands.length?['None of the selected bands is supported by '+c.method+'. Select a supported band or remove that method.']:bands.some(f=>!capability.bands.includes(f))?['Unsupported requested frequency bands for '+c.method+'. Reselect explicitly; no bands were discarded.']:[];}

export function axisComparisonProblem(left:Run,right:Run,output:string,band:number){const a=left.calculationPlan?.find(g=>g.outputs.includes(output))?.frequencyAxis,b=right.calculationPlan?.find(g=>g.outputs.includes(output))?.frequencyAxis;if(!!a!==!!b)return 'Band convention cannot be verified against this legacy capture.';if(a&&b&&(a.representation!==b.representation||a.convention!==b.convention||JSON.stringify(a.definitions.find(d=>d.nominal===band))!==JSON.stringify(b.definitions.find(d=>d.nominal===band))))return 'The captured band definitions differ; explicit conversion is required.';return null;}
