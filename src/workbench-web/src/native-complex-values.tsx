import { legendLimits, manualLegendRange, type LegendRange } from './result-legend-range';
import React, { useEffect, useId, useRef, useState } from 'react';
import type { NativeClient, Dataset, Job, ProjectSnapshot } from './native-client';
import { jobHasResults } from './native-job-progress';
import './native-complex-values.css';
type Transfer = Extract<Dataset, {
    kind: 'complex_transfer';
}>;
type Curve = {
    dataset: Transfer;
    label: string;
    hz: number[];
    real: number[];
    imag: number[];
    valid: number[];
    phaseValid: number[];
};
const colours = ['#246fb0', '#d07328'];
const escape = (s: unknown) => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
function download(name: string, content: string, type: string) { const url = URL.createObjectURL(new Blob([content], { type })), a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 2000); }
function phase(curve: Curve, unwrap: boolean) {
    let previous: number | null = null, offset = 0;
    return curve.real.map((r, i) => {
        if (!curve.phaseValid[i]) {
            previous = null;
            offset = 0;
            return null;
        }
        const p = Math.atan2(curve.imag[i], r) * 180 / Math.PI;
        if (unwrap && previous !== null) {
            if (p - previous > 180)
                offset -= 360;
            else if (p - previous < -180)
                offset += 360;
        }
        previous = p;
        return p + (unwrap ? offset : 0);
    });
}
const magnitude = (c: Curve) => c.real.map((r, i) => c.phaseValid[i] && Math.hypot(r, c.imag[i]) > 0 ? 20 * Math.log10(Math.hypot(r, c.imag[i]) / 20e-6) : null);
export function NativeComplexValues({ client, project, jobs, datasets, dataset, frequency, onFrequency, onProject, onError, raw, range, onRangeChange, unwrap, onUnwrap }: {
    client: NativeClient;
    project: ProjectSnapshot;
    jobs: Job[];
    datasets: Dataset[];
    dataset: Transfer;
    frequency: number;
    onFrequency: (hz: number) => void;
    onProject: (p: ProjectSnapshot) => void;
    onError: (e: string) => void;
    raw: boolean;
    range: LegendRange;
    onRangeChange: (range: LegendRange) => void;
    unwrap: boolean;
    onUnwrap: (value: boolean) => void;
}) {
    const saved = project.directView, [curves, setCurves] = useState<Curve[]>([]), [candidates, setCandidates] = useState<Transfer[]>([]), [overlay, setOverlay] = useState(saved?.datasetId === dataset.datasetId ? saved.overlayDatasetId || '' : ''), [name, setName] = useState(saved?.name || 'Direct transfer inspection'), [loading, setLoading] = useState(false), [saving, setSaving] = useState(false), [loadingOptions, setLoadingOptions] = useState(true);
    const root = useRef<HTMLDivElement>(null), clip = useId().replaceAll(':', '');
    const load = async (d: Transfer): Promise<Curve> => { const [r, i, m, p] = await Promise.all([client.buffer(d.real), client.buffer(d.imaginary), client.buffer(d.validity), client.buffer(d.phaseValidity || d.validity)]); return { dataset: d, label: 'Run ' + (jobs.findIndex(j => j.runId === d.runId) + 1) + ' · ' + d.receiverLabel + ' · ' + d.quantityLabel, hz: d.bandAxis.bands.map(b => b.nominalHz), real: Array.from(d.real.dtype === 'float32' ? new Float32Array(r) : new Float64Array(r)), imag: Array.from(d.imaginary.dtype === 'float32' ? new Float32Array(i) : new Float64Array(i)), valid: Array.from(new Uint8Array(m)), phaseValid: Array.from(new Uint8Array(p)) }; };
    useEffect(() => {
        let stopped = false;
        setLoadingOptions(true);
        setCandidates([]);
        const runs = jobs.filter(jobHasResults);
        void (async () => {
            const all: Dataset[] = [];
            for (const j of runs) {
                all.push(...(j.runId === dataset.runId ? datasets : await client.command<Dataset[]>('result.list', { runId: j.runId }, project.context)));
            }
            if (!stopped)
                setCandidates(all.filter((d): d is Transfer => d.kind === 'complex_transfer' && d.datasetId !== dataset.datasetId && d.quantity.quantityId === dataset.quantity.quantityId && d.quantity.unit === dataset.quantity.unit && d.quantity.calibration === dataset.quantity.calibration && d.quantity.normalization === dataset.quantity.normalization && !!d.positionM?.every((x, k) => Math.abs(x - dataset.positionM![k]) < 1e-5) && jobs.find(j => j.runId === d.runId)?.capture.executableHash === jobs.find(j => j.runId === dataset.runId)?.capture.executableHash && d.bandAxis.bands.some(b => dataset.bandAxis.bands.some(a => a.nominalHz === b.nominalHz))));
        })().catch(e => {
            if (!stopped)
                onError(String(e));
        }).finally(() => { if (!stopped)
            setLoadingOptions(false); });
        return () => { stopped = true; };
    }, [dataset.datasetId, jobs.length]);
    useEffect(() => {
        let stopped = false;
        setLoading(true);
        setCurves([]);
        void (async () => {
            const a = await load(dataset), b = candidates.find(d => d.datasetId === overlay);
            const loaded = b ? [a, await load(b)] : [a];
            if (!stopped)
                setCurves(loaded);
        })().catch(e => {
            if (!stopped)
                onError(String(e));
        }).finally(() => {
            if (!stopped)
                setLoading(false);
        });
        return () => { stopped = true; };
    }, [dataset.datasetId, overlay, candidates]);
    const phases = curves.map(c => phase(c, unwrap)), magnitudes = curves.map(magnitude), finite = magnitudes.flat().filter((v): v is number => v !== null), bounds = legendLimits(range, finite), lo = bounds.min, hi = bounds.max, pv = phases.flat().filter((v): v is number => v !== null), plo = unwrap && pv.length ? Math.floor(Math.min(...pv) / 180) * 180 : -180, phi = unwrap && pv.length ? Math.max(plo + 180, Math.ceil(Math.max(...pv) / 180) * 180) : 180, hzs = curves.flatMap(c => c.hz), fmin = hzs.length ? Math.min(...hzs) : 20, fmax = hzs.length ? Math.max(...hzs) : 20000;
    const x = (f: number) => fmax === fmin ? 490 : 80 + 820 * Math.log(f / fmin) / (Math.log(fmax / fmin) || 1), y = (v: number, phasePlot: boolean) => phasePlot ? 490 - (v - plo) / (phi - plo) * 180 : 250 - (v - lo) / (hi - lo) * 180;
    function path(c: Curve, values: (number | null)[], plot: boolean) {
        let previous: number | null = null;
        return values.map((v, i) => {
            if (v === null) {
                previous = null;
                return '';
            }
            const start = previous === null || plot && !unwrap && Math.abs(v - previous) > 180;
            previous = v;
            return (start ? 'M' : 'L') + x(c.hz[i]).toFixed(3) + ',' + y(v, plot).toFixed(3);
        }).join(' ');
    }
    const metadata = () => ({ format: 'isimpa.direct-transfer-report/1', name, unwrap, selectedFrequencyHz: frequency, magnitudeRange: range, phaseConvention: 'exp(-j 2π f delay); degrees; nearest-angle unwrapping restarts after gaps and requires sufficiently dense frequency samples', reference: 'RMS Pa per unit RMS input; magnitude dB re 20 µPa', curves: curves.map(c => ({ ...c, provenance: c.dataset.provenance })) });
    function csv() { const quote = (v: unknown) => '"' + String(v ?? '').replaceAll('"', '""') + '"'; download('direct-transfer.csv', ['# ' + JSON.stringify(metadata()), 'run,dataset,receiver,frequency_hz,real_pa,imaginary_pa,magnitude_db_re_20uPa,phase_deg,pressure_valid,phase_valid', ...curves.flatMap((c, k) => c.hz.map((f, i) => [c.dataset.runId, c.dataset.datasetId, c.dataset.receiverId, f, c.real[i], c.imag[i], magnitudes[k][i], phases[k][i], !!c.valid[i], !!c.phaseValid[i]].map(quote).join(',')))].join('\n'), 'text/csv'); }
    function svg() {
        const node = root.current?.querySelector('svg');
        if (!node)
            return '';
        const copy = node.cloneNode(true) as SVGSVGElement;
        copy.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
        const m = document.createElementNS('http://www.w3.org/2000/svg', 'metadata');
        m.textContent = JSON.stringify(metadata());
        copy.prepend(m);
        return new XMLSerializer().serializeToString(copy);
    }
    function report() { download('direct-transfer-report.html', '<!doctype html><meta charset="utf-8"><title>' + escape(name) + '</title><style>body{font:15px system-ui;color:#263e50;max-width:1100px;margin:32px auto}svg{width:100%}pre{white-space:pre-wrap;overflow-wrap:anywhere}button{padding:10px}@media print{button{display:none}}</style><button onclick="print()">Print / Save PDF</button><h1>' + escape(name) + '</h1><p>Direct point field · discrete frequencies · RMS input. No reflections or diffraction. Phase is input-specific; independent inputs have no combined phase.</p>' + '<ul>' + curves.map((c, k) => '<li style="color:' + colours[k] + '">' + escape(c.label) + '</li>').join('') + '</ul><p>Magnitude ' + lo + '–' + hi + ' dB; ' + (unwrap ? 'nearest-angle unwrapped' : 'wrapped') + ' phase. Selected marker: ' + frequency + ' Hz.</p>' + svg() + '<details><summary>Captured values and provenance</summary><pre>' + escape(JSON.stringify(metadata(), null, 2)) + '</pre></details>', 'text/html'); }
    useEffect(() => {
        const handler = (event: Event) => {
            const kind = (event as CustomEvent).detail;
            if (kind === 'csv')
                csv();
            else if (kind === 'figure')
                download('direct-transfer.svg', svg(), 'image/svg+xml');
            else if (kind === 'report')
                report();
        };
        window.addEventListener('isimpa-direct-export', handler);
        return () => window.removeEventListener('isimpa-direct-export', handler);
    });
    async function save() {
        setSaving(true);
        try {
            const p = await client.command<ProjectSnapshot>('workspace.apply', { action: 'direct-view', text: JSON.stringify({ datasetId: dataset.datasetId, overlayDatasetId: overlay || null, unwrap, name, frequencyHz: frequency, magnitudeRange: range.mode === 'manual' ? { min: range.min, max: range.max } : null }) }, project.context);
            onProject(p);
        }
        catch (e) {
            onError(String(e));
        }
        finally {
            setSaving(false);
        }
    }
    return <div ref={root} className="native-complex-values" aria-label="Complex pressure transfer" aria-busy={loading || loadingOptions}><div className="native-complex-toolbar"><label>Overlay at the same receiver<select aria-label="Transfer overlay" value={overlay} onChange={e => setOverlay(e.target.value)}><option value="">Single transfer</option>{candidates.map(d => <option key={d.datasetId} value={d.datasetId}>Run {jobs.findIndex(j => j.runId === d.runId) + 1} · {d.receiverLabel}</option>)}</select></label><label className="check"><input type="checkbox" aria-label="Unwrap phase" title="Nearest-angle unwrapping. Dense frequency samples are needed to resolve complete phase cycles." checked={unwrap} onChange={e => onUnwrap(e.target.checked)}/>Unwrap phase</label><label>Inspection name<input aria-label="Transfer inspection name" value={name} onChange={e => setName(e.target.value)}/></label><button disabled={saving || loading || loadingOptions} onClick={() => void save()}>Save inspection</button></div>{loading || loadingOptions ? <p role="status">Loading captured complex channels…</p> : <><div className="native-complex-toolbar"><label>Magnitude minimum · dB<input aria-label="Transfer minimum" type="number" value={lo} onChange={e => {
                if (Number.isFinite(e.target.valueAsNumber) && e.target.valueAsNumber < hi)
                    onRangeChange(manualLegendRange(e.target.valueAsNumber, hi));
            }}/></label><label>Magnitude maximum · dB<input aria-label="Transfer maximum" type="number" value={hi} onChange={e => {
                if (Number.isFinite(e.target.valueAsNumber) && e.target.valueAsNumber > lo)
                    onRangeChange(manualLegendRange(lo, e.target.valueAsNumber));
            }}/></label><button aria-pressed={range.mode === 'auto'} onClick={() => onRangeChange({ mode: 'auto' })}>Auto magnitude range</button></div><svg viewBox="0 0 960 555" role="img" aria-label="Transfer magnitude and phase" style={{ background: 'white', fontFamily: 'system-ui', fontSize: 12 }}><defs><clipPath id={clip + 'm'}><rect x="80" y="60" width="820" height="190"/></clipPath><clipPath id={clip + 'p'}><rect x="80" y="310" width="820" height="180"/></clipPath></defs><text x="80" y="28" fill="#263e50">Magnitude · dB re 20 µPa per unit RMS input</text><text x="80" y="286" fill="#263e50">{unwrap ? 'Unwrapped' : 'Wrapped'} phase · degrees</text>{[false, true].map(plot => <g key={String(plot)}>{[0, .25, .5, .75, 1].map(t => { const v = plot ? plo + t * (phi - plo) : lo + t * (hi - lo); return <g key={t}><path d={'M80 ' + y(v, plot) + 'H900'} stroke="#dce5eb"/><text x="70" y={y(v, plot) + 4} textAnchor="end" fill="#587083">{v.toFixed(0)}</text></g>; })}{curves.map((c, k) => <path clipPath={'url(#' + clip + (plot ? 'p' : 'm') + ')'} key={c.dataset.datasetId} data-transfer-curve={k} d={path(c, plot ? phases[k] : magnitudes[k], plot)} fill="none" stroke={colours[k]} strokeWidth="1.7"/>)}{curves.flatMap((c, k) => c.hz.length <= 12 ? c.hz.map((f, i) => { const v = (plot ? phases[k] : magnitudes[k])[i]; return v === null ? null : <circle clipPath={'url(#' + clip + (plot ? 'p' : 'm') + ')'} key={c.dataset.datasetId + f} cx={x(f)} cy={y(v, plot)} r="3" fill={colours[k]}/>; }) : [])}</g>)}<path d={'M' + x(frequency) + ' 60V500'} stroke="#7f93a0" strokeDasharray="4 4"/>{[...new Set([fmin, ...[50, 100, 200, 500, 1000, 2000, 5000, 10000].filter(f => f > fmin * 1.25 && f < fmax / 1.25), fmax])].map(f => <text key={f} x={x(f)} y="520" textAnchor="middle" fill="#587083">{f >= 1000 ? f / 1000 + 'k' : f}</text>)}<text x="925" y="520" fill="#587083">Hz</text>{curves[0]?.hz.map((f, i) => <rect key={f} x={x(f) - 3} y="60" width="6" height="440" fill="transparent" onClick={() => onFrequency(f)}><title>{f} Hz · {magnitudes[0][i]?.toFixed(3) ?? 'Unavailable'} dB · {phases[0][i]?.toFixed(3) ?? 'Undefined near null'}°</title></rect>)}</svg><div className="native-complex-legend">{curves.map((c, k) => <span key={c.dataset.datasetId} style={{ color: colours[k] }}>{c.label}</span>)}</div><p className="micro">Magnitude gaps below the numerical near-null threshold retain their raw complex values. Phase is undefined there. Gaps remain gaps; unwrapping restarts after each gap. Overlays require the same input/source identity, receiver position, unit and kernel.</p>{raw && <table className="data-table"><thead><tr><th>Frequency · Hz</th><th>Real · Pa</th><th>Imaginary · Pa</th><th>Magnitude · dB</th><th>Phase · °</th></tr></thead><tbody>{curves[0]?.hz.map((f, i) => <tr key={f} onClick={() => onFrequency(f)} className={f === frequency ? 'selected' : ''}><td>{f}</td><td>{curves[0].real[i]}</td><td>{curves[0].imag[i]}</td><td>{magnitudes[0][i]?.toFixed(3) ?? 'Unavailable'}</td><td>{phases[0][i]?.toFixed(3) ?? 'Undefined near null'}</td></tr>)}</tbody></table>}</>}</div>;
}
