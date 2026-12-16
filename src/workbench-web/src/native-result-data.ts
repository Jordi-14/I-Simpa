import {NativeClient,type Dataset,type Context} from './native-client';
export interface NativeSurfaceSample {datasetId:string;receiverId:string;cellIndex:number;sampleId?:string}
/** Values/exports count measurements, independently of their drawing pieces. */
export function uniqueMeasurementIndices(samples:NativeSurfaceSample[]|undefined,count:number){
 if(!samples)return Array.from({length:count},(_,i)=>i);
 const seen=new Set<string>(),indices:number[]=[];
 for(let i=0;i<count;i++){const sample=samples[i],key=sample?sample.datasetId+':'+sample.cellIndex:'row:'+i;if(!seen.has(key)){seen.add(key);indices.push(i)}}
 return indices;
}
import {resolveFrequencySelection,type FrequencySelection} from './frequency-selection';
export function nativeSurfaceDerivationOptionsMatch(dataset:Dataset,options:object){
 if(dataset.kind==='unavailable')return false;
 const key=(value:object)=>JSON.stringify(Object.entries(value).sort(([a],[b])=>a.localeCompare(b)));
 return dataset.provenance.notes.some(note=>{if(!note.startsWith('Settings: '))return false;try{return key(JSON.parse(note.slice(10)))===key(options)}catch{return false}});
}
/** Resolve immutable total-field energy parents, independently of the displayed parameter. */
export function nativeSurfaceDerivationBases(datasets:Dataset[],displayed:Dataset[],selection:FrequencySelection){
 if(selection.kind!=='single')throw Error('Choose one captured band for surface derivation.');
 const surfaces=displayed.filter((d):d is Extract<Dataset,{kind:'scalar_band'}>=>d.kind==='scalar_band'&&d.receiverDomain==='surface_samples');
 if(!surfaces.length)throw Error('Select captured surface datasets from one run.');
 const first=surfaces[0],context=(d:typeof first)=>JSON.stringify([d.runId,d.inputHash,d.geometryHash,d.frameId]);
 if(surfaces.some(d=>context(d)!==context(first)))throw Error('Surface derivation requires one captured run and geometry.');
 return surfaces.map(d=>{
  const bases=datasets.filter((b):b is typeof first=>b.kind==='scalar_band'&&b.receiverDomain==='surface_samples'&&b.quantity.quantityId.startsWith('native.spps.surface_')&&b.quantity.referenceValue!==null&&context(b)===context(d)&&b.receiverId===d.receiverId&&b.receiverGroupPath===d.receiverGroupPath&&JSON.stringify(b.sampleIds)===JSON.stringify(d.sampleIds)&&b.bandAxis.bands.some(b=>b.nominalHz===selection.hz));
  if(bases.length!==1)throw Error('A unique immutable total-field energy capture is required for every selected surface and band.');
  return bases[0];
 });
}
export async function loadNativeSurfaceSelection(client:NativeClient,datasets:Dataset[],selection:FrequencySelection,generation:number,isCurrent:()=>boolean=()=>true,context?:Context){
 const first=datasets[0];if(!first||first.kind!=='scalar_band')throw Error('Select captured surface results.');
 const signature=(d:typeof first)=>JSON.stringify([d.runId,d.inputHash,d.geometryHash,d.frameId,d.quantity,d.bandAxis.bandwidth,d.bandAxis.convention,resolveFrequencySelection(d.bandAxis.bands,selection,d.bandAxis.bandwidth)]);
 const expected=signature(first),values:(number|null)[]=[],positions:number[]=[],triangles:number[]=[],samples:NativeSurfaceSample[]=[];
 for(const d of datasets){
  if(!isCurrent())throw new DOMException('Result selection changed','AbortError');
  if(d.kind!=='scalar_band'||!d.sampleGeometry||signature(d)!==expected)throw Error('These surface results do not share the same captured geometry, quantity and frequency definition.');
  const anchor=resolveFrequencySelection(d.bandAxis.bands,selection,d.bandAxis.bandwidth)[0].id;
  const [rows,p,t,ownership]=await Promise.all([client.values(d,anchor,generation,selection,context),client.buffer(d.sampleGeometry.positions),client.buffer(d.sampleGeometry.triangles),d.sampleGeometry.sampleIndices?client.buffer(d.sampleGeometry.sampleIndices):Promise.resolve(null)]);
  if(!isCurrent())throw new DOMException('Result selection changed','AbortError');
  const xyz=Array.from(d.sampleGeometry.positions.dtype==='float32'?new Float32Array(p):new Float64Array(p)),ids=Array.from(new Uint32Array(t));
  const owners=ownership?Array.from(new Uint32Array(ownership)):rows.map((_,i)=>i);
  if(ids.length!==owners.length*3||owners.some(i=>i>=rows.length)||ids.some(i=>i>=xyz.length/3)||xyz.some(v=>!Number.isFinite(v)))throw Error('Native mapping geometry mismatch');
  const base=positions.length/3;for(const v of xyz)positions.push(v);for(const i of ids)triangles.push(i+base);for(const cellIndex of owners){values.push(rows[cellIndex]);samples.push({datasetId:d.datasetId,receiverId:d.receiverId,cellIndex,...(d.sampleIds?.[cellIndex]?{sampleId:d.sampleIds[cellIndex]}:{})})}
 }
 return {values,geometry:{positions,triangles,samples}};
}
