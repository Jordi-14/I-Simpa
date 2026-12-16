import { t } from './native-i18n';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Button } from './components';
import type { WorkspaceReport } from './native-contract.generated';
import { nativeTableColumnUnit as unit, nativeTableAxisValue } from './native-table-semantics';
const colors = ['#267db1', '#2c9167', '#ad7445', '#9a69ab', '#bb595f'];
function save(name: string, blob: Blob) { const url = URL.createObjectURL(blob), link = document.createElement('a'); link.href = url; link.download = name; link.click(); setTimeout(() => URL.revokeObjectURL(url), 2000); }
function axis(value: unknown, index: number) {
    if (typeof value === 'number')
        return value;
    const match = String(value).match(/^([-+\d.eE]+)\s*(Hz|ms|s)$/);
    return match ? Number(match[1]) * (match[2] === 'ms' ? .001 : 1) : index;
}
/** Shared raw-table chart; mixed units are never silently put on one axis. */
export function NativeTablePlot({ report, onSave, definition }: {
    report: WorkspaceReport;
    definition?: Record<string, unknown> | null;
    onSave?: (definition: Record<string, unknown>) => void | Promise<void>;
}) {
    const [curveStyles,setCurveStyles]=useState<Record<string,{label?:string;color?:string}>>({}),[xColumn,setXColumn]=useState(0),[firstRow,setFirstRow]=useState(1),[lastRow,setLastRow]=useState(report.rows.length),[fontSize,setFontSize]=useState(12);
    const numeric = report.columns.map((_, i) => i).filter(i => i > 0 && report.rows.some(r => typeof r.values[i] === 'number'));
    const [columns, setColumns] = useState<number[]>([]), [style, setStyle] = useState('line'), [logX, setLogX] = useState(false), [reference, setReference] = useState<{
        name: string;
        points: {
            x: number;
            y: number;
        }[];
        unit: string;
    } | null>(null), [error, setError] = useState(''), [name, setName] = useState(''), [saving, setSaving] = useState(false);
    const svg = useRef<SVGSVGElement | null>(null);
    useEffect(() => { setColumns(numeric.slice(0,1));setReference(null);setError('');setFirstRow(1);setLastRow(report.rows.length);setXColumn(0);setCurveStyles({}); }, [report.title, report.asset?.sha256]);
    useEffect(() => {
        if(!definition||definition.sourceSha256&&definition.sourceSha256!==report.asset?.sha256)return;
        if(definition.curveStyles&&typeof definition.curveStyles==='object')setCurveStyles(definition.curveStyles as typeof curveStyles);
        if(Number.isInteger(definition.xColumn))setXColumn(Math.max(0,Math.min(report.columns.length-1,Number(definition.xColumn))));
        if(Number.isFinite(definition.firstRow))setFirstRow(Math.max(1,Number(definition.firstRow)));
        if(Number.isFinite(definition.lastRow))setLastRow(Math.min(report.rows.length,Number(definition.lastRow)));
        if(Number.isFinite(definition.fontSize))setFontSize(Math.max(10,Math.min(24,Number(definition.fontSize))));
        const names = Array.isArray(definition.columns) ? definition.columns : [];
        setColumns(names.flatMap(name => { const i = report.columns.indexOf(String(name)); return i >= 0 ? [i] : []; }));
        setStyle(definition.style === 'points' ? 'points' : 'line');
        setLogX(definition.logX === true);
        const r = definition.reference as {
            name: string;
            points: {
                x: number;
                y: number;
            }[];
            unit: string;
        } | null;
        if (r && typeof r.name === 'string' && typeof r.unit === 'string' && Array.isArray(r.points) && r.points.length <= 100000 && r.points.every(p => Number.isFinite(p.x) && Number.isFinite(p.y)))
            setReference(r);
    }, [definition, report.title, report.asset?.sha256]);
    const physicalAxis = report.rows.some(r => typeof r.values[xColumn] === 'string' && /^[\d.eE+-]+\s*(Hz|ms|s)$/.test(r.values[xColumn]));
    const currentUnit = columns.length ? unit(report.columns[columns[0]], report) : '', series = useMemo(() => columns.map(column => ({ name: report.columns[column], label:curveStyles[report.columns[column]]?.label||report.columns[column],points: report.rows.slice(Math.max(0,firstRow-1),Math.max(firstRow,lastRow)).flatMap((r, i) => typeof r.values[column] === 'number' && Number.isFinite(r.values[column]) && (!physicalAxis || typeof r.values[xColumn] === 'string' && /^[\d.eE+-]+\s*(Hz|ms|s)$/.test(r.values[xColumn])) ? [{ x: axis(r.values[xColumn],i+firstRow-1), y: r.values[column] as number }] : []) })), [columns,report,curveStyles,xColumn,firstRow,lastRow]);
    const curveColor=(key:string,index:number)=>/^#[0-9a-f]{6}$/i.test(curveStyles[key]?.color||'')?curveStyles[key].color!:colors[index%colors.length];
    const all = [...series.flatMap(s => s.points), ...(reference?.points || [])].filter(p => !logX || p.x > 0), xs = all.map(p => logX ? Math.log10(p.x) : p.x), ys = all.map(p => p.y), xmin = xs.reduce((a, b) => Math.min(a, b), Infinity), xmax = xs.reduce((a, b) => Math.max(a, b), -Infinity), ymin = ys.reduce((a, b) => Math.min(a, b), Infinity), ymax = ys.reduce((a, b) => Math.max(a, b), -Infinity), x = (v: number) => 55 + ((logX ? Math.log10(v) : v) - xmin) / (xmax - xmin || 1) * 800, y = (v: number) => 235 - (v - ymin) / (ymax - ymin || 1) * 200;
    const render = (points: {
        x: number;
        y: number;
    }[], color: string, key: string) => <g key={key}>{style === 'points' || points.length===1 ? points.filter(p => !logX || p.x > 0).map((p, i) => <circle key={i} cx={x(p.x)} cy={y(p.y)} r={2.2} fill={color}/>) : <path fill="none" stroke={color} strokeWidth="1.6" d={points.filter(p => !logX || p.x > 0).map((p, i) => (i ? 'L' : 'M') + x(p.x) + ',' + y(p.y)).join(' ')}/>}</g>;
    useEffect(() => { setReference(old => old && old.unit !== currentUnit ? null : old); }, [currentUnit]);
    const exportSvg = () => {
        if (!svg.current)
            return;
        const text = new XMLSerializer().serializeToString(svg.current);
        save('isimpa-curve.svg', new Blob([text], { type: 'image/svg+xml' }));
    };
    if (!numeric.length || report.title === 'Captured mesh' && report.geometry)
        return null;
    return <section className="native-table-plot" aria-label="Retained table plot"><div className="native-actions">{numeric.map(i => <label className="check" key={i}><input type="checkbox" checked={columns.includes(i)} disabled={!columns.includes(i) && columns.length > 0 && unit(report.columns[i], report) !== currentUnit} onChange={e => setColumns(old => e.target.checked ? [...old, i] : old.filter(c => c !== i))}/>{report.columns[i].replace(/[\r\n]/g, ' · ')}</label>)}</div><div className="native-actions"><label className="field">X axis<select aria-label="Native plot X axis" value={xColumn} onChange={e=>setXColumn(Number(e.target.value))}>{report.columns.map((c,i)=><option key={i} value={i}>{c.replace(/[\r\n]/g,' · ')}</option>)}</select></label><label className="field">First row<input type="number" min="1" max={lastRow} value={firstRow} onChange={e=>{const n=e.target.valueAsNumber;if(Number.isInteger(n)&&n>=1&&n<=lastRow)setFirstRow(n)}}/></label><label className="field">Last row<input type="number" min={firstRow} max={report.rows.length} value={lastRow} onChange={e=>{const n=e.target.valueAsNumber;if(Number.isInteger(n)&&n>=firstRow&&n<=report.rows.length)setLastRow(n)}}/></label><label className="field">Chart font · px<input type="number" min="10" max="24" value={fontSize} onChange={e=>{const n=e.target.valueAsNumber;if(n>=10&&n<=24)setFontSize(n)}}/></label><Button onClick={()=>{setFirstRow(1);setLastRow(report.rows.length);setXColumn(0);setLogX(false)}}>Reset view</Button><label className="check"><input type="checkbox" checked={logX} onChange={e => setLogX(e.target.checked)}/>{t("Logarithmic X")}</label><label className="field">{t("Style")}<select value={style} onChange={e => setStyle(e.target.value)}><option value="line">{t("Lines")}</option><option value="points">{t("Points")}</option></select></label><Button disabled={!all.length} onClick={exportSvg}>{t("Export SVG")}</Button><Button disabled={!all.length} onClick={() => { const escape = (v: unknown) => String(v ?? 'Unavailable').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('\"', '&quot;'); const html = '<!doctype html><meta charset=\"utf-8\"><title>' + escape(report.title) + '</title><style>body{font:14px system-ui;color:#284052;margin:32px}svg{width:100%;max-height:420px}table{border-collapse:collapse;width:100%}td,th{padding:5px;border-bottom:1px solid #dae2e8;text-align:right}th:first-child,td:first-child{text-align:left}@media print{body{margin:0}tr{break-inside:avoid}}</style><h1>' + escape(report.title) + '</h1><p>Source SHA-256: ' + escape(report.asset?.sha256 || 'See source catalog') + '</p>' + report.notices.map(n => '<p>' + escape(n) + '</p>').join('') + (svg.current?.outerHTML || '') + '<p>' + series.map(s => escape(s.name)).join(' · ') + '</p>' + (reference ? '<p>Reference overlay: ' + escape(reference.name) + ' · ' + escape(reference.unit) + '</p>' : '') + '<table><thead><tr>' + report.columns.map(c => '<th>' + escape(c) + '</th>').join('') + '</tr></thead><tbody>' + report.rows.map(r => '<tr>' + r.values.map(v => '<td>' + escape(v) + '</td>').join('') + '</tr>').join('') + '</tbody></table>'; save('isimpa-retained-report.html', new Blob([html], { type: 'text/html' })); }}>{t("Export table report")}</Button><Button disabled={!all.length} onClick={() => {
            if (!svg.current)
                return;
            const text = new XMLSerializer().serializeToString(svg.current), url = URL.createObjectURL(new Blob([text], { type: 'image/svg+xml' })), img = new Image();
            img.onload = () => {
                const c = document.createElement('canvas');
                c.width = 1800;
                c.height = 560;
                const ctx = c.getContext('2d')!;
                ctx.fillStyle = 'white';
                ctx.fillRect(0, 0, c.width, c.height);
                ctx.drawImage(img, 0, 0, c.width, c.height);
                URL.revokeObjectURL(url);
                c.toBlob(blob => {
                    if (blob)
                        save('isimpa-curve.png', blob);
                });
            };
            img.onerror = () => { URL.revokeObjectURL(url); setError('The chart image could not be rendered.'); };
            img.src = url;
        }}>{t("Export PNG")}</Button></div>
 {all.length > 0 && <svg ref={svg} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 280" role="img" aria-label="Native retained multi-series chart"><rect width="900" height="280" fill="white"/><path d="M50 25V240H870" fill="none" stroke="#9db2c2"/>{series.map((s, i) => render(s.points,curveColor(s.name,i),s.name))}{reference && render(reference.points, '#a94e57', 'reference')}<text x="55" y="18" fontSize={fontSize} fill="#344b5c">{currentUnit} · {nativeTableAxisValue(ymin)} … {nativeTableAxisValue(ymax)}</text><text x="50" y="263" fontSize={fontSize}>{(logX ? 10 ** xmin : xmin).toPrecision(4)}</text><text x="870" y="263" fontSize={fontSize} textAnchor="end">{(logX ? 10 ** xmax : xmax).toPrecision(4)}</text></svg>}
 <details><summary>Curve labels and colours</summary>{series.map((series,index)=><div className="two-fields" key={series.name}><label className="field">{series.name.replace(/[\r\n]/g,' · ')}<input aria-label={'Curve label '+index} value={series.label} onChange={e=>setCurveStyles(old=>({...old,[series.name]:{...old[series.name],label:e.target.value}}))}/></label><label className="field">Colour<input type="color" aria-label={'Curve colour '+index} value={curveColor(series.name,index)} onChange={e=>setCurveStyles(old=>({...old,[series.name]:{...old[series.name],color:e.target.value}}))}/></label></div>)}</details>
 <div className="plot-key">{series.map((s, i) => <span key={s.name} style={{ color:curveColor(s.name,i) }}>{s.label.replace(/[\r\n]/g,' · ')}</span>)}{reference && <span style={{ color: '#a94e57' }}>{reference.name} {t("\u00B7 reference")}</span>}</div>
 <details><summary>{t("Reference curve")}</summary><p className="micro">{t("CSV columns: x,y,unit. X must use the same physical axis; the unit must match the selected result. Curves retain their own sampling.")}</p><input aria-label="Reference curve CSV" type="file" accept=".csv" onChange={async (e) => {
            const file = e.target.files?.[0];
            if (!file)
                return;
            try {
                if (file.size > 8 * 1024 * 1024)
                    throw Error('Use a reference CSV below 8 MiB.');
                const lines = (await file.text()).trim().split(/\r?\n/), headers = lines.shift()?.split(',');
                if (headers?.join(',') !== 'x,y,unit')
                    throw Error('Use exactly x,y,unit CSV columns.');
                const units = new Set<string>(), points = lines.map(line => { const [x, y, u] = line.split(','); units.add(u?.trim()); return { x: Number(x), y: Number(y) }; });
                if (!points.length || points.some(p => !Number.isFinite(p.x) || !Number.isFinite(p.y)) || units.size !== 1 || !units.has(currentUnit) || currentUnit === 'native value')
                    throw Error('Reference values must be finite and declare the same known unit as the selected column.');
                setReference({ name: file.name, points, unit: currentUnit });
                setError('');
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}/><Button disabled={!reference} onClick={() => setReference(null)}>{t("Remove reference")}</Button></details>
 {onSave && <div className="native-actions"><label className="field">{t("Plot name")}<input value={name} onChange={e => setName(e.target.value)}/></label><Button disabled={!name.trim() || !columns.length || saving} onClick={async () => {
                setSaving(true);
                setError('');
                try {
                    await onSave({ name, sourceSha256: report.asset?.sha256 || null, sourceTitle: report.title, columns:columns.map(i=>report.columns[i]),style,logX,reference,curveStyles,xColumn,firstRow,lastRow,fontSize });
                }
                catch (e) {
                    setError((e as Error).message);
                }
                finally {
                    setSaving(false);
                }
            }}>{saving ? 'Saving plot…' : 'Save plot definition'}</Button></div>}{error && <p role="alert">{error}</p>}
 </section>;
}
