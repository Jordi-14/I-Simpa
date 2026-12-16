import type { WorkspaceReport } from './native-contract.generated';
const units=new Set(['s','ms','Hz','m','m²','m³','Pa','Pa²','Pa²·m²','W/m²','dB','dB SPL','dB(A)','dB re 20 µPa','%','1','STI']);
export function nativeTableAxisValue(value:number){return value===0?'0':Math.abs(value)<.001||Math.abs(value)>=1e6?value.toExponential(3):value.toFixed(3)}
/** Use declared column units before any format-specific value-column fallback. */
export function nativeTableColumnUnit(label:string,report:WorkspaceReport){
 const declared=label.split(/[\r\n]| · /).at(-1)?.trim()||'';
 if(units.has(declared))return declared;
 if(report.valueUnit&&/^native value$/i.test(label.trim()))return report.valueUnit;
 if(/\.recps?$/i.test(report.asset?.name||'')&&!/time/i.test(label))return 'Pa²';
 return 'native value';
}
