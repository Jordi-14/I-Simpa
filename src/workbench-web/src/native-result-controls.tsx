import { t } from './native-i18n';
import { ResultGroupFilter } from './result-group-filter';
import type { ResultGroupSelection, ResultGroupOption } from './result-group-selection';
import React from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import type { Dataset, Job } from './native-client';
import { jobHasResults, jobIsRecovered, jobStatusLabel } from './native-job-progress';
import { FrequencySelector } from './frequency-selector';
import { orderedBands, type FrequencySelection } from './frequency-selection';
import './native-result-controls.css';
type ReadyDataset = Exclude<Dataset, {
    kind: 'unavailable';
}>;
export interface NativeResultView {
    domain: string;
    label: string;
    unit?: string;
    datasets: ReadyDataset[];
}
/** Only views backed by captured, supported datasets belong in the result picker. */
export function nativeResultViews(datasets: Dataset[]): NativeResultView[] {
    const points = datasets.filter((d): d is Extract<Dataset, {
        kind: 'energy_time';
    }> => d.kind === 'energy_time' && d.receiverDomain === 'point');
    const surfaces = datasets.filter((d): d is Extract<Dataset, {
        kind: 'scalar_band';
    }> => d.kind === 'scalar_band' && d.receiverDomain === 'surface_samples');
    const quantities = [...new Set(surfaces.map(d => d.quantity.quantityId))];
    const surfaceViews = quantities.map(quantity => { const selected = surfaces.filter(d => d.quantity.quantityId === quantity), q = selected[0].quantity; const classical = quantity.startsWith('native.ctr.'); const label = selected[0].quantityLabel || (classical ? (quantity.includes('.direct_') ? 'Direct level' : quantity.includes('.sabine_') ? 'Total level · Sabine' : 'Total level · Eyring') : (quantity.includes('direct') ? (q.unit === 'W/m²' ? 'Direct intensity level' : 'Direct SPL') : (q.unit === 'W/m²' ? 'Total intensity level' : 'Total SPL'))); return { domain: quantities.length === 1 && !classical ? 'surface_samples' : 'surface_samples:' + quantity, label, unit: q.referenceValue ? 'dB' : q.unit, datasets: selected }; });
    const scalarPoints = datasets.filter((d): d is Extract<Dataset, {
        kind: 'scalar_band';
    }> => d.kind === 'scalar_band' && d.receiverDomain === 'point' && !d.quantity.quantityId.includes('.phase.'));
    const scalarViews = [...new Set(scalarPoints.map(d => d.quantity.quantityId))].map(qid => { const ds = scalarPoints.filter(d => d.quantity.quantityId === qid); return { domain: 'values:' + qid, label:(ds[0].receiverId.startsWith('room-')?'Room · ':'Point · ')+(ds[0].quantityLabel||qid), unit: ds[0].quantity.referenceValue ? 'dB' : ds[0].quantity.unit, datasets: ds }; });
    const complex = datasets.filter((d): d is Extract<Dataset,{kind:'complex_transfer'}> => d.kind==='complex_transfer');
    const transferViews=[...new Set(complex.map(d=>d.quantity.quantityId))].map(qid=>({domain:'complex:'+qid,label:complex.find(d=>d.quantity.quantityId===qid)!.quantityLabel||'Complex transfer',datasets:complex.filter(d=>d.quantity.quantityId===qid)}));
    const pathViews=datasets.filter((d):d is Extract<Dataset,{kind:'saved_paths'}>=>d.kind==='saved_paths');
    return [...surfaceViews, ...scalarViews, ...transferViews,...(pathViews.length?[{domain:'paths',label:'Reflection paths',datasets:pathViews}]:[]), ...(points.length ? [{ domain: 'point', label: 'Echogram', datasets: points }] : [])];
}
export function NativeResultControls({ jobs, jobId, onJob, views, domain, onView, datasetId, onDataset, name, valid, selection, onFrequency, busy, groups, groupSelection, onGroups }: {
    jobs: Job[];
    jobId: string;
    onJob: (id: string) => void;
    views: NativeResultView[];
    domain: string;
    onView: (domain: string) => void;
    datasetId: string;
    onDataset: (id: string) => void;
    name: (id: string) => string;
    valid: ReadyDataset | null;
    selection: FrequencySelection;
    onFrequency: (selection: FrequencySelection) => void;
    busy: boolean;
    groups: ResultGroupOption[];
    groupSelection: ResultGroupSelection;
    onGroups: (groups: ResultGroupSelection) => void;
}) {
    const pending = jobs.find(j => j.jobId === jobId && !jobHasResults(j));
    const view = views.find(v => v.domain === domain), receivers = view?.datasets || [], axis = valid ? orderedBands(valid.bandAxis.bands) : [], index = selection.kind === 'single' ? axis.findIndex(b => b.nominalHz === selection.hz) : -1;
    const receiverName = (d: ReadyDataset) => { const label = name(d.receiverId), duplicates = receivers.filter(r => name(r.receiverId) === label); return duplicates.length > 1 ? label + ' · ' + (duplicates.findIndex(r => r.datasetId === d.datasetId) + 1) : label; };
    const options = [...(domain.startsWith('surface_samples') && receivers.length > 1 ? [{ value: 'all', label: groupSelection === null ? 'All captured surfaces' : 'All visible surfaces' }] : []), ...receivers.map(d => ({ value: d.datasetId, label: receiverName(d) }))];
    const step = (delta: number) => {
        const band = axis[index + delta];
        if (band)
            onFrequency({ kind: 'single', hz: band.nominalHz });
    };
    return <div className="native-result-controls native-result-filters" aria-label="Result selection" aria-busy={busy}>
  <label className="native-run-control">{t("Captured run")}<select aria-label="Native captured run" value={jobId} onChange={e => onJob(e.target.value)}>{pending && <option value={pending.jobId} disabled>{t("Run")} {jobs.findIndex(j => j.jobId === pending.jobId) + 1} · {['failed', 'cancelled', 'interrupted'].includes(pending.state) ? jobStatusLabel(pending) : 'awaiting results'}</option>}{[...jobs].reverse().filter(jobHasResults).map(j => <option key={j.jobId} value={j.jobId}>{t("Run")} {jobs.findIndex(x => x.jobId === j.jobId) + 1} · {jobIsRecovered(j) ? 'recovered results' : j.capture.request.methods[0].sourceIds.length + ' ' + (j.capture.request.methods[0].sourceIds.length === 1 ? 'source' : 'sources')}</option>)}</select></label>
  {views.length > 0 && <div className="native-output-control"><span className="native-control-label">{t("Output")}</span><div className="result-quantity-tabs native-output-tabs" role="group" aria-label="Calculated outputs">{views.length>4?<select aria-label="Calculated output" value={domain} onChange={e=>onView(e.target.value)}>{views.map(v=><option key={v.domain} value={v.domain}>{v.label}{v.unit?' · '+v.unit:''}</option>)}</select>:views.length === 1 ? <span className="native-current-output" data-native-output={view?.domain}>{view?.label}{view?.unit && <small>{view.unit}</small>}</span> : views.map(v => <button key={v.domain} data-native-output={v.domain} aria-pressed={domain === v.domain} className={domain === v.domain ? 'active' : ''} title={v.domain === 'point' ? 'Energy over time · point receivers' : 'Captured band quantity and measurement support'} onClick={() => onView(v.domain)}>{v.label}{v.unit && <small>{v.unit}</small>}</button>)}</div></div>}
  {domain.startsWith('surface_samples') && groups.length > 1 && <ResultGroupFilter groups={groups} value={groupSelection} onChange={onGroups} ariaLabel="Native mapping groups"/>}
  {!!options.length && <label className="native-receiver-control">{domain === 'point' || domain==='paths' || domain.startsWith('complex:') ? 'Point receiver' : domain.startsWith('values:') ? 'Scope / receiver' : 'Mapping surface'}{options.length > 1 ? <select aria-label="Native result receiver" title={options.find(o => o.value === datasetId)?.label} value={datasetId} onChange={e => onDataset(e.target.value)}>{options.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}</select> : <span className="native-result-static" title={options[0].label}>{options[0].label}</span>}</label>}
  {valid && <div className="native-frequency-control">{selection.kind === 'single' && axis.length > 1 && <button className="native-frequency-step" aria-label="Previous calculated band" title="Previous calculated band" disabled={index <= 0} onClick={() => step(-1)}><ChevronLeft size={16}/></button>}<FrequencySelector label={valid.bandAxis.bandwidth==='discrete'?'Frequency · tone':'Frequency'} bands={valid.bandAxis.bands} canAggregate={valid.quantity.spectralAggregation === 'energy_sum'} reason={valid.quantity.spectralAggregation === 'energy_sum' ? undefined : 'This quantity has no established energy aggregation.'} weighting={valid.quantity.weighting} bandwidth={valid.bandAxis.bandwidth} selection={selection} ariaLabel="Native result band" onChange={onFrequency} showSummary={false} compact/>{selection.kind === 'single' && axis.length > 1 && <button className="native-frequency-step" aria-label="Next calculated band" title="Next calculated band" disabled={index < 0 || index >= axis.length - 1} onClick={() => step(1)}><ChevronRight size={16}/></button>}</div>}
  {busy && <span className="native-result-loading" role="status">{t("Loading\u2026")}</span>}
 </div>;
}
