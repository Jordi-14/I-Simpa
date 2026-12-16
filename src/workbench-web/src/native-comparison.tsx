import { t } from './native-i18n';
import { displayedUnit } from './native-scalar-values';
import { nativeResultViews } from './native-result-controls';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import type { NativeClient, ProjectSnapshot, Job, Dataset } from './native-client';
import type { ComparisonDefinition, ComparisonResult, ResultInspection } from './native-contract.generated';
import { Button } from './components';
import { ResultGroupFilter } from './result-group-filter';
import { resultGroupOptions } from './result-group-selection';
import { FrequencySelector } from './frequency-selector';
import { MappingGraphic, useComparisonGeometry, CellInspector } from './native-mapping';
import { EnergyResponseChart } from './energy-response-chart';
import { jobHasResults } from './native-job-progress';
import { ResultsRibbon, type ResultMode } from './workbench-chrome';
import './native-study.css';
export const defaultComparison = (jobs: Job[], kind: ComparisonDefinition['kind'] = 'maps'): ComparisonDefinition => { const done = jobs.filter(jobHasResults); return { id: crypto.randomUUID(), name: 'Baseline vs alternative', referenceRunId: done.at(-2)?.runId || done[0]?.runId || '', alternativeRunId: done.at(-1)?.runId || '', kind, metric: 'total_spl', frequencySelection: { kind: 'single', hz: 1000 }, groups: null, referenceReceiverId: null, alternativeReceiverId: null, pairing: 'matched', view: kind === 'maps' ? 'side' : 'overlay', relative: false, legend: { mode: 'auto', min: 40, max: 80, differenceLimit: 6 } }; };
const bounds = (values: (number | null)[]) => {
    const finite = values.filter((v): v is number => v !== null && Number.isFinite(v));
    if (!finite.length)
        return [0, 1] as const;
    const min = Math.floor(Math.min(...finite));
    return [min, Math.max(min + 1, Math.ceil(Math.max(...finite)))] as const;
};
export function ChangedInputs({ result }: {
    result: ComparisonResult;
}) { return <details className="native-comparison-inputs"><summary>{t("Changed inputs \u00B7")} {result.changes.length}</summary>{!result.changes.length ? <p>{t("No captured acoustic or numerical input differences.")}</p> : <table className="native-change-table"><thead><tr><th>{t("Item")}</th><th>{t("Reference A")}</th><th>{t("Alternative B")}</th></tr></thead><tbody>{result.changes.map((c, i) => <tr key={i}><th>{c.label}<br /><small>{c.category}</small></th><td><pre>{c.before}</pre></td><td><pre>{c.after}</pre></td></tr>)}</tbody></table>}</details>; }
export function NativeComparison({ client, project, jobs, mode, onMode, definition, onDefinition, onProjectChange, onReport, onError }: {
    client: NativeClient;
    project: ProjectSnapshot;
    jobs: Job[];
    mode: ResultMode;
    onMode: (mode: ResultMode) => void;
    definition: ComparisonDefinition;
    onDefinition: (value: ComparisonDefinition) => void;
    onProjectChange: (p: ProjectSnapshot) => void;
    onReport: () => void;
    onError: (error: string) => void;
}) {
    const [queryError,setQueryError]=useState('');
    const [result, setResult] = useState<ComparisonResult | null>(null), [busy, setBusy] = useState(false), [saving, setSaving] = useState(false), [historyOpen, setHistoryOpen] = useState(false), [leftData, setLeftData] = useState<Dataset[]>([]), [rightData, setRightData] = useState<Dataset[]>([]), [inspection, setInspection] = useState<ResultInspection | null>(null), [trace, setTrace] = useState<'bins' | 'decay'>('bins');
    const version = useRef(0);
    const specKey = JSON.stringify([definition.referenceRunId, definition.alternativeRunId, definition.kind, definition.quantityId, definition.frequencySelection, definition.groups, definition.referenceReceiverId, definition.alternativeReceiverId, definition.pairing, definition.relative]), done = jobs.filter(jobHasResults), ready = done.some(j => j.runId === definition.referenceRunId) && done.some(j => j.runId === definition.alternativeRunId);
    const patch = (value: Partial<ComparisonDefinition>) => onDefinition({ ...definition, ...value });
    useEffect(() => {
        if (!ready)
            return;
        let stopped = false;
        Promise.all([client.command<Dataset[]>('result.list', { runId: definition.referenceRunId }, project.context), client.command<Dataset[]>('result.list', { runId: definition.alternativeRunId }, project.context)]).then(([a, b]) => {
            if (!stopped) {
                setLeftData(a);
                setRightData(b);
            }
        }).catch(e => {
            if (!stopped)
                onError(String(e));
        });
        return () => { stopped = true; };
    }, [definition.referenceRunId, definition.alternativeRunId, ready]);
    useEffect(() => {
        if (!ready) {
            setResult(null);
            return;
        }
        const generation = ++version.current;
        setBusy(true);
        setQueryError('');
        setResult(null);
        setInspection(null);
        client.command<ComparisonResult>('comparison.query', { definition }, project.context).then(next => {
            if (generation === version.current)
                setResult(next);
        }).catch(e => {
            if (generation === version.current)
                setQueryError(String(e));
        }).finally(() => {
            if (generation === version.current)
                setBusy(false);
        });
        return () => { version.current++; };
    }, [specKey, ready, project.context.documentId, project.context.revision]);
    const left = useComparisonGeometry(client, result?.referenceMap || null), right = useComparisonGeometry(client, result?.alternativeMap || null), difference = useComparisonGeometry(client, result?.referenceMap || null, true);
    const groups = resultGroupOptions([...leftData, ...rightData].flatMap(d => d.kind === 'scalar_band' ? [{ group: d.receiverGroupPath, surfaceId: d.receiverId }] : [])), pointOptions = (data: Dataset[]) => data.filter((d): d is Extract<Dataset, {
        kind: 'energy_time';
    }> => definition.kind === 'values' ? d.kind === 'scalar_band' && d.receiverDomain === 'point' : d.kind === 'energy_time') as Exclude<Dataset, {
        kind: 'unavailable';
    }>[];
    const firstMap = result?.referenceMap?.surfaces[0]?.dataset, mapUnit = firstMap && firstMap.kind !== 'unavailable' ? displayedUnit(firstMap.quantity) : 'dB';
    const both = [...(left.data?.levels || []), ...(right.data?.levels || [])], auto = bounds(both), [min, max] = definition.legend.mode === 'manual' ? [definition.legend.min, definition.legend.max] : mapUnit==='°'?[-180,180]:auto, deltaValues = difference.data?.levels.filter((v): v is number => v !== null) || [], deltaLimit = definition.legend.mode === 'manual' ? definition.legend.differenceLimit : Math.max(1, Math.ceil(deltaValues.length ? Math.max(...deltaValues.map(Math.abs)) : 1));
    const extent = useMemo(() => {
        const xy: number[][] = [];
        for (const data of [left.data, right.data])
            if (data)
                for (let i = 0; i < data.geometry.positions.length; i += 3)
                    xy.push(data.geometry.positions.slice(i, i + 2));
        for (const ctx of [result?.referenceContext, result?.alternativeContext])
            for (const s of ctx?.sources || [])
                xy.push(s.positionM.slice(0, 2));
        return xy.length ? [Math.min(...xy.map(p => p[0])), Math.max(...xy.map(p => p[0])), Math.min(...xy.map(p => p[1])), Math.max(...xy.map(p => p[1]))] as [
            number,
            number,
            number,
            number
        ] : undefined;
    }, [left.data, right.data, result?.referenceContext, result?.alternativeContext]);
    const inspect = async (data: NonNullable<typeof left.data>, i: number) => {
        const s = data.geometry.samples?.[i];
        if (s)
            try {
                setInspection(await client.command<ResultInspection>('result.inspect', { datasetId: s.datasetId, sampleIndex: s.cellIndex }, project.context));
            }
            catch (e) {
                onError(String(e));
            }
    };
    useEffect(() => {
        if (inspection)
            document.querySelector('.native-comparison .native-cell-inspector')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }, [inspection]);
    const runName = (id: string) => { const j = jobs.find(j => j.runId === id); return 'Run ' + (jobs.findIndex(j => j.runId === id) + 1) + ' · ' + (j?.capture.scenarioName || 'Imported scenario'); };
    const save = async () => {
        setSaving(true);
        try {
            const p = await client.command<ProjectSnapshot>('comparison.save', { definition }, project.context);
            onProjectChange(p);
        }
        catch (e) {
            onError(String(e));
        }
        finally {
            setSaving(false);
        }
    };
    const graphic = (side: 'reference' | 'alternative' | 'difference') => { const isDifference = side === 'difference', data = side === 'alternative' ? right.data : isDifference ? difference.data : left.data, ctx = side === 'alternative' ? result?.alternativeContext : result?.referenceContext, map = side === 'alternative' ? result?.alternativeMap : result?.referenceMap, load = side === 'alternative' ? right : isDifference ? difference : left, title = isDifference ? 'Difference B − A' : side === 'reference' ? 'Reference A' : 'Alternative B', scale = result?.sharedScale === false ? bounds(data?.levels || []) : [min, max]; return <section className="native-comparison-figure"><h3>{title}{ctx ? ' · ' + ctx.scenarioName : ''}</h3>{data ? <MappingGraphic unit={mapUnit} geometry={data.geometry} levels={data.levels} min={isDifference ? -deltaLimit : scale[0]} max={isDifference ? deltaLimit : scale[1]} sources={ctx?.sources} difference={isDifference} extent={extent} onPick={i => void inspect(data, i)} label={i => { const id = data.geometry.samples?.[i]?.datasetId; const s = map?.surfaces.find(s => s.dataset.datasetId === id); return s?.dataset.kind !== 'unavailable' ? s?.dataset.receiverLabel || 'Mapping surface' : 'Mapping surface'; }} group={i => { const id = data.geometry.samples?.[i]?.datasetId; const d = map?.surfaces.find(s => s.dataset.datasetId === id)?.dataset; return d?.kind === 'scalar_band' ? d.receiverGroupPath || 'Ungrouped' : ''; }}/> : <p role="status">{load.error || ((busy || load.loading) ? 'Loading captured cells…' : 'No selected captured surfaces.')}</p>}<div className={'native-comparison-legend ' + (isDifference ? 'difference' : '')}><span>{isDifference ? -deltaLimit : scale[0]} {mapUnit}</span><i /><span>{isDifference ? deltaLimit : scale[1]} {mapUnit}</span></div></section>; };
    const response = result?.referenceResponse, alternative = result?.alternativeResponse, separateBins = trace === 'bins' && !!result && (result.referenceContext.timeStepS !== result.alternativeContext.timeStepS || !result.sharedScale);
    const responsePoints = (r: NonNullable<typeof response>) => {
        if (trace === 'decay')
            return r.analysis.schroederDb.map((levelDb, i) => ({ time: r.times[i], levelDb }));
        const finite = r.levels.filter((v): v is number => v !== null), peak = finite.length ? Math.max(...finite) : 0;
        return r.levels.map((v, i) => ({ time: r.times[i], levelDb: v === null ? null : definition.relative ? v - peak : v }));
    };
    return <main className="native-comparison">{queryError&&<p role="alert" className="native-inline-error">{queryError}</p>}<ResultsRibbon mode={mode} onMode={onMode} canCompareValues={done.length >= 2} canCompareResponses={done.length >= 2} canReport={done.length > 0} onReport={onReport} probeOpen={!!inspection} onProbe={() => setInspection(null)} historyOpen={historyOpen} onHistory={() => setHistoryOpen(v => !v)} figureLabel="Report figures" detailsOpen={false} onDetails={() => { }} onExportValues={() => {
            if (!result)
                return;
            const quote = (v: unknown) => '"' + String(v).replaceAll('"', '""') + '"';
            const rows = definition.kind === 'maps' ? ['# Native comparison B - A; ' + JSON.stringify(definition), 'dataset_id,receiver_id,group,patch,reference_raw,alternative_raw,reference_db,alternative_db,difference_db', ...(result.referenceMap?.surfaces || []).flatMap(s => s.levels.map((v, i) => [s.dataset.datasetId, s.dataset.kind !== 'unavailable' ? s.dataset.receiverId : '', s.dataset.kind === 'scalar_band' ? s.dataset.receiverGroupPath || '' : '', i + 1, s.energies[i] ?? '', s.alternativeEnergies[i] ?? '', v ?? '', s.alternativeLevels[i] ?? '', s.differences[i] ?? ''].map(quote).join(',')))] : ['# Native comparison B - A; ' + JSON.stringify(definition), 'metric,reference,alternative,difference,unit,status', ...result.metrics.map(m => [m.id, m.reference ?? '', m.alternative ?? '', m.difference ?? '', m.unit, m.status].map(quote).join(','))];
            const blob = new Blob([rows.join('\n')], { type: 'text/csv' }), a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = 'native-comparison.csv';
            a.click();
            URL.revokeObjectURL(a.href);
        }} onExportFigure={onReport} canExport={!busy && !!result} inspectionVisible={false} detailsVisible={false}/>
 {historyOpen && <section className="native-comparison-history" aria-label="Comparison run history"><header><strong>{t("Captured runs")}</strong><Button onClick={() => setHistoryOpen(false)}>{t("Close")}</Button></header>{[...done].reverse().map(j => <div key={j.runId}><strong>{runName(j.runId)}</strong><span>{j.capture.request.methods[0].sourceIds.length} {t("sources \u00B7")} {j.capture.request.requestedBandIds.length} {j.capture.bandAxis.bandwidth==='discrete'?'tones':t('bands')}</span><Button active={j.runId === definition.referenceRunId} onClick={() => patch({ referenceRunId: j.runId, referenceReceiverId: null })}>{t("Reference A")}</Button><Button active={j.runId === definition.alternativeRunId} onClick={() => patch({ alternativeRunId: j.runId, alternativeReceiverId: null })}>{t("Alternative B")}</Button></div>)}</section>}
 <div className="native-comparison-controls"><label className="comparison-run">{t("Reference A")}<select aria-label="Comparison reference run" value={definition.referenceRunId} onChange={e => patch({ referenceRunId: e.target.value, referenceReceiverId: null, alternativeReceiverId: null })}>{[...done].reverse().map(j => <option key={j.runId} value={j.runId}>{runName(j.runId)}</option>)}</select></label><label className="comparison-run">{t("Alternative B")}<select aria-label="Comparison alternative run" value={definition.alternativeRunId} onChange={e => patch({ alternativeRunId: e.target.value, alternativeReceiverId: null })}>{[...done].reverse().map(j => <option key={j.runId} value={j.runId}>{runName(j.runId)}</option>)}</select></label>
 {definition.kind === 'values' && <label className="field">{t("Output")}<select aria-label="Comparison value output" value={definition.quantityId || ''} onChange={e => patch({ quantityId: e.target.value })}>{nativeResultViews(leftData).filter(v => v.domain.startsWith('values:')).map(v => <option key={v.domain} value={v.datasets[0].quantity.quantityId}>{v.label}</option>)}</select></label>}{definition.kind === 'maps' ? <><label className="field">{t("Output")}<select aria-label="Comparison output" value={definition.quantityId || nativeResultViews(leftData).find(v => v.domain.startsWith('surface_samples'))?.datasets[0].quantity.quantityId || ''} onChange={e => patch({ quantityId: e.target.value })}>{nativeResultViews(leftData).filter(v => v.domain.startsWith('surface_samples')).map(v => <option key={v.domain} value={v.datasets[0].quantity.quantityId}>{v.label}</option>)}</select></label><ResultGroupFilter groups={groups} value={definition.groups} onChange={groups => patch({ groups })} ariaLabel="Comparison mapping groups"/><label>{t("View")}<select aria-label="Comparison map view" value={definition.view} onChange={e => patch({ view: e.target.value as 'side' | 'difference' })}><option value="side">{t("Side by side")}</option><option value="difference" disabled={!result?.differenceAvailable}>{t("Difference B \u2212 A")}</option></select></label></> : <><label>{t("Reference receiver")}<select aria-label="Comparison reference receiver" value={definition.referenceReceiverId || pointOptions(leftData)[0]?.receiverId || ''} onChange={e => patch({ referenceReceiverId: e.target.value, alternativeReceiverId: pointOptions(rightData).some(d => d.receiverId === e.target.value) ? e.target.value : null, pairing: 'matched' })}>{pointOptions(leftData).map(d => <option key={d.datasetId} value={d.receiverId}>{d.receiverLabel || d.receiverId}</option>)}</select></label><label>{t("Alternative receiver")}<select aria-label="Comparison alternative receiver" value={definition.alternativeReceiverId || definition.referenceReceiverId || pointOptions(rightData)[0]?.receiverId || ''} onChange={e => patch({ alternativeReceiverId: e.target.value, pairing: 'explicit' })}>{pointOptions(rightData).map(d => <option key={d.datasetId} value={d.receiverId}>{d.receiverLabel || d.receiverId}</option>)}</select></label><label>{t("Trace")}<select aria-label="Comparison response trace" value={trace} onChange={e => setTrace(e.target.value as typeof trace)}><option value="bins">{t("Bin energy")}</option><option value="decay">{t("Schroeder decay")}</option></select></label></>}
 {result?.commonBands && <FrequencySelector canAggregate={result.commonBands.bandwidth!=='discrete'&&(definition.kind==='responses'||leftData.some(d=>d.kind==='scalar_band'&&d.quantity.quantityId===definition.quantityId&&d.quantity.spectralAggregation==='energy_sum'))} bands={result.commonBands.bands} bandwidth={result.commonBands.bandwidth} selection={definition.frequencySelection} onChange={frequencySelection => patch({ frequencySelection })} ariaLabel="Comparison frequency" compact showSummary={false} label="Common frequency"/>}
 <label className="native-comparison-name">{t("Comparison name")}<input aria-label="Comparison name" value={definition.name} onChange={e => patch({ name: e.target.value })}/></label><Button disabled={!ready || saving} onClick={() => void save()}>{t("Save comparison")}</Button><Button onClick={() => onDefinition(defaultComparison(jobs, definition.kind))}>{t("New")}</Button>{!!project.study?.comparisons.length && <label>{t("Saved")}<select aria-label="Saved comparison" value={project.study.comparisons.some(c => c.id === definition.id) ? definition.id : ''} onChange={e => {
                const next = project.study?.comparisons.find(c => c.id === e.target.value);
                if (next)
                    onDefinition(next);
            }}><option value="">{t("Current comparison")}</option>{project.study.comparisons.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>}
 </div>
 <div className="native-comparison-body">{!ready ? <div className="native-comparison-empty">{t("Choose two captured runs to compare.")}</div> : <><div className="native-comparison-status"><strong>{busy ? 'Loading comparison…' : result?.eligibility.status === 'compatible' ? 'Compatible comparison' : result?.eligibility.status === 'context' ? 'Contextual comparison' : 'Unavailable comparison'}</strong><span>{result?.windowLabel}</span>{definition.kind === 'maps' && <span>{result?.matchedSamples ?? 0} {t("matched \u00B7")} {result?.excludedSamples ?? 0} {t("unavailable reference patches")}</span>}</div>
 {definition.kind === 'maps' ? <><div className="native-actions"><label className="field">{t("Colour limits")}<select aria-label="Comparison legend mode" value={definition.legend.mode} onChange={e => patch({ legend: { ...definition.legend, mode: e.target.value as 'auto' | 'manual', min, max } })}><option value="auto">{t("Auto \u00B7 shared")}</option><option value="manual">{t("Manual \u00B7 shared")}</option></select></label>{definition.legend.mode === 'manual' && <><label className="field">{t("Minimum \u00B7 dB")}<input aria-label="Comparison legend minimum" type="number" value={definition.legend.min} onChange={e => {
                        const n = e.target.valueAsNumber;
                        if (Number.isFinite(n) && n < definition.legend.max)
                            patch({ legend: { ...definition.legend, min: n } });
                    }}/></label><label className="field">{t("Maximum \u00B7 dB")}<input aria-label="Comparison legend maximum" type="number" value={definition.legend.max} onChange={e => {
                        const n = e.target.valueAsNumber;
                        if (Number.isFinite(n) && n > definition.legend.min)
                            patch({ legend: { ...definition.legend, max: n } });
                    }}/></label><label className="field">{t("Difference \u00B1")} {mapUnit}<input aria-label="Comparison difference limit" type="number" min=".1" value={definition.legend.differenceLimit} onChange={e => {
                        const n = e.target.valueAsNumber;
                        if (n > 0)
                            patch({ legend: { ...definition.legend, differenceLimit: n } });
                    }}/></label></>}</div>{definition.view === 'difference' && result?.differenceAvailable ? graphic('difference') : <div className="native-comparison-pair">{graphic('reference')}{graphic('alternative')}</div>}</> : response && alternative ? <>{separateBins ? <><p>{t("Separate bin-energy charts \u00B7 bin widths or measurement bases differ.")}</p><div className="native-comparison-pair">{[[response, 'Reference A'], [alternative, 'Alternative B']].map(([value, label]) => { const r = value as NonNullable<typeof response>; return <section key={String(label)}><h3>{String(label)}</h3><EnergyResponseChart title={String(label) + ' · native energy contributions'} points={responsePoints(r)} duration={r.analysis.durationS} top={definition.relative ? 0 : Math.ceil(Math.max(0, ...r.levels.filter((v): v is number => v !== null)) / 10) * 10} unit={definition.relative ? 'dB re own peak' : 'dB re 20 µPa'}/></section>; })}</div></> : <><EnergyResponseChart title={'Reference A / Alternative B · ' + (trace === 'decay' ? 'Schroeder decay' : 'native energy contributions')} points={responsePoints(response)} secondary={responsePoints(alternative)} duration={Math.max(response.analysis.durationS, alternative.analysis.durationS)} top={trace === 'decay' || definition.relative ? 0 : Math.ceil(Math.max(...[...response.levels, ...alternative.levels].filter((v): v is number => v !== null)) / 10) * 10} unit={trace === 'decay' || definition.relative ? 'dB re own reference' : 'dB re 20 µPa'} extra={trace === 'bins' ? <label><input type="checkbox" checked={definition.relative} onChange={e => patch({ relative: e.target.checked })}/>{t("Relative / own peak")}</label> : undefined}/><div className="plot-key"><span>{t("Blue \u00B7 Reference A")}</span><span>{t("Green \u00B7 Alternative B")}</span></div></>}</> : null}
 {result && <><div className="native-comparison-notices">{[...result.eligibility.reasons, ...result.eligibility.notices].map((s, i) => <p key={i}>{s}</p>)}</div>{!!result.metrics.length && <section className="native-comparison-metrics"><h3>{definition.kind === 'values' ? 'Captured band values' : 'Acoustic metrics'} {t("\u00B7 B \u2212 A")}</h3><table className="data-table"><thead><tr><th>{t("Metric")}</th><th>{t("Reference A")}</th><th>{t("Alternative B")}</th><th>{t("Difference")}</th><th>{t("Quality")}</th></tr></thead><tbody>{result.metrics.map(m => <tr key={m.id} title={m.reason}><th>{m.label} · {m.unit}</th><td>{m.reference?.toFixed(3) ?? 'Unavailable'}</td><td>{m.alternative?.toFixed(3) ?? 'Unavailable'}</td><td>{m.difference === null ? 'Unavailable' : (m.difference > 0 ? '+' : '') + m.difference.toFixed(3)}</td><td>{m.status}{m.reason && <small> · {m.reason}</small>}</td></tr>)}</tbody></table></section>}<ChangedInputs result={result}/></>}
 {inspection && <section className="native-comparison-figure"><CellInspector inspection={inspection} onClose={() => setInspection(null)} onBand={hz => patch({ frequencySelection: { kind: 'single', hz } })}/></section>}
 </>}</div>
 </main>;
}
