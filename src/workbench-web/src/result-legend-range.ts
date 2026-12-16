// View state, independent of result queries. A manual edit freezes both bounds.
export type LegendRange={mode:'auto'}|{mode:'manual';min:number;max:number};
export function legendLimits(range:LegendRange,levels:number[]):{min:number;max:number}{
 if(range.mode==='manual')return {min:range.min,max:range.max};
 const finite=levels.filter(Number.isFinite);
 return {min:finite.length?Math.floor(Math.min(...finite)/5)*5:30,max:finite.length?Math.ceil(Math.max(...finite)/5)*5+1:80};
}
export function manualLegendRange(min:number,max:number):LegendRange{
 if(!Number.isFinite(min)||!Number.isFinite(max)||min>=max)throw Error('Legend minimum must be below maximum.');
 return {mode:'manual',min,max};
}
