import { Spectrum, THIRD_OCTAVE_BANDS as BANDS } from './bands';
import type { Entity, Project, Vec3 } from './domain';

export type Directivity = 'omni' | 'unidirectional' | 'xy' | 'yz' | 'xz' | 'balloon';
export const DIRECTIVITIES: {id:Directivity;name:string}[] = [
    {id:'omni',name:'Omnidirectional'}, {id:'unidirectional',name:'Unidirectional'},
    {id:'xy',name:'XY plane'}, {id:'yz',name:'YZ plane'}, {id:'xz',name:'XZ plane'},
    {id:'balloon',name:'Loudspeaker / directivity file'}
];
export interface SourceAcoustics {
    power: Spectrum;
    attenuation: Spectrum;
    trimDb: number;
    delayMs: number;
    directivity: Directivity;
    modelId?: string;
    reference: string;
    imported?: {file:string;format:string;modelName?:string;levelBasis?:string;raw?:string[][]};
}
export interface SourceSpectrum {id:string;name:string;values:Spectrum;reference:string}
export interface SourceModel {
    id:string;name:string;filename:string;format:'xhn'|'gll'|'spk';
    sha256:string;dataBase64:string;status:'decoded'|'needs-reader';
    balloon?: {frequencies:number[];rows:{frequency:number;phi:number;values:number[]}[];step:number};
}
// Same third-octave A corrections as the inspected I-Simpa appconfig.cpp.
export const SOURCE_A_WEIGHT=[-30.2,-26.2,-22.5,-19.1,-16.1,-13.4,-10.9,-8.6,-6.6,-4.8,-3.2,-1.9,-.8,0,.6,1,1.2,1.3,1.2,1,.5,-.1,-1.1,-2.5,-4.2,-6.7,-9.3];
export function sumLevels(values:Spectrum):number|null {
    if(!values.length||values.some(v=>v===null))return null;
    const numbers=values as number[],max=Math.max(...numbers);
    return max+10*Math.log10(numbers.reduce((sum,v)=>sum+10**((v-max)/10),0));
}
export function flatSourceSpectrum(total:number):Spectrum {return BANDS.map(()=>total-10*Math.log10(BANDS.length));}
export function normaliseSourceSpectrum(values:Spectrum,total:number):Spectrum {
    const old=sumLevels(values);if(old===null)throw Error('Fill every band before setting the total sound power.');
    if(!Number.isFinite(total))throw Error('Enter a finite sound power level.');
    return values.map(v=>v!+total-old);
}
export function sourceData(e:Entity):SourceAcoustics {
    return e.source || {power:flatSourceSpectrum(e.power??90),attenuation:BANDS.map(()=>0),trimDb:0,delayMs:0,directivity:'omni',reference:'Legacy prototype total distributed equally across 27 bands.'};
}
export function effectiveSourceSpectrum(source:SourceAcoustics):Spectrum {
    return source.power.map((v,i)=>v===null||source.attenuation[i]===null?null:v+source.trimDb-source.attenuation[i]!);
}
export function sourceTotals(source:SourceAcoustics) {
    const effective=effectiveSourceSpectrum(source);
    return {nominal:sumLevels(source.power),effective:sumLevels(effective),weighted:sumLevels(effective.map((v,i)=>v===null?null:v+SOURCE_A_WEIGHT[i]))};
}
export function sourceDirection(rotation:Vec3):Vec3 {
    const v=rotation[0]*Math.PI/180,h=rotation[2]*Math.PI/180;
    return [-Math.sin(h)*Math.cos(v),Math.cos(h)*Math.cos(v),Math.sin(v)];
}
export function aimSource(position:Vec3,target:Vec3,roll=0):Vec3 {
    const [x,y,z]=target.map((v,i)=>v-position[i]);
    if(Math.hypot(x,y,z)<1e-7)throw Error('The aiming point must differ from the source position.');
    return [Math.atan2(z,Math.hypot(x,y))*180/Math.PI,roll,Math.atan2(-x,y)*180/Math.PI];
}
export function validateSource(source:SourceAcoustics) {
    if(!source||!Array.isArray(source.power)||source.power.length!==BANDS.length||source.power.some(v=>v!==null&&(!Number.isFinite(v)||v< -240||v>240)))throw Error('Source sound power needs 27 band values between −240 and 240 dB, or explicit blanks.');
    if(!Array.isArray(source.attenuation)||source.attenuation.length!==BANDS.length||source.attenuation.some(v=>v!==null&&(!Number.isFinite(v)||v<0||v>240)))throw Error('Attenuation needs 27 values from 0 to 240 dB, or explicit blanks.');
    if(!Number.isFinite(source.trimDb)||Math.abs(source.trimDb)>120)throw Error('Level trim must be between −120 and 120 dB.');
    if(!Number.isFinite(source.delayMs)||source.delayMs<0||source.delayMs>3600000)throw Error('Delay must be between 0 and 3,600,000 ms.');
    if(!DIRECTIVITIES.some(d=>d.id===source.directivity))throw Error('Choose a supported directivity.');
    if(typeof source.reference!=='string')throw Error('Source reference must be text.');
    if(source.modelId!==undefined&&typeof source.modelId!=='string')throw Error('Source model identity must be text.');
    if(source.imported&&(typeof source.imported.file!=='string'||typeof source.imported.format!=='string'||source.imported.modelName!==undefined&&typeof source.imported.modelName!=='string'||source.imported.raw!==undefined&&(!Array.isArray(source.imported.raw)||source.imported.raw.some(row=>!Array.isArray(row)||row.some(value=>typeof value!=='string')))))throw Error('Invalid source import provenance.');
}
export function sourceProblems(e:Entity,p:Project):string[] {
    const data=sourceData(e),problems:string[]=[];
    if(p.settings.bands.some(f=>{const i=BANDS.indexOf(f);return data.power[i]===null||data.attenuation[i]===null}))problems.push('Missing sound power or attenuation in selected bands');
    if(data.directivity==='balloon') {
        const model=p.sourceModels?.find(m=>m.id===data.modelId);
        if(!model)problems.push('Loudspeaker model / directivity file is not assigned');
        else if(model.status!=='decoded')problems.push(model.format.toUpperCase()+' model requires the native reader');
        else if(p.settings.bands.some(f=>!model.balloon?.frequencies.includes(f)))problems.push('Directivity data is missing for selected bands');
    }
    return problems;
}
export function uniqueSourceName(name:string,p:Project,extra:string[]=[]) {
    const names=new Set([...p.entities.filter(e=>e.kind==='source').map(e=>e.name),...extra]);
    if(!names.has(name))return name;
    let n=2;while(names.has(name+' ('+n+')'))n++;return name+' ('+n+')';
}
export const SOURCE_SPECTRA:SourceSpectrum[]=[{id:'flat-third-octave',name:'Flat third-octave spectrum',values:flatSourceSpectrum(0),reference:'Equal energy in each of the 27 bands; normalized total 0 dB.'}];
