import type {FrequencySelection} from './native-contract.generated';
export type {FrequencySelection};
export {frequencySelectionKey} from './native-contract.generated';
export type SelectableBand={id:string;nominalHz:number};
export const orderedBands=(bands:SelectableBand[])=>[...bands].sort((a,b)=>a.nominalHz-b.nominalHz);
export function continuousBands(bands:SelectableBand[],bandwidth='third_octave'){
 const step=bandwidth==='third_octave'?.1:bandwidth==='octave'?.3:null,axis=orderedBands(bands);
 return axis.length<2||step!==null&&axis.slice(1).every((b,i)=>Math.abs(Math.log10(b.nominalHz/axis[i].nominalHz)-step)<.012);
}
export function resolveFrequencySelection(bands:SelectableBand[],selection:FrequencySelection,bandwidth='third_octave'){
 const axis=orderedBands(bands),selected=selection.kind==='broadband'?axis:selection.kind==='single'?axis.filter(b=>b.nominalHz===selection.hz):axis.filter(b=>b.nominalHz>=selection.fromHz&&b.nominalHz<=selection.toHz);
 if(!selected.length)throw Error('No captured bands in this selection.');
 if(selection.kind==='range'&&(selection.fromHz>selection.toHz||selected[0].nominalHz!==selection.fromHz||selected.at(-1)!.nominalHz!==selection.toHz||!continuousBands(selected,bandwidth)))throw Error('A custom range must contain continuous captured bands.');
 return selected;
}
export const hzLabel=(hz:number)=>hz>=1000?hz/1000+' kHz':hz+' Hz';
export function frequencySelectionLabel(bands:SelectableBand[],selection:FrequencySelection,bandwidth='third_octave'){
 const selected=resolveFrequencySelection(bands,selection,bandwidth);
 return selection.kind==='single'?hzLabel(selected[0].nominalHz):(selection.kind==='broadband'?'Broadband · ':'')+hzLabel(selected[0].nominalHz)+'–'+hzLabel(selected.at(-1)!.nominalHz)+' · '+selected.length+' bands';
}
// Display dB quantities may be combined only when they represent additive
// energy on a common scale. Derived RT/clarity/normalized traces are excluded.
export function sumEnergyLevels(values:(number|null)[]):number|null{
 if(!values.length||values.some(v=>v===null||!Number.isFinite(v)))return null;
 const peak=Math.max(...values as number[]);
 return peak+10*Math.log10((values as number[]).reduce((sum,v)=>sum+10**((v-peak)/10),0));
}
