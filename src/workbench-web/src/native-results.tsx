import {NativeEarlyPaths} from './native-early-paths';
import {NativeComplexValues} from './native-complex-values';
import {pngWithProvenance} from './native-figure-provenance';
import { t } from './native-i18n';
import { NativeScalarValues, displayedValue, displayedUnit } from './native-scalar-values';
import { NativeAcousticSettings, type NativeAcousticOptions } from './native-acoustic-options';
import { NativeComparison, defaultComparison } from './native-comparison';
import { NativeReportDialog } from './native-study-ui';
import { MappingGraphic, CellInspector, phaseRGB } from './native-mapping';
import type { ComparisonDefinition, ResultContext, ResultInspection } from './native-contract.generated';
import type { ResultMode } from './workbench-chrome';
import './native-study.css';
import { matchesResultGroup, resultGroupOptions, resultGroupSelectionKey, resultGroupSelectionLabel, type ResultGroupSelection } from './result-group-selection';
import { NativeResultControls, nativeResultViews } from './native-result-controls';
import type { SceneEngine } from './scene';
import { ResultsRibbon } from './workbench-chrome';
import { uniqueMeasurementIndices, loadNativeSurfaceSelection, nativeSurfaceDerivationBases, nativeSurfaceDerivationOptionsMatch, type NativeSurfaceSample } from './native-result-data';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { NativeClient, type Dataset, type Job, type ProjectSnapshot } from './native-client';
import type { AcousticAnalysis } from './native-contract.generated';
import { EnergyResponseChart } from './energy-response-chart';
import { NativeScene } from './native-scene';
import { jobHasResults, jobIsRecovered } from './native-job-progress';
import { resolveFrequencySelection, frequencySelectionKey, frequencySelectionLabel, type FrequencySelection } from './frequency-selection';
import { legendLimits, manualLegendRange, type LegendRange } from './result-legend-range';
import { DockablePanel, usePanels } from './docking';
const download = (name: string, text: string) => { const u = URL.createObjectURL(new Blob([text], { type: 'text/csv' })), a = document.createElement('a'); a.href = u; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(u), 2000); };
const colour = (v: number | null, min: number, max: number) => {
    if (v === null)
        return [0.84, 0.87, 0.89];
    const t = Math.max(0, Math.min(1, (v - min) / (max - min || 1))), stops = [[.21, .43, .70], [.25, .68, .71], [.53, .76, .44], [.92, .76, .30], [.79, .30, .23]], i = Math.min(3, Math.floor(t * 4)), f = t * 4 - i;
    return stops[i].map((x, j) => x + (stops[i + 1][j] - x) * f);
};
export function NativeResults({ client, project, jobs, initialJobId, onError, onJobChange, onProjectChange, onModeChange, onCatalog }: {
    client: NativeClient;
    project: ProjectSnapshot;
    jobs: Job[];
    initialJobId: string;
    onError: (e: string) => void;
    onJobChange?: (id: string) => void;
    onProjectChange?: (p: ProjectSnapshot) => void;
    onModeChange?: (mode: ResultMode) => void;
    onCatalog?: () => void;
}) {
    useEffect(() => { const show = () => setRaw(true); window.addEventListener('isimpa-native-show-values', show); return () => window.removeEventListener('isimpa-native-show-values', show); }, []);
    const [acousticOptions, setAcousticOptions] = useState<NativeAcousticOptions>({});
    const [mode, setMode] = useState<ResultMode>('single'), [comparison, setComparison] = useState<ComparisonDefinition>(() => defaultComparison(jobs)), [report, setReport] = useState<ComparisonDefinition | null>(null), [captured, setCaptured] = useState<ResultContext | null>(null), [inspection, setInspection] = useState<ResultInspection | null>(null), [selectedPatch, setSelectedPatch] = useState(-1);
    const [jobId, setJob] = useState(()=>jobs.find(j=>j.datasetIds.includes(project.preferredResultDatasetId||project.earlyView?.datasetId||project.directView?.datasetId||''))?.jobId||initialJobId), [datasets, setDatasets] = useState<Dataset[]>([]), [datasetId, setDataset] = useState(''), [viewId, setViewId] = useState('point'), [bandId, setBand] = useState(''), [values, setValues] = useState<(number | null)[]>([]), [times, setTimes] = useState<number[]>([]), [analysis, setAnalysis] = useState<AcousticAnalysis | null>(null), [showEdc, setEdc] = useState(true), [relative, setRelative] = useState(false), [selectedMetric, setMetric] = useState('t20'), [mapMetric, setMapMetric] = useState('t20'), [contours,setContours]=useState(false),[mapView, setMapView] = useState('plan'), [geometry, setGeometry] = useState<{
        positions: number[];
        triangles: number[];
        samples?: NativeSurfaceSample[];
    } | null>(null), [busy, setBusy] = useState(false), [legendRange, setLegendRange] = useState<LegendRange>({ mode: 'auto' }), [raw, setRaw] = useState(false), [spectrum, setSpectrum] = useState<{
        frequency: number;
        level: number | null;
    }[]>([]);
    const [transferRange,setTransferRange]=useState<LegendRange>(()=>project.directView?.magnitudeRange?manualLegendRange(project.directView.magnitudeRange.min,project.directView.magnitudeRange.max):{mode:'auto'}),[transferUnwrap,setTransferUnwrap]=useState(project.directView?.unwrap||false);
    const [groupFilters, setGroupFilters] = useState<Record<string, ResultGroupSelection>>({}), [loadingDatasets, setLoadingDatasets] = useState(false);
    const groupSelection = groupFilters[jobId] ?? null, groupKey = resultGroupSelectionKey(groupSelection), loading = busy || loadingDatasets;
    const domain = viewId.startsWith('surface_samples') ? 'surface_samples' : viewId.startsWith('values:') ? 'values' : viewId.startsWith('complex:') ? 'complex' : viewId==='paths'?'paths':'point', quantityId = viewId.includes(':') ? viewId.slice(viewId.indexOf(':') + 1) : null;
    const shownDatasets = datasets.filter(d => d.kind === 'unavailable' || d.receiverDomain !== 'surface_samples' || (!quantityId || d.quantity.quantityId === quantityId) && matchesResultGroup(groupSelection, d.receiverGroupPath));
    const resultGroups = resultGroupOptions(datasets.flatMap(d => d.kind === 'scalar_band' && d.receiverDomain === 'surface_samples' ? [{ group: d.receiverGroupPath, surfaceId: d.receiverId }] : []));
    const groupLabel = resultGroupSelectionLabel(groupSelection, resultGroups);
    const lastReceiver = useRef<Record<string, string>>({});
    const [mapEngine, setMapEngine] = useState<SceneEngine | null>(null);
    const [frequencySelection, setFrequencySelection] = useState<FrequencySelection | null>(null);
    const restoredInspection=useRef(false),datasetRef=useRef(datasetId);datasetRef.current=datasetId;
    const viewRef=useRef(viewId),legendByQuantity=useRef<Record<string,LegendRange>>({}),previousQuantity=useRef('');viewRef.current=viewId;const selectView=(next:string)=>{viewRef.current=next;setViewId(next)};
    const generation = useRef(0), panels = usePanels(), d = shownDatasets.find(x => x.datasetId === datasetId), job = jobs.find(j => j.jobId === jobId), valid = d && d.kind !== 'unavailable' ? d : datasetId === 'all' ? shownDatasets.find((d): d is Extract<Dataset, {
        kind: 'scalar_band';
    }> => d.kind === 'scalar_band' && d.receiverDomain === 'surface_samples') || null : null;
    useEffect(()=>{if(!valid)return;const next=valid.quantity.quantityId,previous=previousQuantity.current;if(previous&&previous!==next){legendByQuantity.current[previous]=legendRange;setLegendRange(legendByQuantity.current[next]||{mode:'auto'})}previousQuantity.current=next},[valid?.quantity.quantityId]);
    const frequencySource = valid || nativeResultViews(datasets).find(v => v.domain === viewId)?.datasets[0] || null;
    const selectedFrequency: FrequencySelection = frequencySelection || { kind: 'single', hz: frequencySource?.bandAxis.bands.find(b => b.id === bandId)?.nominalHz || 1000 };
    const selectionKey = frequencySelectionKey(selectedFrequency);
    const selectionLabel = (() => {
        try {
            return frequencySource ? frequencySelectionLabel(frequencySource.bandAxis.bands, selectedFrequency, frequencySource.bandAxis.bandwidth) : '';
        }
        catch {
            return 'Unavailable range';
        }
    })();
    const readyJobsKey = jobs.filter(jobHasResults).map(j => j.jobId).join(',');
    useEffect(() => {
        const done = jobs.filter(jobHasResults);
        if (done.length && (!done.some(j => j.runId === comparison.referenceRunId) || !done.some(j => j.runId === comparison.alternativeRunId)))
            setComparison(defaultComparison(jobs, comparison.kind));
    }, [readyJobsKey]);
    useEffect(() => { onModeChange?.(mode); }, [mode, onModeChange]);
    useEffect(() => {
        setJob(current => {
            const saved = !restoredInspection.current ? jobs.find(j => j.datasetIds.includes(project.preferredResultDatasetId||project.earlyView?.datasetId||project.directView?.datasetId || '')) : null;
            return saved?.jobId || (initialJobId && jobs.some(j => j.jobId === initialJobId) ? initialJobId : current && jobs.some(j => j.jobId === current) ? current : jobs.filter(jobHasResults).at(-1)?.jobId || '');
        });
    }, [initialJobId, readyJobsKey]);
    useEffect(() => {
        if (jobId && job)
            onJobChange?.(jobId);
    }, [jobId, onJobChange]);
    const resultVersion = job ? job.state + ':' + job.datasetIds.join(',') : '';
    useEffect(() => {
        if (!job || !jobHasResults(job)) {
            setDatasets([]);
            setLoadingDatasets(false);
            return;
        }
        let cancelled = false;
        setLoadingDatasets(true);
        setDatasets([]);
        setValues([]);
        setAnalysis(null);
        client.command<Dataset[]>('result.list', { runId: job.runId }, project.context).then(ds => {
            if (cancelled)
                return;
            setDatasets(ds);
            const supported = nativeResultViews(ds), saved=!restoredInspection.current?ds.find(d=>d.datasetId===(project.preferredResultDatasetId||project.earlyView?.datasetId||project.directView?.datasetId)&&(d.kind==='complex_transfer'||d.kind==='saved_paths')):null, first = saved&&saved.kind!=='unavailable'?saved:ds.find((d):d is Exclude<Dataset,{kind:'unavailable'}>=>d.datasetId===datasetRef.current&&d.kind!=='unavailable')||supported.find(v => v.domain === viewRef.current)?.datasets[0] || supported[0]?.datasets[0];
            restoredInspection.current=true;
            setDataset(first && first.receiverDomain === 'surface_samples' && supported.find(v => v.datasets.some(d => d.datasetId === first.datasetId))!.datasets.length > 1 ? 'all' : first?.datasetId || '');
            if (first) {
                selectView(supported.find(v => v.datasets.some(d => d.datasetId === first.datasetId))?.domain || first.receiverDomain);
                setBand(old => (saved ? first.bandAxis.bands.find(b=>b.nominalHz===(first.kind==='saved_paths'?project.earlyView?.frequencyHz:project.directView?.frequencyHz))?.id : null) || first.bandAxis.bands.find(b => b.id === old)?.id || first.bandAxis.bands.find(b => b.nominalHz === 1000)?.id || first.bandAxis.bands[0].id);
                setFrequencySelection(old => {
                    if (!old)
                        return null;
                    try {
                        resolveFrequencySelection(first.bandAxis.bands, old, first.bandAxis.bandwidth);
                        return old;
                    }
                    catch {
                        return null;
                    }
                });
            }
        }).catch(e => {
            if (!cancelled)
                onError(String(e));
        }).finally(() => {
            if (!cancelled)
                setLoadingDatasets(false);
        });
        return () => { cancelled = true; };
    }, [jobId, resultVersion, project.context.revision]);
    useEffect(() => {
        setCaptured(null);
        setInspection(null);
        setSelectedPatch(-1);
        if (!job || !jobHasResults(job))
            return;
        let stopped = false;
        client.command<ResultContext>('result.context', { runId: jobId }, project.context).then(ctx => {
            if (!stopped)
                setCaptured(ctx);
        }).catch(e => {
            if (!stopped)
                onError(String(e));
        });
        return () => { stopped = true; };
    }, [jobId, resultVersion]);
    useEffect(() => {
        setSpectrum([]);
        if (!valid || valid.kind !== 'energy_time')
            return;
        let cancelled = false;
        Promise.all([client.buffer(valid.values), client.buffer(valid.validity)]).then(([data, mask]) => {
            if (cancelled)
                return;
            const v = valid.values.dtype === 'float32' ? new Float32Array(data) : new Float64Array(data), m = new Uint8Array(mask), n = valid.bandAxis.bands.length;
            setSpectrum(valid.bandAxis.bands.map((b, k) => {
                let sum = 0, missing = false;
                for (let i = k; i < v.length; i += n) {
                    sum += v[i];
                    if (!m[i])
                        missing = true;
                }
                return { frequency: b.nominalHz, level: !missing && sum > 0 ? 10 * Math.log10(sum / (valid.quantity.referenceValue || 4e-10)) : null };
            }));
        }).catch(e => {
            if (!cancelled)
                onError(String(e));
        });
        return () => { cancelled = true; };
    }, [datasetId]);
    useEffect(() => {
        if(valid?.kind==='saved_paths'){generation.current++;setBusy(false);setValues([]);setGeometry(null);return}
        if (!valid || !bandId) {
            generation.current++;
            setBusy(false);
            setValues([]);
            setTimes([]);
            setAnalysis(null);
            setGeometry(null);
            return;
        }
        const g = ++generation.current;
        setBusy(true);
        setValues([]);
        setAnalysis(null);
        setGeometry(null);
        (async () => {
            const selectedBands = resolveFrequencySelection(valid.bandAxis.bands, selectedFrequency, valid.bandAxis.bandwidth), anchor = selectedBands[0].id;
            const surface = valid.kind === 'scalar_band' && valid.receiverDomain === 'surface_samples' ? await loadNativeSurfaceSelection(client, datasetId === 'all' ? shownDatasets.filter(d => d.kind === 'scalar_band' && d.receiverDomain === 'surface_samples') : [valid], selectedFrequency, g, () => g === generation.current, project.context) : null;
            const rows = surface ? surface.values : await client.values(valid, anchor, g, selectedFrequency, project.context);
            if (g !== generation.current)
                return;
            if (rows.some(v => v !== null && (!Number.isFinite(v) || valid.quantity.referenceValue !== null && v < 0)))
                throw Error('Invalid native energy samples');
            if (valid.kind === 'energy_time') {
                const [time, a] = await Promise.all([client.buffer(valid.timeAxis.values), client.command<AcousticAnalysis>('result.details', { datasetId: valid.datasetId, runId: valid.runId, bandId: anchor, generation: g, frequencySelection: selectedFrequency, options: acousticOptions }, project.context)]);
                if (g !== generation.current || a.generation !== g || a.datasetId !== valid.datasetId || a.bandId !== anchor || frequencySelectionKey(a.frequencySelection) !== selectionKey)
                    return;
                const ts = Array.from(valid.timeAxis.values.dtype === 'float32' ? new Float32Array(time) : new Float64Array(time));
                if (ts.length !== rows.length || ts.some((t, i) => !Number.isFinite(t) || i > 0 && t <= ts[i - 1]))
                    throw Error('Native time axis mismatch');
                setTimes(ts);
                setAnalysis(a);
            }
            else if (surface) {
                setGeometry(surface.geometry);
            }
            if (g === generation.current)
                setValues(rows);
        })().catch(e => {
            if (g === generation.current)
                onError(String(e));
        }).finally(() => {
            if (g === generation.current)
                setBusy(false);
        });
        return () => { generation.current++; };
    }, [datasetId, bandId, selectionKey, groupKey, datasets, domain, viewId, JSON.stringify(acousticOptions)]);
    const levels = useMemo(() => values.map(v => valid ? displayedValue(v, valid.quantity) : null), [values, valid]), finite = levels.filter((v): v is number => v !== null), { min, max } = legendLimits(valid?.quantity.unit==='°'?{mode:'manual',min:-180,max:180}:legendRange, finite), peak = finite.length ? Math.max(...finite) : 0, total = analysis?.metrics.find(m => m.id === 'total_spl')?.value ?? peak;
    const points = levels.map((levelDb, i) => ({ time: times[i] || 0, levelDb: levelDb === null ? null : relative ? levelDb - peak : levelDb })), secondary = showEdc ? analysis?.schroederDb.map((db, i) => ({ time: times[i] || 0, levelDb: db === null ? null : db + (relative ? 0 : total) })) || [] : [], metric = analysis?.metrics.find(m => m.id === selectedMetric), top = relative ? 0 : Math.ceil(Math.max(peak, showEdc ? total : peak) / 10) * 10;
    const mapUnit = valid ? displayedUnit(valid.quantity) : 'dB';
    const deriveMaps = async () => {
        if (!valid || selectedFrequency.kind !== 'single')
            return;
        setBusy(true);
        try {
            const displayed = datasetId === 'all' ? shownDatasets.filter(d => d.kind === 'scalar_band' && d.receiverDomain === 'surface_samples') : [valid];
            const bases = nativeSurfaceDerivationBases(datasets, displayed, selectedFrequency), ids = bases.map(d => d.datasetId);
            const p = await client.command<ProjectSnapshot>('workspace.apply', { action: 'derive-maps', ids, format: mapMetric, bandHz: selectedFrequency.hz, text: JSON.stringify(acousticOptions) }, project.context);
            onProjectChange?.(p);
            const ds = await client.command<Dataset[]>('result.list', { runId: jobId }, p.context);
            setDatasets(ds);
            const next = [...ds].reverse().find(d => d.kind === 'scalar_band' && d.receiverId === bases[0].receiverId && nativeSurfaceDerivationOptionsMatch(d, acousticOptions) && d.quantity.quantityId.startsWith('derived.spps.' + mapMetric + '.') && d.bandAxis.bands[0].nominalHz === (selectedFrequency as {
                hz: number;
            }).hz);
            if (next && next.kind !== 'unavailable') {
                selectView('surface_samples:' + next.quantity.quantityId);
                setDataset(ids.length > 1 ? 'all' : next.datasetId);
                setBand(next.bandAxis.bands[0].id);
                setFrequencySelection({ kind: 'single', hz: next.bandAxis.bands[0].nominalHz });
            }
        }
        catch (e) {
            onError(String(e));
        }
        finally {
            setBusy(false);
        }
    };
    const selectedName = datasetId === 'all' ? (groupSelection === null ? 'All captured surfaces' : groupLabel) : valid ? valid.receiverLabel || project.entities.find(e => e.ref.entityId === valid.receiverId)?.label || valid.receiverId : '';
    const name = (id: string) => {
        const captured = datasets.find((d): d is Exclude<Dataset, {
            kind: 'unavailable';
        }> => d.kind !== 'unavailable' && d.receiverId === id);
        return captured?.receiverLabel || project.entities.find(e => e.ref.entityId === id)?.label || id;
    };
    const chooseDataset = (id: string) => {
        setInspection(null);
        setSelectedPatch(-1);
        lastReceiver.current[jobId + ':' + domain] = id;
        setDataset(id);
        const next = datasets.find(d => d.datasetId === id);
        if (next && next.kind !== 'unavailable' && !next.bandAxis.bands.some(b => b.id === bandId))
            setBand(next.bandAxis.bands[0].id);
    };
    const chooseGroups = (next: ResultGroupSelection) => { setInspection(null); setSelectedPatch(-1); setGroupFilters(old => ({ ...old, [jobId]: next })); lastReceiver.current[jobId + ':surface_samples'] = 'all'; setDataset('all'); };
    const chooseDomain = (next: string) => {
        setBusy(true);
        setInspection(null);
        setSelectedPatch(-1);
        selectView(next);
        const candidates = nativeResultViews(datasets).find(v => v.domain === next)?.datasets || [], previous = lastReceiver.current[jobId + ':' + next];
        setDataset(previous && (previous === 'all' && next.startsWith('surface_samples') && candidates.length > 1 || candidates.some(d => d.datasetId === previous)) ? previous : next.startsWith('surface_samples') && candidates.length > 1 ? 'all' : candidates[0]?.datasetId || '');
        const first = candidates[0];
        if(first&&first.quantity.spectralAggregation!=='energy_sum')setFrequencySelection({kind:'single',hz:first.bandAxis.bands.find(b=>b.id===bandId)?.nominalHz||first.bandAxis.bands[0].nominalHz});
        if (first)
            setBand(first.bandAxis.bands.find(b => b.id === bandId)?.id || first.bandAxis.bands[0].id);
    };
    const views = nativeResultViews(datasets).map(v => ({ ...v, datasets: v.datasets.filter(d => d.receiverDomain !== 'surface_samples' || matchesResultGroup(groupSelection, d.receiverGroupPath)) }));
    const frequencyDataset = frequencySource;
    const noGroups = domain === 'surface_samples' && groupSelection !== null && !resultGroups.some(g => groupSelection.includes(g.id));
    const visibleSurfaceCount = new Set(geometry?.samples?.map(s => s.receiverId) || []).size;
    const measurementIndices=uniqueMeasurementIndices(geometry?.samples,values.length),measurementCount=measurementIndices.length;
    const mapLabel = views.find(v => v.domain === viewId)?.label || 'Total SPL';
    const outputLabel = domain === 'point' ? 'Echogram' : mapLabel;
    const weightingLabel = frequencySource?.quantity.weighting === 'Z' ? 'Z / unweighted' : frequencySource?.quantity.weighting === 'none' ? '' : frequencySource?.quantity.weighting || '';
    const outputSummary = <section className="native-output-summary"><h3>{domain === 'point' ? 'Receiver response' : domain==='paths'?'Physical reflection paths':domain === 'complex'?'Complex pressure transfer':domain === 'values' ? 'Captured band values' : 'Mapping overview'}</h3><p><strong>{outputLabel}</strong></p><p>{selectedName}</p><p>{selectionLabel}{weightingLabel&&' · '+weightingLabel}</p><p>{domain === 'point' ? (analysis?.durationS ?? '—') + ' s response' : domain==='paths'?(valid?.kind==='saved_paths'?valid.pathCount+' captured paths':'Captured paths'):domain === 'complex'?'Discrete-frequency transfer; no time response':domain === 'values' ? (valid?.quantityLabel || 'Scalar values') + ' · ' + (valid ? displayedUnit(valid.quantity) : '') : visibleSurfaceCount + ' mapping ' + (visibleSurfaceCount === 1 ? 'surface' : 'surfaces') + ' · ' + measurementCount + ' measurement cells'}</p></section>;
    const chooseJob = (id: string) => setJob(id);
    const selectOutput = (next: string) => {
        setRaw(false);
        if (next !== viewId)
            chooseDomain(next);
    };
    const overlay = useMemo(() => {
        if (!geometry)
            return undefined;
        const colours = new Array(geometry.positions.length).fill(.8);
        geometry.triangles.forEach((v, i) => {
            const c = valid?.quantity.unit==='°'&&levels[Math.floor(i/3)]!==null?phaseRGB(levels[Math.floor(i/3)]!):colour(levels[Math.floor(i / 3)] ?? null, min, max);
            for (let j = 0; j < 3; j++)
                colours[v * 3 + j] = c[j];
        });
        return { ...geometry, colours };
    }, [geometry, levels, min, max,valid?.quantity.unit]);
    const capturedById = new Map(datasets.map(d => [d.datasetId, d]));
    const exportedDatasets=shownDatasets.filter(d=>d.kind==='scalar_band'&&(datasetId==='all'||d.datasetId===datasetId));
    const sampleDataset = (i: number) => { const entry = capturedById.get(geometry?.samples?.[i]?.datasetId || datasetId); return entry?.kind === 'scalar_band' ? entry : null; };
    const displayedGroupNames = [...new Set((datasetId === 'all' ? shownDatasets : [valid]).flatMap(d => d?.kind === 'scalar_band' ? [d.receiverGroupPath || 'Ungrouped'] : []))];
    const groupExport = { filter: groupSelection, displayed: displayedGroupNames };
    const pickPatch = async (index: number) => {
        const s = geometry?.samples?.[index];
        if (!s)
            return;
        setSelectedPatch(index);
        panels.show('result-details');
        try {
            setInspection(await client.command<ResultInspection>('result.inspect', { datasetId: s.datasetId, sampleIndex: s.cellIndex }, project.context));
        }
        catch (e) {
            onError(String(e));
        }
    };
    const svgMap = () => geometry ? <MappingGraphic contours={contours} unit={mapUnit} geometry={geometry} levels={levels} min={min} max={max} sources={captured?.sources} selected={selectedPatch} onPick={i => void pickPatch(i)} label={i => geometry.samples?.[i] ? name(geometry.samples[i].receiverId) : selectedName} group={i => sampleDataset(i)?.receiverGroupPath || 'Ungrouped'}/> : null;
    const directExport=(kind:string)=>window.dispatchEvent(new CustomEvent('isimpa-direct-export',{detail:kind}));
    const exportCsv = () => {
        if(domain==='paths'){window.dispatchEvent(new CustomEvent('isimpa-early-export',{detail:'csv'}));return}
        if(domain==='complex'){directExport('csv');return}
        if (!valid || loading || !values.length)
            return;
        download('native-' + (domain === 'point' ? 'response' : domain==='values'?'band-values':'mapping') + '.csv', ['# Captured native results; datasets ' + (datasetId === 'all' ? shownDatasets.filter(d => d.kind === 'scalar_band' && d.receiverDomain === 'surface_samples').map(d => d.datasetId).join(';') : datasetId) + '; input ' + valid.inputHash, '# selected nominal Hz ' + resolveFrequencySelection(valid.bandAxis.bands, selectedFrequency, valid.bandAxis.bandwidth).map(b => b.nominalHz).join(';'), '# weighting ' + valid.quantity.weighting + '; aggregation ' + (selectedFrequency.kind === 'single' ? 'single band' : 'energy sum'), '# display unit '+displayedUnit(valid.quantity), '# raw unit ' + valid.quantity.unit + '; frequency ' + selectionLabel + '; selected bands ' + frequencySelectionKey(selectedFrequency) + '; reference ' + valid.quantity.referenceValue, '# sampling ' + JSON.stringify(exportedDatasets.map(d=>({datasetId:d.datasetId,sampling:d.kind==='scalar_band'?d.sampling:undefined}))), '# mapping groups ' + JSON.stringify(domain === 'surface_samples' ? groupExport : null), 'sample,time_s,raw_value,display_value,dataset_id,receiver_id,sample_id,receiver_group,estimator_id,measurement_area_m2', ...measurementIndices.map(i => {const v=values[i],sample=geometry?.samples?.[i];return [i, domain === 'point' ? times[i] : '', v ?? '', levels[i] ?? '', geometry?.samples?.[i]?.datasetId || datasetId, geometry?.samples?.[i]?.receiverId || valid.receiverId, geometry?.samples?.[i]?.sampleId ?? (valid.kind === 'scalar_band' ? valid.sampleIds[i] : ''), domain === 'surface_samples' ? sampleDataset(i)?.receiverGroupPath || 'Ungrouped' : '',sampleDataset(i)?.sampling?.estimatorId||'',sample?sampleDataset(i)?.sampling?.cellAreasM2[sample.cellIndex]??'':''].map(value => '"' + String(value).replaceAll('"', '""') + '"').join(',');})].join('\n'));
    };
    const exportFigure = async () => {
        if(domain==='paths'){window.dispatchEvent(new CustomEvent('isimpa-early-export',{detail:'figure'}));return}
        if(domain==='complex'){directExport('figure');return}
        if (!valid || loading || !values.length)
            return;
        try {
            if (domain === 'surface_samples' && mapView === '3d' && valid?.kind === 'scalar_band' && valid.contextGeometry && mapEngine) {
                const src = mapEngine.exportViewImage(1600), image = new Image();
                await new Promise<void>((resolve, reject) => { image.onload = () => resolve(); image.onerror = () => reject(Error('Could not export the 3D view')); image.src = src; });
                const canvas = document.createElement('canvas');
                canvas.width = image.width;
                canvas.height = image.height + 130;
                const ctx = canvas.getContext('2d')!;
                ctx.fillStyle = '#fff';
                ctx.fillRect(0, 0, canvas.width, canvas.height);
                ctx.fillStyle = '#283d50';
                ctx.font = '20px system-ui';
                ctx.fillText(outputLabel + ' · ' + (domain === 'surface_samples' && groupSelection !== null ? displayedGroupNames.join(' + ') : selectedName) + ' · ' + selectionLabel, 20, 30);
                ctx.drawImage(image, 0, 50);
                ctx.fillText(weightingLabel + ' · legend ' + min + '–' + max + ' ' + mapUnit + (jobIsRecovered(job!) ? ' · recovered / exit status unverified' : ''), 20, canvas.height - 20);
                const gradient = ctx.createLinearGradient(canvas.width - 300, 0, canvas.width - 30, 0);
                (mapUnit==='°'?['#cc4d4d','#cccc4d','#4dcc4d','#4dcccc','#4d4dcc','#cc4dcc','#cc4d4d']:['#366eb3', '#40adb5', '#87c270', '#ebc24d', '#c94d3b']).forEach((c, i) => gradient.addColorStop(i / (mapUnit==='°'?6:4), c));
                ctx.fillStyle = gradient;
                ctx.fillRect(canvas.width - 300, canvas.height - 45, 270, 12);
                ctx.fillStyle = '#283d50';
                ctx.font = '16px system-ui';
                ctx.fillText(min + ' ' + mapUnit, canvas.width - 300, canvas.height - 9);
                ctx.fillText(max + ' ' + mapUnit, canvas.width - 80, canvas.height - 9);
                const a = document.createElement('a');
                const raw=Uint8Array.from(atob(canvas.toDataURL('image/png').split(',')[1]),c=>c.charCodeAt(0));
                const png=pngWithProvenance(raw,{runId:jobId,inputHash:valid.inputHash,frequency:selectedFrequency,groups:groupExport,legend:{min,max,mode:legendRange.mode},datasets:exportedDatasets.map(d=>({datasetId:d.datasetId,sampling:d.kind==='scalar_band'?d.sampling:undefined}))});
                a.href=URL.createObjectURL(new Blob([png],{type:'image/png'}));setTimeout(()=>URL.revokeObjectURL(a.href),2000);
                a.download = 'isimpa-native-result-3d.png';
                a.click();
                return;
            }
            const source = document.querySelector<SVGSVGElement>(domain === 'point' ? '.native-result-canvas .echogram svg' : domain==='values'?'.native-result-canvas [aria-label="Captured band values"] svg':'.native-result-canvas svg.native-map');
            if (!source)
                throw Error('Switch to the plan view to export this mapping as SVG.');
            const clone = source.cloneNode(true) as SVGSVGElement;
            const originals = [source, ...source.querySelectorAll('*')], copies = [clone, ...clone.querySelectorAll('*')];
            originals.forEach((node, i) => {
                const style = getComputedStyle(node);
                for (const key of ['fill', 'stroke', 'stroke-width', 'font-family', 'font-size', 'opacity'])
                    copies[i].setAttribute(key, style.getPropertyValue(key));
            });
            const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg');
            svg.setAttribute('xmlns', ns);
            svg.setAttribute('viewBox', '0 0 1000 680');
            const title = document.createElementNS(ns, 'text');
            title.setAttribute('x', '20');
            title.setAttribute('y', '25');
            title.textContent = outputLabel + ' · ' + (domain === 'surface_samples' && groupSelection !== null ? displayedGroupNames.join(' + ') : selectedName) + ' · ' + selectionLabel;
            svg.append(title);
            const metadata = document.createElementNS(ns, 'metadata');
            metadata.textContent = JSON.stringify({ runId: jobId, inputHash: valid.inputHash, frequency: selectedFrequency, groups: domain === 'surface_samples' ? groupExport : null, legend: { min, max, mode: legendRange.mode }, datasets:exportedDatasets.map(d=>({datasetId:d.datasetId,sampling:d.kind==='scalar_band'?d.sampling:undefined})) });
            svg.append(metadata);
            clone.setAttribute('x', '0');
            clone.setAttribute('y', '45');
            clone.setAttribute('width', '1000');
            clone.setAttribute('height', '580');
            svg.append(clone);
            const footer = document.createElementNS(ns, 'text');
            footer.setAttribute('x', '20');
            footer.setAttribute('y', '650');
            footer.textContent = weightingLabel + (domain !== 'surface_samples' ? '' : ' · legend ' + min + '–' + max + ' ' + mapUnit) + ' · captured native results' + (jobIsRecovered(job!) ? ' · recovered / exit status unverified' : '');
            svg.append(footer);
            const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)], { type: 'image/svg+xml' })), a = document.createElement('a');
            a.href = url;
            a.download = 'isimpa-native-result.svg';
            a.click();
            setTimeout(() => URL.revokeObjectURL(url), 2000);
        }
        catch (e) {
            onError((e as Error).message);
        }
    };
    const historyOpen = panels.layout['run-history'].open;
    const detailsDocked = panels.layout['result-details'].open && panels.layout['result-details'].mode === 'docked';
    const changeMode = (next: ResultMode) => {
        if(next==='response'&&domain==='complex'){document.querySelector<HTMLSelectElement>('[aria-label="Transfer overlay"]')?.focus();return}
        if(next==='response'&&domain==='paths'){const tf=views.find(v=>v.domain.startsWith('complex:early.early.transfer.'));if(tf){chooseDomain(tf.domain);setTimeout(()=>document.querySelector<HTMLSelectElement>('[aria-label="Transfer overlay"]')?.focus(),300)}return}
        setMode(next);
        if (next !== 'single')
            setComparison(old => ({ ...old, quantityId: valid?.kind === 'scalar_band' ? valid.quantity.quantityId : undefined, kind: next === 'response' ? 'responses' : domain === 'values' ? 'values' : 'maps', view: next === 'response' ? 'overlay' : 'side' }));
    };
    const showReport = () => {
        if(domain==='paths'){window.dispatchEvent(new CustomEvent('isimpa-early-export',{detail:'report'}));return}
        if(domain==='complex'){directExport('report');return}
        if (mode !== 'single') {
            setReport(comparison);
            return;
        }
        const id = jobId || jobs.filter(jobHasResults).at(-1)?.runId;
        if (!id)
            return;
        setReport({ ...defaultComparison(jobs, domain === 'point' ? 'responses' : domain === 'values' ? 'values' : 'maps'), name: 'Captured results', ...(valid ? { quantityId: valid.quantity.quantityId } : {}), referenceRunId: id, alternativeRunId: id, frequencySelection: selectedFrequency, groups: groupSelection, referenceReceiverId: valid?.receiverId || null, alternativeReceiverId: valid?.receiverId || null, legend: { mode: legendRange.mode, min, max, differenceLimit: 6 } });
    };
    const reportDialog = report && <NativeReportDialog client={client} project={project} jobs={jobs} comparison={report} onProjectChange={p => onProjectChange?.(p)} onClose={() => setReport(null)}/>;
    if (mode !== 'single')
        return <><NativeComparison client={client} project={project} jobs={jobs} mode={mode} onMode={changeMode} definition={comparison} onDefinition={setComparison} onProjectChange={p => onProjectChange?.(p)} onReport={showReport} onError={onError}/>{reportDialog}</>;
    const captureEntities = captured?.sources.map(source => ({ ref: { projectId: project.context.projectId, scenarioId: captured.scenarioId, entityId: source.id, kind: 'source' as const }, label: source.label, nativeScope: 'object' as const, parentId: null, properties: 'xyz'.split('').map((axis, i) => ({ spec: { key: 'position.' + axis, label: axis, valueType: 'number' as const, unit: 'm', minimum: null, maximum: null, readOnly: true, required: true, choices: [] }, value: source.positionM[i], state: 'known' as const, provenance: { origin: 'native' as const, producer: 'Captured native input', producerVersion: '1', artifactHashes: [], notes: [] } })) })) || [];
    return <><main className="native-results-designed"><div className="command-ribbon"><ResultsRibbon mode="single" onMode={changeMode} canCompareValues={jobs.filter(jobHasResults).length >= 2} canCompareResponses={jobs.filter(jobHasResults).length >= 2} comparisonReason="Capture two completed runs to compare." canReport={!!valid} onReport={showReport} probeOpen={raw} onProbe={() => setRaw(v => !v)} historyOpen={historyOpen && panels.layout['run-history'].open} onHistory={() => { const open = !(historyOpen && panels.layout['run-history'].open); panels.set('run-history', { open }); }} detailsOpen={panels.layout['result-details'].open} onDetails={() => panels.set('result-details', { open: !panels.layout['result-details'].open })} onExportValues={exportCsv} onExportFigure={exportFigure} canExport={!loading && !!valid && (domain==='paths'||!!values.length)} canInspect={!loadingDatasets && !!valid && domain !== 'values'}/></div><div className="native-results-layout" data-details-side={panels.layout['result-details'].side || 'right'} data-details-docked={detailsDocked} style={{ gridTemplateColumns: (historyOpen && panels.layout['run-history'].open && panels.layout['run-history'].mode === 'docked' ? '240px ' : '') + (detailsDocked && panels.layout['result-details'].side === 'left' ? '340px ' : '') + 'minmax(0,1fr)' + (detailsDocked && panels.layout['result-details'].side !== 'left' ? ' 340px' : '') }}>{historyOpen && <DockablePanel id="run-history" title="Run history" className="panel"><div className="run-tree">{[...jobs].reverse().filter(jobHasResults).map(j => <button key={j.jobId} className={'run-tree-item ' + (j.jobId === jobId ? 'selected' : '')} onClick={() => chooseJob(j.jobId)}><strong>{t("Run")} {jobs.findIndex(x => x.jobId === j.jobId) + 1}</strong><small>{jobIsRecovered(j) ? 'Recovered results' : j.capture.request.methods[0].sourceIds.length + ' ' + (j.capture.request.methods[0].sourceIds.length === 1 ? 'source' : 'sources') + ' · ' + j.capture.request.requestedBandIds.length + (j.capture.bandAxis.bandwidth==='discrete'?' tones':' bands')}</small></button>)}</div></DockablePanel>}<div className="native-results-main"><NativeResultControls jobs={jobs} jobId={jobId} onJob={chooseJob} views={views} domain={viewId} onView={selectOutput} datasetId={datasetId} onDataset={chooseDataset} name={name} valid={frequencyDataset} selection={selectedFrequency} groups={resultGroups} groupSelection={groupSelection} onGroups={chooseGroups} onFrequency={next => {
            if (next.kind === 'single' && valid) {
                setBand(valid.bandAxis.bands.find(b => b.nominalHz === next.hz)!.id);
                setFrequencySelection(null);
            }
            else
                setFrequencySelection(next);
        }} busy={loading}/><section className="native-result-canvas result-canvas">{valid && <header className="native-result-heading view-caption"><span>{project.name} {t("\u00B7 Run")} {jobs.findIndex(j => j.jobId === jobId) + 1} {t("\u00B7 captured inputs")}</span><span>{outputLabel} · {selectedName} · {selectionLabel}</span></header>}{valid&&domain==='surface_samples'&&!loading&&values.length>0&&finite.length===0&&<p className="inline-note">{mapUnit==='°'?'Phase is undefined at these numerical nulls.':valid.quantity.referenceValue?'No finite level: selected samples have zero or unavailable recorded energy.':'No finite values are available for this selection.'}</p>}{job?.failureCode === 'exit_status_unverified' && <p className="inline-note">{t("Recovered files passed output validation, but the original process exit status was not observed. Treat this as recovered data, not a confirmed successful run.")}</p>}{datasets.filter(d => d.kind === 'unavailable').map(d => d.kind === 'unavailable' && <p className="inline-note" key={d.datasetId}>{d.reason}{onCatalog && <button onClick={onCatalog}>{t("Open Result catalog")}</button>}</p>)}{!valid ? <div className="native-result-empty" role="status">{loadingDatasets ? 'Loading captured results…' : job && !jobHasResults(job) ? <p>{job.state === 'failed' ? 'This calculation failed. Open Calculations to inspect its logs.' : job.state === 'cancelled' ? 'This calculation was cancelled. No captured results are available.' : job.state === 'interrupted' ? 'This calculation was interrupted. Open Calculations to inspect its logs.' : 'Results will appear when this calculation completes.'}</p> : noGroups ? <><p>{t("No mapping groups selected.")}</p><button onClick={() => chooseGroups(null)}>{t("Show all groups")}</button></> : <><p>{t("Inspect a completed run to view its captured results.")}</p>{!jobs.length && <p className="micro native-legacy-results-note">{onCatalog&&<button onClick={onCatalog}>Open Result catalog</button>}</p>}</>}</div> : domain==='paths'&&valid.kind==='saved_paths'?<NativeEarlyPaths key={valid.datasetId}client={client}project={project}dataset={valid}frequency={selectedFrequency.kind==='single'?selectedFrequency.hz:1000}onProject={p=>onProjectChange?.(p)}onError={onError}raw={raw}/>:domain === 'complex' && valid.kind === 'complex_transfer' ? <NativeComplexValues range={transferRange}onRangeChange={setTransferRange}unwrap={transferUnwrap}onUnwrap={setTransferUnwrap}client={client} project={project} jobs={jobs} datasets={datasets} dataset={valid} frequency={selectedFrequency.kind==='single'?selectedFrequency.hz:1000} onFrequency={hz=>{setBand(valid.bandAxis.bands.find(b=>b.nominalHz===hz)!.id);setFrequencySelection({kind:'single',hz})}} onProject={p=>onProjectChange?.(p)} onError={onError} raw={raw}/> : domain === 'values' && valid.kind === 'scalar_band' ? <NativeScalarValues client={client} dataset={valid} onError={onError}/> : raw ? <>{domain === 'point' && <><h3>{t("Captured spectrum \u00B7 total SPL")}</h3><table className="data-table"><thead><tr><th>{t("Band \u00B7 Hz")}</th><th>{t("dB re 20 \u00B5Pa")}</th></tr></thead><tbody>{spectrum.map(b => <tr key={b.frequency}><td>{b.frequency}</td><td>{b.level?.toFixed(3) ?? 'Unavailable'}</td></tr>)}</tbody></table><h3>{t("Time bins \u00B7 selected frequencies")}</h3></>}<table className="data-table"><thead><tr>{domain === 'surface_samples' && <><th>{t("Mapping surface")}</th><th>{t("Group")}</th></>}<th>{domain === 'point' ? 'Time · s' : 'Patch'}</th><th>{valid.quantity.unit}</th><th>{displayedUnit(valid.quantity)}</th></tr></thead><tbody>{measurementIndices.map(i => {const v=values[i];return <tr key={i} className={selectedPatch === i ? 'selected' : ''} onClick={() => domain === 'surface_samples' && void pickPatch(i)}>{domain === 'surface_samples' && <><td>{geometry?.samples?.[i] ? name(geometry.samples[i].receiverId) : selectedName}</td><td>{sampleDataset(i)?.receiverGroupPath || 'Ungrouped'}</td></>}<td>{domain === 'point' ? times[i] : (geometry?.samples?.[i]?.cellIndex ?? i) + 1}</td><td>{v ?? 'Missing'}</td><td>{levels[i]?.toFixed(3) ?? (v === 0 ? 'No recorded energy' : 'Missing')}</td></tr>;})}</tbody></table></> : domain === 'point' ? <><div className="native-real-badge">{analysis?.durationS || '—'} {t("s response \u00B7")} {weightingLabel}</div><EnergyResponseChart title={'Native SPPS · ' + name(valid.receiverId) + ' · ' + selectionLabel} points={points} secondary={secondary} duration={analysis?.durationS || 1} unit={relative ? 'dB re own peak' : 'dB re 20 µPa'} top={top} fit={metric && metric.value !== null && metric.fitStartS !== null && metric.fitEndS !== null ? [metric!.fitStartS!, metric!.fitEndS!] : null} extra={<><label><input type="checkbox" checked={showEdc} onChange={e => setEdc(e.target.checked)}/>{t("Schroeder decay")}</label><label><input type="checkbox" checked={relative} onChange={e => setRelative(e.target.checked)}/>{t("Relative scale")}</label></>}/><p className="micro">{t("Blue: recorded bin contributions. Green: backward-integrated decay. Empty energy bins are gaps, without an artificial \u221280 dB tail.")}</p><div className="native-metric-cards">{analysis?.metrics.map(m => <button key={m.id} className={selectedMetric === m.id ? 'active' : ''} onClick={() => setMetric(m.id)} title={m.reason || 'Show fit details'}><strong>{m.label}</strong><span>{m.value === null ? 'Unavailable' : m.value.toFixed(2) + ' ' + (m.unit === 'dB re 20 µPa' ? 'dB' : m.unit)}</span>{m.status === 'caution' && <small>{t("Review fit")}</small>}</button>)}</div></> : <div className="native-map-frame"><div className="native-map-toolbar result-view-controls"><button className={mapView === 'plan' ? 'active' : ''} onClick={() => setMapView('plan')}>{t("Plan / XY")}</button><button className={mapView === '3d' ? 'active' : ''} onClick={() => setMapView('3d')}>{t("3D mapping")}</button>{mapView==='plan'&&<button aria-pressed={contours} onClick={()=>setContours(v=>!v)}>Cell contours</button>}</div>{mapView === '3d' && valid.kind === 'scalar_band' && valid.contextGeometry ? <div className="native-map-3d"><NativeScene client={client} project={{ ...project, geometry: valid.contextGeometry, selection: [], entities: captureEntities }} onPick={() => { }} onReady={setMapEngine} overlay={overlay} onSamplePick={i => void pickPatch(i)} selectedSample={selectedPatch}/></div> : svgMap()}<div className="color-legend native-map-legend"><section>{mapUnit}</section><i style={mapUnit==='°'?{background:'linear-gradient(90deg,#cc4d4d,#cccc4d,#4dcc4d,#4dcccc,#4d4dcc,#cc4dcc,#cc4d4d)'}:undefined}/><div><span>{min}</span><span>{max}</span></div></div></div>}</section></div><DockablePanel id="result-details" title="Result details" className="native-result-details"><div className="native-details-body">{inspection && <CellInspector inspection={inspection} onClose={() => { setInspection(null); setSelectedPatch(-1); }} onBand={hz => {
                const band = frequencyDataset?.bandAxis.bands.find(b => b.nominalHz === hz);
                if (band) {
                    setBand(band.id);
                    setFrequencySelection(null);
                }
            }}/>} {outputSummary}{domain === 'point' ? <><NativeAcousticSettings busy={loading} onApply={setAcousticOptions}/><h3>{metric?.label || 'Response quality'}</h3>{metric && <><strong className={'native-fit-state ' + metric.status}>{metric.value === null ? 'Unavailable' : metric.value.toFixed(3) + ' ' + metric.unit}</strong><p>{metric.reason || 'Fit meets the displayed software quality checks.'}</p>{metric.fitStartS !== null && <p>{t("Fit:")} {(metric.fitStartS * 1000).toFixed(1)}–{(metric.fitEndS! * 1000).toFixed(1)} {t("ms")}<br />{t("R\u00B2:")} {metric.rSquared?.toFixed(4)}</p>}</>}<details open><summary>{t("Response quality")}</summary><p>{analysis?.positiveBins ?? 0} {t("positive bins")}<br />{t("Last recorded energy:")} {analysis?.lastNonzeroS?.toFixed(3) ?? '—'} {t("s")}</p>{analysis?.warnings.map((w, i) => <p key={i}>{w}</p>)}</details></> : domain==='paths'?<p>Captured individual direct and first-order specular contributions. Surface/group exclusions are viewer filters. They do not remove physical boundaries or alter captured maps.</p>:domain === 'complex' ? <p>Magnitude and phase retain the captured complex RMS pressure. Independent signal inputs have separate transfers; there is no combined phase. Save an inspection to retain the overlay and phase view in this scenario.</p> : domain === 'values' ? <p>{t("Band values retain their own units. Frequency aggregation is enabled only for quantities with an established energy sum.")}</p> : <><h3>{t("Legend limits")}<span>{mapUnit}</span></h3><span className="micro" aria-label="Legend range mode">{mapUnit==='°'?'Fixed cyclic scale':legendRange.mode === 'auto' ? 'Auto range' : 'Manual range'}</span><div className="two-fields"><label className="field">{t("Minimum")}<input aria-label="Native legend minimum" disabled={mapUnit==='°'} type="number" value={min} onChange={e => {
                const n = e.target.valueAsNumber;
                if (Number.isFinite(n) && n < max)
                    setLegendRange(manualLegendRange(n, max));
            }}/></label><label className="field">{t("Maximum")}<input aria-label="Native legend maximum" disabled={mapUnit==='°'} type="number" value={max} onChange={e => {
                const n = e.target.valueAsNumber;
                if (Number.isFinite(n) && n > min)
                    setLegendRange(manualLegendRange(min, n));
            }}/></label></div><button disabled={mapUnit==='°'} aria-pressed={legendRange.mode === 'auto'} onClick={() => setLegendRange({ mode: 'auto' })}>{t("Auto range")}</button><p>{valid ? measurementIndices.filter(i => values[i] === null).length : 0} {t("unavailable cells \u00B7")} {valid ? measurementIndices.filter(i => values[i] === 0).length : 0} {valid?.quantity.referenceValue===null?t('zero-valued cells.'):t('zero-energy cells.')}</p><p>{t("Each triangle represents a patch of the receiving surface. Hover over the map for its level.")}</p></>}{domain === 'surface_samples' && job?.capture.effectiveMethods[0]?.methodId === 'spps' && <details><summary>{t("Derive surface parameters")}</summary><label className="field">{t("Parameter")}<select aria-label="Surface parameter" value={mapMetric} onChange={e => setMapMetric(e.target.value)}>{['edt', 't20', 't30', 'c50', 'c80', 'd50', 'ts', 'stearly'].map(v => <option key={v} value={v}>{v.toUpperCase()}</option>)}</select></label><p className="micro">{t("Choose one captured band. Unreliable cells stay unavailable. Original energy files are unchanged.")}</p><NativeAcousticSettings busy={loading} onApply={setAcousticOptions}/><button disabled={loading || selectedFrequency.kind !== 'single'} onClick={() => void deriveMaps()}>{t("Derive map")}</button></details>}{valid && <details><summary>{t("Dataset & method")}</summary><p>{selectionLabel} {valid?.quantity.spectralAggregation==='energy_sum'?t('· energy sum before derivation'):t('· native band value; no cross-band averaging')}</p><p>{job?.capture.provenance.origin} · {valid?.quantity.unit} {t("\u00B7 reference")} {valid?.quantity.referenceValue}</p><p>{t("Input:")} {valid?.inputHash}</p><p>{t("Geometry:")} {valid?.geometryHash}</p>{valid?.provenance.notes.map((note, i) => <p key={'provenance-' + i}>{note}</p>)}{job?.capture.request.methods[0].settings.map(s => <p key={s.key}>{s.key}: {String(s.value)}</p>)}</details>}</div></DockablePanel></div></main>{reportDialog}</>;
}
