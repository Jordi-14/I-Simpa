// Native material/calculation bands in the inspected I-Simpa reference database.
export const THIRD_OCTAVE_BANDS=[50,63,80,100,125,160,200,250,315,400,500,630,800,1000,1250,1600,2000,2500,3150,4000,5000,6300,8000,10000,12500,16000,20000];
export const LEGACY_DEMO_BANDS=[125,250,500,1000,2000,4000];
export type Spectrum=(number|null)[];
export function legacyCurve(values:number[],frequency:number):number {
 if(frequency<=LEGACY_DEMO_BANDS[0])return values[0];
 const last=LEGACY_DEMO_BANDS.length-1;if(frequency>=LEGACY_DEMO_BANDS[last])return values[last];
 const i=LEGACY_DEMO_BANDS.findIndex(f=>f>=frequency),t=Math.log(frequency/LEGACY_DEMO_BANDS[i-1])/Math.log(LEGACY_DEMO_BANDS[i]/LEGACY_DEMO_BANDS[i-1]);
 return values[i-1]+t*(values[i]-values[i-1]);
}
export const exampleSpectrum=(values:number[])=>THIRD_OCTAVE_BANDS.map(f=>+legacyCurve(values,f).toFixed(4));
// Legacy custom values are mapped only to their original frequencies. No inferred data.
export function migrateSpectrum(values:Spectrum,frequencies?:number[]):Spectrum {
 if(!frequencies&&values.length===THIRD_OCTAVE_BANDS.length)return [...values];
 const source=frequencies||(values.length===LEGACY_DEMO_BANDS.length?LEGACY_DEMO_BANDS:[]);
 if(source.length!==values.length)throw Error('Spectrum frequency metadata is missing or inconsistent.');
 return THIRD_OCTAVE_BANDS.map(f=>{const i=source.indexOf(f);return i<0?null:values[i]??null});
}
// Explicit user action: interpolate interior gaps and hold the nearest known end value.
export function interpolateMissing(values:Spectrum,selected:number[]=values.map((_,i)=>i)):Spectrum {
 const targets=new Set(selected);
 return values.map((v,i)=>{
  if(v!==null||!targets.has(i))return v;
  let a=i-1,b=i+1;
  while(a>=0&&values[a]===null)a--;
  while(b<values.length&&values[b]===null)b++;
  if(a<0)return b<values.length?values[b]:null;
  if(b>=values.length)return values[a];
  const t=Math.log(THIRD_OCTAVE_BANDS[i]/THIRD_OCTAVE_BANDS[a])/Math.log(THIRD_OCTAVE_BANDS[b]/THIRD_OCTAVE_BANDS[a]);
  return +((values[a] as number)+t*((values[b] as number)-(values[a] as number))).toFixed(4);
 });
}
export const majorBand=(index:number)=>index%3===0||index===THIRD_OCTAVE_BANDS.length-1;
