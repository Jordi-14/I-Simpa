import { t } from './native-i18n';
import React, { useEffect, useId, useState } from 'react';
import type { NativeClient } from './native-client';
import type { CapturedSource, ComparisonMap, ResultInspection } from './native-contract.generated';
import type { NativeSurfaceSample } from './native-result-data';
export interface MappingGeometry {
    positions: number[];
    triangles: number[];
    samples?: NativeSurfaceSample[];
}
export function phaseRGB(value:number){const h=((value+180)%360+360)%360/60,c=.5,x=c*(1-Math.abs(h%2-1)),m=.3;const v=h<1?[c,x,0]:h<2?[x,c,0]:h<3?[0,c,x]:h<4?[0,x,c]:h<5?[x,0,c]:[c,0,x];return v.map(n=>n+m)}
export const mapColour = (v: number | null, min: number, max: number, difference = false, phase = false) => {
    if (v === null)
        return '#d7dfe4';
    if(phase&&!difference)return 'rgb('+phaseRGB(v).map(x=>Math.round(x*255)).join(',')+')';
    if (difference) {
        const t = Math.max(-1, Math.min(1, v / Math.max(Math.abs(min), Math.abs(max), 1e-12))), target = t < 0 ? [50, 109, 177] : [193, 69, 55];
        return 'rgb(' + target.map(x => Math.round(247 + (x - 247) * Math.abs(t))).join(',') + ')';
    }
    const t = Math.max(0, Math.min(1, (v - min) / (max - min || 1))), stops = [[54, 110, 179], [64, 173, 181], [135, 194, 112], [235, 194, 77], [201, 77, 59]], i = Math.min(3, Math.floor(t * 4)), f = t * 4 - i;
    return 'rgb(' + stops[i].map((x, j) => Math.round(x + (stops[i + 1][j] - x) * f)).join(',') + ')';
};
export function MappingGraphic({ geometry, levels, min, max, sources = [], selected = -1, onPick, label, group, difference = false, extent, unit = 'dB',contours=false }: {
    geometry: MappingGeometry;
    levels: (number | null)[];
    min: number;
    max: number;
    sources?: CapturedSource[];
    selected?: number;
    onPick?: (i: number) => void;
    label?: (i: number) => string;
    group?: (i: number) => string;
    difference?: boolean;
    extent?: [
        number,
        number,
        number,
        number
    ];
    unit?: string;
    contours?:boolean;
}) {
    const id = useId().replaceAll(':', '');
    const xyPoints = geometry.positions.reduce<number[][]>((all, v, i) => {
        if (i % 3 === 0)
            all.push([v, geometry.positions[i + 1]]);
        return all;
    }, []);
    xyPoints.push(...sources.map(s => s.positionM.slice(0, 2)));
    if (!xyPoints.length)
        return <p>{t("No captured mapping cells.")}</p>;
    const [xmin, xmax, ymin, ymax] = extent || [xyPoints.reduce((a,p)=>Math.min(a,p[0]),Infinity),xyPoints.reduce((a,p)=>Math.max(a,p[0]),-Infinity),xyPoints.reduce((a,p)=>Math.min(a,p[1]),Infinity),xyPoints.reduce((a,p)=>Math.max(a,p[1]),-Infinity)], scale = Math.min(820 / (xmax - xmin || 1), 420 / (ymax - ymin || 1)), ox = 50 + (820 - (xmax - xmin) * scale) / 2, oy = 25 + (420 - (ymax - ymin) * scale) / 2, xy = (x: number, y: number) => [ox + (x - xmin) * scale, oy + (ymax - y) * scale];
    const boundaryLines:{a:number[];b:number[]}[]=[];
    if(contours&&max>min){const edges=new Map<string,{a:number[];b:number[];value:number|null}>(),step=(max-min)/10;for(let i=0;i<levels.length;i++){const ids=geometry.triangles.slice(i*3,i*3+3),dataset=geometry.samples?.[i]?.datasetId||'';for(let j=0;j<3;j++){const a=geometry.positions.slice(ids[j]*3,ids[j]*3+3),b=geometry.positions.slice(ids[(j+1)%3]*3,ids[(j+1)%3]*3+3),key=dataset+':'+[a.map(v=>v.toFixed(6)).join(','),b.map(v=>v.toFixed(6)).join(',')].sort().join(';'),previous=edges.get(key),value=levels[i];if(previous&&previous.value!==null&&value!==null&&Math.floor((previous.value-min)/step)!==Math.floor((value-min)/step))boundaryLines.push({a,b});else if(!previous)edges.set(key,{a,b,value})}}}
    return <svg className="native-map" viewBox="0 0 920 500" aria-label="Actual native surface mapping" tabIndex={onPick ? 0 : undefined} onKeyDown={e => {
            if (!onPick || !levels.length)
                return;
            const next = e.key === 'Home' ? 0 : e.key === 'End' ? levels.length - 1 : e.key === 'ArrowRight' ? Math.min(levels.length - 1, selected + 1) : e.key === 'ArrowLeft' ? Math.max(0, selected - 1) : e.key === 'Enter' ? Math.max(0, selected) : -1;
            if (next >= 0) {
                e.preventDefault();
                onPick(next);
            }
        }}>
 {levels.map((value, i) => { const active=geometry.samples?.[selected],sample=geometry.samples?.[i],isSelected=selected===i||!!active&&sample?.datasetId===active.datasetId&&sample.cellIndex===active.cellIndex; const c = mapColour(value, min, max, difference,unit==='°'), indexes = geometry.triangles.slice(i * 3, i * 3 + 3); return <polygon id={id + '-patch-' + i} key={i} data-native-sample={i} className={isSelected ? 'selected-native-patch' : ''} points={indexes.map(n => xy(geometry.positions[n * 3], geometry.positions[n * 3 + 1]).join(',')).join(' ')} fill={c} stroke={isSelected ? '#163a55' : c} strokeWidth={isSelected ? 1.8 : .3} onClick={() => onPick?.(i)}><title>{value === null ? 'No finite recorded level' : value.toFixed(2) + ' ' + unit} · {label?.(i) || 'Patch ' + (i + 1)} · {group?.(i) || ''} {t("\u00B7 z")} {(indexes.reduce((sum, n) => sum + geometry.positions[n * 3 + 2], 0) / 3).toFixed(3)} {t("m")}</title></polygon>; })}
 {contours&&<g aria-label="Cell-boundary contours" pointerEvents="none">{boundaryLines.map((edge,i)=><path key={i} d={'M'+xy(edge.a[0],edge.a[1]).join(',')+'L'+xy(edge.b[0],edge.b[1]).join(',')} stroke="#3b5163" strokeWidth=".7" fill="none"/>)}</g>}
 {sources.map((s, i) => { const [x, y] = xy(s.positionM[0], s.positionM[1]), tag = s.label.match(/^S\d+\b/i)?.[0] || s.label.slice(0, 12); return <g key={s.id} data-captured-source={s.id}><path d={`M${x} ${y - 7}l6 11h-12Z`} fill="#b77925" stroke="white"/><text x={x + 9} y={y + (i % 2 ? -9 : 14)} fontSize="10" fill="#906124">{tag}</text><title>{t("Captured source \u00B7")} {s.label} · {s.positionM.join(', ')} {t("m")}</title></g>; })}
 </svg>;
}
export function useComparisonGeometry(client: NativeClient, map: ComparisonMap | null, difference = false) {
    const [data, setData] = useState<{
        geometry: MappingGeometry;
        levels: (number | null)[];
    } | null>(null), [error, setError] = useState('');
    useEffect(() => {
        let stopped = false;
        setData(null);
        setError('');
        if (!map)
            return;
        void (async () => {
            const positions: number[] = [], triangles: number[] = [], levels: (number | null)[] = [], samples: NativeSurfaceSample[] = [];
            for (const surface of map.surfaces) {
                const d = surface.dataset;
                if (d.kind !== 'scalar_band' || !d.sampleGeometry)
                    continue;
                const [p, t, ownership] = await Promise.all([client.buffer(d.sampleGeometry.positions), client.buffer(d.sampleGeometry.triangles),d.sampleGeometry.sampleIndices?client.buffer(d.sampleGeometry.sampleIndices):Promise.resolve(null)]);
                if (stopped)
                    return;
                const xyz = Array.from(d.sampleGeometry.positions.dtype === 'float32' ? new Float32Array(p) : new Float64Array(p)), ids = Array.from(new Uint32Array(t)), base = positions.length / 3;
                positions.push(...xyz);
                triangles.push(...ids.map(i => i + base));
                const values = difference ? surface.differences : surface.levels;
                const owners=ownership?Array.from(new Uint32Array(ownership)):values.map((_,i)=>i);
                if(ids.length!==owners.length*3||owners.some(i=>i>=values.length))throw Error('Captured comparison sample ownership mismatch');
                for(const i of owners){levels.push(values[i]);samples.push({ datasetId: d.datasetId, receiverId: d.receiverId, cellIndex: i, sampleId: d.sampleIds[i] });}
            }
            if (!stopped)
                setData({ geometry: { positions, triangles, samples }, levels });
        })().catch(e => {
            if (!stopped)
                setError(String(e));
        });
        return () => { stopped = true; };
    }, [client, map, difference]);
    return { data, error, loading: !!map && !data && !error };
}
export function CellInspector({ inspection, onClose, onBand }: {
    inspection: ResultInspection;
    onClose: () => void;
    onBand: (hz: number) => void;
}) {
    const bands=inspection.spectrum.map(b=>({...b,levelDb:inspection.referenceValue===null?b.raw:b.levelDb})),finite=bands.flatMap(b=>b.levelDb===null?[]:[b.levelDb]),minimum=finite.length?Math.min(...finite):0,maximum=finite.length?Math.max(...finite):1,isDb=inspection.referenceValue!==null||inspection.unit.includes('dB'),padding=Math.max((maximum-minimum)*.1,Math.abs(maximum)*.05,.001),low=isDb?Math.floor(minimum/10)*10:minimum-padding,high=isDb?Math.max(low+1,Math.ceil(maximum/10)*10):maximum+padding,x=(hz:number)=>30+(Math.log10(hz)-Math.log10(bands[0].band.nominalHz))/(Math.log10(bands.at(-1)!.band.nominalHz/bands[0].band.nominalHz)||1)*235,y=(v:number)=>125-(v-low)/(high-low)*100;

    let pen = false;
    const path = bands.map(b => {
        if (b.levelDb === null) {
            pen = false;
            return '';
        }
        const result = (pen ? 'L' : 'M') + x(b.band.nominalHz) + ',' + y(b.levelDb);
        pen = true;
        return result;
    }).join('');
    return <section className="native-cell-inspector" aria-label="Captured cell inspection" data-inspected-sample={inspection.sampleIndex} data-inspected-dataset={inspection.datasetId}><header><h3>{inspection.receiverLabel}</h3><button aria-label="Clear inspected patch" onClick={onClose}>×</button></header><p>{inspection.group || 'Ungrouped'} {t("\u00B7 patch")} {inspection.sampleIndex + 1}</p><p className="micro">{inspection.positionM?t('Patch centroid · native-world m'):t('Whole-project quantity')}<br />{inspection.positionM?.map(v => v.toFixed(4)).join(' · ')||'Whole-room quantity; no single spatial point'}</p><svg viewBox="0 0 290 160" role="img" aria-label="Captured patch spectrum"><path d="M30 20V125H270" fill="none" stroke="#bacbd8"/><path d={path} fill="none" stroke="#2475b7" strokeWidth="1.6"/>{bands.map(b => <g key={b.band.id} onClick={() => onBand(b.band.nominalHz)}>{b.levelDb !== null && <circle cx={x(b.band.nominalHz)} cy={y(b.levelDb)} r="3" fill="#2475b7"/>}<title>{b.band.nominalHz} {t("Hz \u00B7")} {b.levelDb ?? 'No recorded energy'}</title></g>)}<text x="30" y="149" fontSize="10">{bands[0]?.band.nominalHz} {t("Hz")}</text><text x="270" y="149" fontSize="10" textAnchor="end">{bands.at(-1)?.band.nominalHz} {t("Hz")}</text></svg><div className="native-inspection-values"><table className="data-table"><thead><tr><th>{t("Hz")}</th><th>{inspection.referenceValue?'dB':inspection.unit}</th><th>{inspection.unit}</th></tr></thead><tbody>{bands.map(b => <tr key={b.band.id} onClick={() => onBand(b.band.nominalHz)} tabIndex={0} onKeyDown={e => e.key === 'Enter' && onBand(b.band.nominalHz)}><td>{b.band.nominalHz}</td><td title={b.reason||undefined}>{b.levelDb?.toFixed(3) ?? (b.raw === 0 ? 'No energy' : 'Unavailable')}</td><td>{b.raw?.toPrecision(6) ?? 'Unavailable'}</td></tr>)}</tbody></table></div>{inspection.estimatorId&&<p className="micro">{inspection.estimatorId} · {inspection.areaM2?.toPrecision(6)} m² measured area</p>}<p className="micro">{t("Original captured values \u00B7")} {inspection.context.estimatorId}</p></section>;
}
