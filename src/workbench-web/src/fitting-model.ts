import {THIRD_OCTAVE_BANDS as bands} from './bands';
export interface FittingAcoustics {description:string;alpha:number[];lambda:number[];law:('uniform'|'lambert')[]}
export const defaultFitting=():FittingAcoustics=>({description:'',alpha:bands.map(()=>0),lambda:bands.map(()=>1),law:bands.map(()=>'uniform')});
export function validateFitting(a:FittingAcoustics){if(typeof a.description!=='string'||a.alpha.length!==27||a.lambda.length!==27||a.law.length!==27||a.alpha.some(v=>!Number.isFinite(v)||v<0||v>1)||a.lambda.some(v=>!Number.isFinite(v)||v<.01)||a.law.some(v=>!['uniform','lambert'].includes(v)))throw Error('Use absorption between 0 and 1, and mean free path of at least 0.01 m in all 27 bands.');}
