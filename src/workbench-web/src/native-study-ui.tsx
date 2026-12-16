import { t } from './native-i18n';
import React, { useEffect, useRef, useState } from 'react';
import type { NativeClient, ProjectSnapshot, Job, Dataset } from './native-client';
import type { ComparisonDefinition, ReportDefinition, AssetRef } from './native-contract.generated';
import { Button } from './components';
import { useDraftRegistration } from './drafts';
import { LifecycleModal } from './lifecycle-ui';
import { jobHasResults } from './native-job-progress';
import './native-study.css';
export function NativeScenarios({ project, busy, onDuplicate, onActivate, onRename, onClose }: {
    project: ProjectSnapshot;
    busy: boolean;
    onDuplicate: (name: string) => Promise<void>;
    onActivate: (id: string) => Promise<void>;
    onRename: (id: string, name: string) => Promise<void>;
    onClose: () => void;
}) {
    const current = project.study?.scenarios.find(s => s.id === project.context.scenarioId), [name, setName] = useState((current?.name || 'Baseline') + ' copy'), [renaming, setRenaming] = useState(''), [renamed, setRenamed] = useState(''), [error, setError] = useState('');
    const action = async (fn: () => Promise<void>, close = false) => {
        setError('');
        try {
            await fn();
            if (close)
                onClose();
        }
        catch (e) {
            setError((e as Error).message);
        }
    };
    return <LifecycleModal title="Scenarios" onClose={onClose}><div className="native-scenario-list">{project.study?.scenarios.map(s => <div key={s.id} className={'native-scenario-row ' + (s.id === project.context.scenarioId ? 'active' : '')}><strong>{s.name}</strong>{renaming === s.id ? <><input aria-label="Rename scenario" value={renamed} onChange={e => setRenamed(e.target.value)}/><Button disabled={busy || !renamed.trim()} onClick={() => void action(async () => { await onRename(s.id, renamed); setRenaming(''); })}>{t("Save name")}</Button></> : <><Button disabled={busy || s.id === project.context.scenarioId} onClick={() => void action(() => onActivate(s.id), true)}>{t("Edit")}</Button><Button disabled={busy} onClick={() => { setRenaming(s.id); setRenamed(s.name); }}>{t("Rename")}</Button></>}</div>)}</div><div className="native-scenario-create"><label className="field">{t("Duplicate")} {current?.name || 'current scenario'}<input aria-label="New scenario name" value={name} onChange={e => setName(e.target.value)}/></label><Button icon="copy" className="primary" disabled={busy || !name.trim()} onClick={() => void action(() => onDuplicate(name), true)}>{t("Duplicate scenario")}</Button></div><p className="micro">{t("Scenarios share object lineage and keep their inputs independent. Runs remain captured evidence.")}</p>{error && <p role="alert" className="native-inline-error">{error}</p>}</LifecycleModal>;
}
export function NativeReportDialog({ client, project, jobs, comparison, onProjectChange, onClose }: {
    client: NativeClient;
    project: ProjectSnapshot;
    jobs: Job[];
    comparison: ComparisonDefinition;
    onProjectChange: (p: ProjectSnapshot) => void;
    onClose: () => void;
}) {
    const [name, setName] = useState('Acoustic study report'), [notes, setNotes] = useState(''), [includeInputs, setInputs] = useState(true), [includeValues, setValues] = useState(false), [includeResponse, setResponse] = useState(comparison.kind === 'maps'), [includeMap, setMap] = useState(comparison.kind !== 'maps'), [receivers, setReceivers] = useState<Extract<Dataset, {
        kind: 'energy_time';
    }>[]>([]), [receiver, setReceiver] = useState(comparison.referenceReceiverId || ''), [html, setHtml] = useState(''), [busy, setBusy] = useState(false), [error, setError] = useState(''), [reportId, setId] = useState<string>(crypto.randomUUID()), [selected, setSelected] = useState<ReportDefinition | null>(null), [closing, setClosing] = useState(false), [touched, setTouched] = useState(false), [pendingSwitch, setPendingSwitch] = useState<(() => void) | null>(null);
    const frame = useRef<HTMLIFrameElement>(null);
    const [receiversLoading,setReceiversLoading]=useState(true);
    useEffect(() => {
        let stopped = false;setReceiversLoading(true);
        client.command<Dataset[]>('result.list', { runId: comparison.referenceRunId }, project.context).then(ds => {
            if (stopped)
                return;
            const points = ds.filter((d): d is Extract<Dataset, {
                kind: 'energy_time';
            }> => d.kind === 'energy_time');
            setReceivers(points);if(!points.length)setResponse(false);
            setReceiver(current => points.some(p=>p.receiverId===current)?current:points[0]?.receiverId||'');
        }).catch(e => {
            if (!stopped)
                setError(String(e));
        }).finally(()=>{if(!stopped)setReceiversLoading(false)});
        return () => { stopped = true; };
    }, [comparison.referenceRunId]);
    const definition = (): ReportDefinition => {
        if (selected)
            return { ...selected, name, notes, includeInputs, includeValues, htmlSha256: null };
        const sections: ComparisonDefinition[] = [];
        if (comparison.kind === 'maps' && includeResponse && receiver)
            sections.push({ ...comparison, id: comparison.id + '-response', name: 'Point receiver response and metrics', kind: 'responses', referenceReceiverId: receiver, alternativeReceiverId: receiver, view: 'overlay' });
        if (comparison.kind !== 'maps' && includeMap)
            sections.push({ ...comparison, id: comparison.id + '-maps', name: 'Captured mapping comparison', kind: 'maps', view: 'side' });
        return { id: reportId, name, notes, comparison, includeInputs, includeValues, htmlSha256: null, sections };
    };
    const stable = (value: unknown): string => JSON.stringify(value, (_key, v) => v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => a.localeCompare(b))) : v);
    const current = definition(), saved = project.study?.reports.find(r => r.id === current.id), dirty = saved ? stable({ ...saved, htmlSha256: null, sections: saved.sections || [] }) !== stable({ ...current, htmlSha256: null, sections: current.sections || [] }) : touched;
    useDraftRegistration('native-report-editor', dirty, { label: 'report definition', discard: onClose, edit: () => document.querySelector<HTMLInputElement>('[aria-label="Report name"]')?.focus() });
    const close = () => dirty ? setClosing(true) : onClose();
    const change = () => { setTouched(true); setHtml(''); };
    const switchReport = (action: () => void) => {
        if (dirty)
            setPendingSwitch(() => action);
        else
            action();
    };
    const generate = async (save: boolean) => {
        setBusy(true);
        setError('');
        try {
            let def = definition(), ctx = project.context;
            if (save) {
                const p = await client.command<ProjectSnapshot>('report.save', { definition: def }, project.context);
                onProjectChange(p);
                ctx = p.context;
                def = p.study!.reports.find(r => r.id === def.id)!;
                setSelected(def);
            }
            const asset = await client.command<AssetRef>('report.export', { definition: def }, ctx);
            const response = await client.request('/api/v1/assets/' + asset.assetId);
            setHtml(await response.text());
            return true;
        }
        catch (e) {
            setError((e as Error).message);
            return false;
        }
        finally {
            setBusy(false);
        }
    };
    const download = async () => {
        setBusy(true);
        try {
            const asset = await client.command<AssetRef>('report.export', { definition: definition() }, project.context);
            await client.download(asset);
        }
        catch (e) {
            setError(String(e));
        }
        finally {
            setBusy(false);
        }
    };
    const load = (r: ReportDefinition) => { setSelected(r); setId(r.id); setName(r.name); setNotes(r.notes); setInputs(r.includeInputs); setValues(r.includeValues); setTouched(false); setHtml(''); };
    return <LifecycleModal title="Report" onClose={close} wide><div className="native-saved-reports">{project.study?.reports.map(r => <Button key={r.id} active={selected?.id === r.id} onClick={() => switchReport(() => load(r))}>{r.name}</Button>)}{!!project.study?.reports.length && <Button onClick={() => switchReport(() => { setSelected(null); setId(crypto.randomUUID()); setName('Acoustic study report'); setNotes(''); setTouched(false); setHtml(''); })}>{t("New report")}</Button>}</div><div className="native-report-layout"><div className="native-report-options">{pendingSwitch && <div className="inline-note"><p>{t("Save report changes before switching?")}</p><Button disabled={busy} onClick={() => void generate(true).then(ok => {
                if (ok) {
                    pendingSwitch();
                    setPendingSwitch(null);
                }
            })}>{t("Save and switch")}</Button><Button disabled={busy} onClick={() => { pendingSwitch(); setPendingSwitch(null); }}>{t("Discard and switch")}</Button><Button disabled={busy} onClick={() => setPendingSwitch(null)}>{t("Keep editing")}</Button></div>}{closing && <div className="inline-note"><p>{t("Save report changes before closing?")}</p><Button disabled={busy} onClick={() => void generate(true).then(ok => {
                if (ok)
                    onClose();
            })}>{t("Save and close")}</Button><Button disabled={busy} onClick={onClose}>{t("Discard changes")}</Button><Button disabled={busy} onClick={() => setClosing(false)}>{t("Keep editing")}</Button></div>}<p className="micro">{dirty ? 'Unsaved report changes' : saved ? 'Saved report definition' : 'New report'}</p><label className="field">{t("Report name")}<input aria-label="Report name" value={name} onChange={e => { setName(e.target.value); change(); }}/></label><label className="field">{t("Notes")}<textarea aria-label="Report notes" value={notes} onChange={e => { setNotes(e.target.value); change(); }}/></label><label className="check"><input type="checkbox" checked={includeInputs} onChange={e => { setInputs(e.target.checked); change(); }}/>{t("Changed inputs and settings")}</label><label className="check"><input type="checkbox" checked={includeValues} onChange={e => { setValues(e.target.checked); change(); }}/>{t("Append visible patch values")}</label>{!selected && (comparison.kind === 'maps' ? <><label className="check"><input type="checkbox" checked={includeResponse} disabled={!receivers.length} onChange={e => { setResponse(e.target.checked); change(); }}/>{t("Point response and metrics")}</label>{includeResponse && <label className="field">{t("Point receiver")}<select aria-label="Report point receiver" value={receiver} onChange={e => { setReceiver(e.target.value); change(); }}>{receivers.map(d => <option key={d.receiverId} value={d.receiverId}>{d.receiverLabel || d.receiverId}</option>)}</select></label>}</> : <label className="check"><input type="checkbox" checked={includeMap} onChange={e => { setMap(e.target.checked); change(); }}/>{t("Include mapping comparison")}</label>)}<div className="native-report-actions"><Button disabled={busy || receiversLoading || !name.trim() || comparison.kind==='maps'&&includeResponse&&!receiver} onClick={() => void generate(false)}>{t("Preview")}</Button><Button className="primary" disabled={busy || receiversLoading || !name.trim() || comparison.kind==='maps'&&includeResponse&&!receiver} onClick={() => void generate(true)}>{t("Save report")}</Button><Button icon="download" disabled={busy || receiversLoading || !name.trim() || comparison.kind==='maps'&&includeResponse&&!receiver} onClick={() => void download()}>{t("Export HTML")}</Button><Button disabled={!html || busy} onClick={() => frame.current?.contentWindow?.print()}>{t("Print / PDF")}</Button></div>{busy && <p role="status">{t("Preparing captured report\u2026")}</p>}{error && <p role="alert" className="native-inline-error">{error}</p>}</div><iframe ref={frame} title="Native report preview" className="native-report-preview" srcDoc={html || '<!doctype html><body style="font:14px system-ui;color:#5a7184;padding:30px">Preview a report from its selected captured runs.</body>'}/></div></LifecycleModal>;
}
