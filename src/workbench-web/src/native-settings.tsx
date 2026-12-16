import { t } from './native-i18n';
import { useDraftRegistration } from './drafts';
import React, { useState } from 'react';
import { doc, clone, uid, type Project } from './domain';
import { meshDefaults, transportDefaults, type TransportDesign, type MeshDesign, type SignalBus, type DspStage } from './native-design';
import { Button } from './components';
import { VectorFields } from './model-tools';
export function NativeTransportOptions({ project, id }: {
    project: Project;
    id: string;
}) {
    const [draft, setDraft] = useState<TransportDesign>(clone(project.nativeDesign?.transport?.[id] || transportDefaults())), [error, setError] = useState(''), [saved, setSaved] = useState(false);
    const dirty = JSON.stringify(draft) !== JSON.stringify(project.nativeDesign?.transport?.[id] || transportDefaults());
    useDraftRegistration('native-transport-' + id, dirty, { label: 'Native transport options', apply: () => doc.commit('Store native transport options', p => { p.nativeDesign ||= { schema: 1 }; (p.nativeDesign.transport ||= {})[id] = clone(draft); }), discard: () => setDraft(clone(project.nativeDesign?.transport?.[id] || transportDefaults())), edit: () => {
            const e = document.getElementById('method-configuration-' + id)?.querySelector('details');
            if (e)
                e.open = true;
        } });
    const number = (key: keyof TransportDesign, label: string, min = 0) => <label className="field" key={key}>{label}<input aria-label={label + ' · ' + id} type="number" min={min} step="any" value={draft[key] as number} onChange={e => { setDraft({ ...draft, [key]: e.target.valueAsNumber }); setSaved(false); }}/></label>;
    return <details><summary>{t("Native transport options")}</summary><span className="pill amber">{t("Design request \u00B7 native execution unavailable")}</span><div className="two-fields">{number('timeStep', 'Time step · s', .000001)}{number('receiverRadius', 'Point receiver radius · m', .000001)}{number('extinctionExponent', 'Extinction exponent · 10⁻ⁿ')}{number('randomSeed', 'Random seed')}{number('displayParticles', 'Displayed particles per source')}</div><label className="field">{t("Particle method")}<select value={draft.mode} onChange={e => setDraft({ ...draft, mode: e.target.value as TransportDesign['mode'] })}><option value="energetic">{t("Energetic")}</option><option value="random">{t("Random")}</option></select></label><label className="field">{t("Surface receiver estimator")}<select value={draft.surfaceEstimator} onChange={e => setDraft({ ...draft, surfaceEstimator: e.target.value as TransportDesign['surfaceEstimator'] })}><option value="intensity">{t("Soundmap: intensity")}</option><option value="spl">{t("Soundmap: SPL")}</option></select></label>{([['transmission', 'Transmission'], ['atmosphericAbsorption', 'Atmospheric absorption'], ['fittings', 'Fitting-object diffusion'], ['perBand', 'Export surface receivers per band'], ['perSource', 'Export point echograms per source']] as const).map(([key, label]) => <label className="check-field" key={key}><input type="checkbox" checked={draft[key]} onChange={e => setDraft({ ...draft, [key]: e.target.checked })}/>{label}</label>)}<Button onClick={() => {
            try {
                doc.commit('Store native transport options', p => { p.nativeDesign ||= { schema: 1 }; (p.nativeDesign.transport ||= {})[id] = clone(draft); });
                setSaved(true);
                setError('');
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}>{t("Store native options")}</Button><Button onClick={() => { setDraft(clone(project.nativeDesign?.transport?.[id] || transportDefaults())); setError(''); setSaved(false); }}>{t("Discard native option changes")}</Button><p className="micro">{saved ? 'Stored with the project and future captured inputs.' : 'Defaults are shown for review; Store includes these options in captured project inputs.'} {t("The demo executor does not apply these options.")}</p>{error && <p role="alert">{error}</p>}</details>;
}
export function MeshingEditor({ project, onClose }: {
    project: Project;
    onClose: () => void;
}) {
    const [draft, setDraft] = useState<MeshDesign>(clone(project.nativeDesign?.mesh || meshDefaults())), [notice, setNotice] = useState(''), [error, setError] = useState('');
    return <div><span className="pill amber">{t("TetGen request \u00B7 native mesher unavailable")}</span><div className="two-fields">{([['maxVolume', 'Maximum tetrahedron volume · m³'], ['radiusEdge', 'Radius / edge ratio'], ['surfaceArea', 'Surface receiver area constraint · m²']] as const).map(([key, label]) => <label className="field" key={key}>{label}<input type="number" min={key === 'radiusEdge' ? 1 : .000001} step="any" aria-label={label} value={draft[key]} onChange={e => setDraft({ ...draft, [key]: e.target.valueAsNumber })}/></label>)}</div>{([['useMaxVolume', 'Apply volume constraint'], ['constrainReceivers', 'Constrain surface receivers'], ['preprocess', 'Correct scene before meshing'], ['testTopology', 'Test mesh topology']] as const).map(([key, label]) => <label className="check-field" key={key}><input type="checkbox" checked={draft[key]} onChange={e => setDraft({ ...draft, [key]: e.target.checked })}/>{label}</label>)}<label className="field">{t("Additional TetGen options")}<input aria-label="Additional TetGen options" value={draft.additional} onChange={e => setDraft({ ...draft, additional: e.target.value })}/></label><div className="modal-actions"><Button onClick={() => {
            try {
                doc.commit('Store meshing request', p => { p.nativeDesign ||= { schema: 1 }; p.nativeDesign.mesh = clone(draft); });
                setNotice('Meshing request stored. No mesh has been generated.');
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}>{t("Store meshing request")}</Button><Button onClick={() => setNotice('The native mesher is unavailable. No tetrahedron count, quality result or successful mesh is invented. Review geometry diagnostics or export the request.')}>{t("Prepare mesh")}</Button></div><div className="inline-note" role="status">{notice || 'No native mesh is available for topology, quality or element inspection.'}</div><details><summary>{t("Mesh failure and recovery")}</summary><p>{t("A native failure must retain the previous scene and meshing settings. Geometry diagnostics locate invalid/open boundaries. Retry starts a new preparation; it does not mark the mesh valid.")}</p></details>{error && <p role="alert">{error}</p>}<Button onClick={onClose}>{t("Close")}</Button></div>;
}
export function SignalRoutingEditor({ project, onClose }: {
    project: Project;
    onClose: () => void;
}) {
    const sources = project.entities.filter(e => e.kind === 'source'), [buses, setBuses] = useState<SignalBus[]>(clone(project.nativeDesign?.buses || [])), [processing, setProcessing] = useState<Record<string, DspStage[]>>(clone(project.nativeDesign?.processing || {})), [source, setSource] = useState(sources[0]?.id || ''), [error, setError] = useState('');
    const assigned = buses.flatMap(b => b.sourceIds), missing = assigned.filter(id => !sources.some(s => s.id === id));
    return <div><span className="pill amber">{t("Coherent / DSP design \u00B7 native evaluation unavailable")}</span>{buses.map((b, i) => <fieldset key={b.id}><legend>{t("Signal bus")} {i + 1}</legend><div className="two-fields"><label className="field">{t("Name")}<input aria-label={'Signal bus name ' + i} value={b.name} onChange={e => setBuses(buses.map((v, j) => j === i ? { ...v, name: e.target.value } : v))}/></label><label className="field">{t("Summation")}<select value={b.coherence} onChange={e => setBuses(buses.map((v, j) => j === i ? { ...v, coherence: e.target.value as SignalBus['coherence'] } : v))}><option value="coherent">{t("Coherent \u00B7 shared phase reference")}</option><option value="incoherent">{t("Independent energy")}</option></select></label></div><div className="face-set-list">{sources.map(s => <label key={s.id}><input type="checkbox" checked={b.sourceIds.includes(s.id)} onChange={e => setBuses(buses.map((v, j) => j === i ? { ...v, sourceIds: e.target.checked ? [...v.sourceIds, s.id] : v.sourceIds.filter(id => id !== s.id) } : v))}/>{s.name}</label>)}</div><label className="field">{t("Calibration / phase reference")}<input value={b.reference} onChange={e => setBuses(buses.map((v, j) => j === i ? { ...v, reference: e.target.value } : v))}/></label><Button onClick={() => setBuses(buses.filter(v => v.id !== b.id))}>{t("Remove bus")}</Button></fieldset>)}<Button onClick={() => setBuses([...buses, { id: uid('bus'), name: 'Signal ' + (buses.length + 1), coherence: 'coherent', sourceIds: [], reference: '' }])}>{t("Add signal bus")}</Button>{missing.length > 0 && <p className="inline-error">{t("Missing source references:")} {missing.join(', ')} {t(". Remove or reassign these memberships.")}</p>}{missing.length > 0 && <Button onClick={() => setBuses(buses.map(b => ({ ...b, sourceIds: b.sourceIds.filter(id => sources.some(s => s.id === id)) })))}>{t("Remove missing source memberships")}</Button>}<h3>{t("Additional processing chain")}</h3><label className="field">{t("Source")}<select aria-label="Processing source" value={source} onChange={e => setSource(e.target.value)}>{sources.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label><p className="micro">{t("Source trim, delay and manufacturer data remain in the Source editor. This is an additional ordered chain; it does not overwrite or silently bypass imported processing.")}</p>{Object.keys(processing).some(id => !sources.some(s => s.id === id)) && <div className="inline-note amber"><p>{t("Processing chains refer to missing sources. Preserve them in a saved project or reassign/remove them explicitly.")}</p><Button disabled={!source} onClick={() => { const missing = Object.entries(processing).filter(([id]) => !sources.some(s => s.id === id)), kept = Object.fromEntries(Object.entries(processing).filter(([id]) => sources.some(s => s.id === id))); setProcessing({ ...kept, [source]: [...(kept[source] || []), ...missing.flatMap(([, stages]) => stages)] }); }}>{t("Append missing chains to selected source")}</Button><Button onClick={() => setProcessing(Object.fromEntries(Object.entries(processing).filter(([id]) => sources.some(s => s.id === id))))}>{t("Remove missing chains")}</Button></div>}{(processing[source] || []).map((stage, i) => <div className="two-fields" key={i}><select aria-label={'DSP stage ' + i} value={stage.kind} onChange={e => setProcessing({ ...processing, [source]: processing[source].map((s, j) => j === i ? { ...s, kind: e.target.value as DspStage['kind'], value: e.target.value === 'polarity' ? 1 : ['highpass', 'lowpass'].includes(e.target.value) ? 1000 : 0 } : s) })}>{['gain', 'delay', 'polarity', 'highpass', 'lowpass'].map(k => <option key={k}>{k}</option>)}</select><label className="field">{stage.kind === 'gain' ? 'dB' : stage.kind === 'delay' ? 'ms' : ['highpass', 'lowpass'].includes(stage.kind) ? 'Hz' : 'Multiplier · ±1'}<input type="number" step="any" value={stage.value} onChange={e => setProcessing({ ...processing, [source]: processing[source].map((s, j) => j === i ? { ...s, value: e.target.valueAsNumber } : s) })}/></label><Button disabled={i === 0} onClick={() => { const stages = [...processing[source]]; [stages[i - 1], stages[i]] = [stages[i], stages[i - 1]]; setProcessing({ ...processing, [source]: stages }); }}>{t("Move stage up")}</Button><Button onClick={() => setProcessing({ ...processing, [source]: processing[source].filter((_, j) => j !== i) })}>{t("Remove stage")}</Button></div>)}<Button disabled={!source} onClick={() => setProcessing({ ...processing, [source]: [...(processing[source] || []), { kind: 'gain', value: 0 }] })}>{t("Add processing stage")}</Button><p className="micro">{t("No pressure response or array prediction is supplied by these controls. Source-line generation remains Create \u2192 Source line; commercial array decoding retains its native capability requirement.")}</p>{error && <p role="alert">{error}</p>}<div className="modal-actions"><Button onClick={onClose}>{t("Cancel")}</Button><Button className="primary" disabled={!!missing.length} onClick={() => {
            try {
                if (new Set(assigned).size !== assigned.length)
                    throw Error('A source can belong to one signal bus; resolve duplicate memberships.');
                doc.commit('Store signal routing and processing', p => { p.nativeDesign ||= { schema: 1 }; p.nativeDesign.buses = clone(buses); p.nativeDesign.processing = clone(processing); });
                onClose();
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}>{t("Apply")}</Button></div></div>;
}
export function PropagationEnvironment({ project }: {
    project: Project;
}) {
    const [draft, setDraft] = useState(clone(project.nativeDesign?.environment || { wind: [0, 0, 0] as [
            number,
            number,
            number
        ], temperatureGradient: 0, ground: 'Unspecified' })), [message, setMessage] = useState('');
    return <details><summary>{t("Advanced propagation request")}</summary><VectorFields label="Wind · m/s" value={draft.wind} onChange={wind => setDraft({ ...draft, wind })}/><label className="field">{t("Temperature gradient \u00B7 \u00B0C/m")}<input type="number" step="any" value={draft.temperatureGradient} onChange={e => setDraft({ ...draft, temperatureGradient: e.target.valueAsNumber })}/></label><label className="field">{t("Ground model reference")}<input value={draft.ground} onChange={e => setDraft({ ...draft, ground: e.target.value })}/></label><Button onClick={() => {
            try {
                doc.commit('Store advanced propagation request', p => { p.nativeDesign ||= { schema: 1 }; p.nativeDesign.environment = clone(draft); });
                setMessage('Stored for capability review. The current statistical room estimates and demo executor do not apply wind, gradients or ground propagation.');
            }
            catch (e) {
                setMessage((e as Error).message);
            }
        }}>{t("Store propagation request")}</Button>{message && <p role="status">{message}</p>}</details>;
}
export function NativeClassicalOptions({ project, id }: {
    project: Project;
    id: string;
}) {
    const defaults = { atmosphericAbsorption: true, perBand: true }, [draft, setDraft] = useState(clone(project.nativeDesign?.classical?.[id] || defaults)), [error, setError] = useState(''), dirty = JSON.stringify(draft) !== JSON.stringify(project.nativeDesign?.classical?.[id] || defaults);
    const apply = () => doc.commit('Store classical-theory options', p => { p.nativeDesign ||= { schema: 1 }; (p.nativeDesign.classical ||= {})[id] = clone(draft); });
    useDraftRegistration('native-transport-' + id, dirty, { label: 'Classical-theory options', apply, discard: () => setDraft(clone(project.nativeDesign?.classical?.[id] || defaults)), edit: () => { } });
    return <details><summary>{t("Native classical-theory options")}</summary><span className="pill amber">{t("Native execution unavailable")}</span><label className="check-field"><input type="checkbox" checked={draft.atmosphericAbsorption} onChange={e => setDraft({ ...draft, atmosphericAbsorption: e.target.checked })}/>{t("Atmospheric absorption")}</label><label className="check-field"><input type="checkbox" checked={draft.perBand} onChange={e => setDraft({ ...draft, perBand: e.target.checked })}/>{t("Export surface receivers per band")}</label><Button onClick={() => {
            try {
                apply();
                setError('');
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}>{t("Store classical options")}</Button><Button onClick={() => setDraft(clone(project.nativeDesign?.classical?.[id] || defaults))}>{t("Discard classical option changes")}</Button>{error && <p role="alert">{error}</p>}</details>;
}
