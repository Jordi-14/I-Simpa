import {capturedBands} from './frequency-capabilities';
import type {Run,ResultSample} from './domain';
import {THIRD_OCTAVE_BANDS} from './bands';
export interface EnergyPreviewPoint {time:number;energy:number;levelDb:number}
export function responseDuration(run:Run):number {
 const recorded=run.calculationPlan?.find(group=>group.outputs.includes('echogram'))?.settings.duration;
 const value=typeof recorded==='number'?recorded:run.project.settings.duration;
 return Number.isFinite(value)&&value>0?value:2;
}
export function syntheticEnergyResponse(run:Run,sample:ResultSample,band:number):EnergyPreviewPoint[] {
 if(run.reflections)return [];
 if(!capturedBands(run,'echogram').includes(band)||sample.availableBands&&!sample.availableBands.includes(band))return [];
 const index=THIRD_OCTAVE_BANDS.indexOf(band);if(index<0)return [];
 const duration=responseDuration(run),steps=Math.min(3000,Math.max(160,Math.ceil(duration/.005)));
 const times=[...new Set([...Array.from({length:steps+1},(_,i)=>+(duration*i/steps).toFixed(9)),...(duration>.05?[.05]:[])])].sort((a,b)=>a-b);
 const rt=Math.max(.2,sample.t20[index]),ratio=10**(sample.c50[index]/10);
 const raw=times.map((time,i)=>Math.exp(-13.8155*time/rt)*(.25+.75*Math.abs(Math.sin(i*1.7+sample.position[0]))));
 const early=raw.reduce((sum,value,i)=>sum+(times[i]<=.05?value:0),0),late=raw.reduce((sum,value,i)=>sum+(times[i]>.05?value:0),0);
 const energy=raw.map((value,i)=>early>0&&late>0?value*(times[i]<=.05?ratio/early:1/late):value),peak=Math.max(...energy);
 // Deliberately synthetic and peak-normalized, not a calibrated energy/pressure
 // response. Chart and CSV consume this same deterministic preview series.
 return energy.map((value,i)=>({time:times[i],energy:peak?value/peak:0,levelDb:Math.max(-80,10*Math.log10(Math.max(value/peak,1e-12)))}));
}
