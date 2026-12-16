import React, { useState } from 'react';
import { LifecycleModal } from './lifecycle-ui';
import { Button } from './components';
import type { NativeClient, ProjectSnapshot } from './native-client';
import type { SourceProcessing } from './native-contract.generated';
import { useDraftRegistration } from './drafts';
export function NativeSourceProcessing({ client, project, onProject, onClose }: {
    client: NativeClient;
    project: ProjectSnapshot;
    onProject: (p: ProjectSnapshot) => Promise<void>;
    onClose: () => void;
}) {
    const sources = project.entities.filter(e => e.ref.kind === 'source'), [picked, setPicked] = useState(project.selection.find(r => r.kind === 'source')?.entityId || sources[0]?.ref.entityId || ''), [values, setValues] = useState<Record<string, SourceProcessing>>(() => Object.fromEntries(sources.map(e => [e.ref.entityId, e.sourceProcessing || { model: 'ideal_point', gainDb: 0, delayMs: 0, polarity: 1, signalId: 'input-' + e.ref.entityId, signalName: e.label + ' input', referenceSplDb: 80, referenceDistanceM: 1, idealAssumptionConfirmed: false }]))), [enabled, setEnabled] = useState<string[]>(sources.filter(e => e.sourceProcessing).map(e => e.ref.entityId)), [dirty, setDirty] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState(''), [closing, setClosing] = useState(false);
    const row = values[picked], entity = sources.find(e => e.ref.entityId === picked), buses = [...new Map(Object.values(values).map(v => [v.signalId, v.signalName])).entries()];
    useDraftRegistration('native-source-processing', dirty, { owner: 'native-source-processing', label: 'Source processing', discard: () => setDirty(false), edit: () => { } });
    const set = (change: Partial<SourceProcessing>) => { setDirty(true); setEnabled(ids => [...new Set([...ids, picked])]); setValues(v => ({ ...v, [picked]: { ...v[picked], ...change } })); };
    const shared = () => { const signalId = 'input-' + crypto.randomUUID(); setValues(v => Object.fromEntries(Object.entries(v).map(([id, p]) => [id, { ...p, signalId, signalName: 'Common input' }]))); setEnabled(sources.map(e => e.ref.entityId)); setDirty(true); };
    async function save() {
        setBusy(true);
        setError('');
        try {
            const next = await client.command<ProjectSnapshot>('workspace.apply', { action: 'source-processing', ids: enabled, text: JSON.stringify({ sources: enabled.map(id => ({ id, processing: values[id] })) }) }, project.context);
            await onProject(next);
            setDirty(false);
            onClose();
        }
        catch (e) {
            setError(String(e));
        }
        finally {
            setBusy(false);
        }
    }
    return <LifecycleModal title="Source processing" wide busy={busy} onClose={() => dirty ? setClosing(true) : onClose()}>{closing && <div className="inline-note">Keep editing or discard these channel edits.<Button onClick={() => setClosing(false)}>Keep editing</Button><Button onClick={() => { setDirty(false); onClose(); }}>Discard and close</Button></div>}{error && <p role="alert">{error}</p>}<div className="native-actions"><label className="field">Source<select aria-label="Processing source" value={picked} onChange={e => setPicked(e.target.value)}>{sources.map(e => <option key={e.ref.entityId} value={e.ref.entityId}>{e.label}</option>)}</select></label><Button onClick={shared}>Share one input</Button><Button onClick={() => { setValues(v => Object.fromEntries(Object.entries(v).map(([id, p]) => [id, { ...p, signalId: 'input-' + id, signalName: (sources.find(e => e.ref.entityId === id)?.label || 'Source') + ' input' }]))); setEnabled(sources.map(e => e.ref.entityId)); setDirty(true); }}>Independent inputs</Button></div>{row && <><div className="two-fields"><label className="field">Radiator model<select aria-label="Radiator model" value={row.model} onChange={e => set({ model: e.target.value as SourceProcessing['model'] })}><option value="ideal_point">Calibrated ideal point source</option><option value="complex_point">Calibrated complex point response</option></select></label><label className="field">Signal input<select aria-label="Signal input" value={row.signalId} onChange={e => set({ signalId: e.target.value, signalName: values[Object.keys(values).find(id => values[id].signalId === e.target.value)!].signalName })}>{buses.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label><label className="field">Input name<input aria-label="Signal input name" value={row.signalName} onChange={e => { const name = e.target.value; setValues(v => Object.fromEntries(Object.entries(v).map(([id, p]) => [id, p.signalId === row.signalId ? { ...p, signalName: name } : p]))); setEnabled(sources.map(e => e.ref.entityId)); setDirty(true); }}/></label><label className="field">Channel gain · dB<input aria-label="Channel gain" type="number" value={row.gainDb} onChange={e => set({ gainDb: e.target.valueAsNumber })}/></label><label className="field">Channel delay · ms<input aria-label="Channel delay" type="number" min="0" value={row.delayMs} onChange={e => set({ delayMs: e.target.valueAsNumber })}/></label><label className="check"><input aria-label="Reverse polarity" type="checkbox" checked={row.polarity === -1} onChange={e => set({ polarity: e.target.checked ? -1 : 1 })}/>Reverse polarity</label><label className="field">Reference distance · m<input aria-label="Reference distance" type="number" value={row.referenceDistanceM} onChange={e => set({ referenceDistanceM: e.target.valueAsNumber })}/></label>{row.model === 'ideal_point' && <label className="field">RMS SPL at reference distance · dB<input aria-label="Reference SPL" type="number" value={row.referenceSplDb ?? 80} onChange={e => set({ referenceSplDb: e.target.valueAsNumber })}/></label>}</div>{row.model === 'ideal_point' ? <label className="check"><input aria-label="Confirm ideal model" type="checkbox" checked={!!row.idealAssumptionConfirmed} onChange={e => set({ idealAssumptionConfirmed: e.target.checked })}/>Use an ideal point radiator with zero intrinsic phase. The legacy loudspeaker asset remains stored; this calculation uses the declared ideal model.</label> : <><label className="field">Complex calibration CSV · RMS Pa per unit input<input type="file" aria-label="Complex calibration CSV" accept=".csv" onChange={async (e) => {
                    try {
                        const file = e.target.files?.[0];
                        if (!file)
                            return;
                        if (file.size > 200000)
                            throw Error('Use a CSV below 200 KB');
                        const text = await file.text();
                        const lines = text.trim().split(/\r?\n/);
                        if (lines.shift() !== 'frequency_hz,real_pa,imag_pa')
                            throw Error('Use frequency_hz,real_pa,imag_pa');
                        set({ responseCsv: text, responseName: file.name, response: lines.map(l => l.split(',').map(Number)) });
                    }
                    catch (e) {
                        setError(String(e));
                    }
                }}/></label><label className="field">Calibration phase reference<select aria-label="Calibration phase reference" value={row.phaseIncludesReferenceTravel === undefined ? '' : row.phaseIncludesReferenceTravel ? 'measured' : 'origin'} onChange={e => { if (e.target.value)
                set({ phaseIncludesReferenceTravel: e.target.value === 'measured' }); }}><option value="" disabled>Choose the documented reference…</option><option value="measured">Measured at reference distance · travel included</option><option value="origin">Acoustic origin · reference travel excluded</option></select></label><p className="micro">{row.responseName ? row.responseName + ' · ' : ''}{row.response?.length || 0} calibrated samples. Frequency matches are exact; unknown phase is not filled.</p></>}<p className="micro">Existing source emission delay is retained and added once. Shared inputs sum complex pressure; independent inputs sum mean-square pressure. Direct sound uses this RMS pressure calibration. SPPS uses the source sound-power spectrum with channel gain and delay, retaining its energy-only summation.</p></>}<div className="modal-actions"><Button disabled={busy || !enabled.length} className="primary" onClick={() => void save()}>Apply processing</Button></div></LifecycleModal>;
}
