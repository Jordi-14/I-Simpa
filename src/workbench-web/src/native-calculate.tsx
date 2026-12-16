import {NativeCalculationActors} from './native-calculation-actors';
import { t } from './native-i18n';
import { NativeStoredProperties } from './native-stored-properties';
import { outputs as outputCatalogue } from './calculation-plan';
import React, { useEffect, useRef, useState } from 'react';
import { calculationActors, scopeProblems } from './native-calculation-scope';
import { NativeJobProgress } from './native-job-progress';
import type { ProjectSnapshot, MethodCapability, Scalar, CalculationScope, Job } from './native-contract.generated';
import { Button } from './components';
import { DockablePanel, usePanels } from './docking';
import { ContextHelp } from './context-help';
export const nativeCalculationSections = [['outputs', 'Outputs'], ['scope', 'Sources & receivers'], ['method', 'Method settings'], ['settings', 'Frequencies'], ['review', 'Review & run']] as const;
export type NativeCalculationSection = typeof nativeCalculationSections[number][0];
export const nativeSettingLabel: Record<string, string> = { nbparticules: 'Particles per source / band', duree_simulation: 'Response duration · s', pasdetemps: 'Time step · s', random_seed: 'Random seed', computation_method: 'SPPS calculation mode', trans_epsilon: 'Particle extinction · 10⁻ⁿ', rayon_recepteurp: 'Receiver radius · m', surf_receiv_method: 'Mapping quantity' };
const outputName = (id: string) => id === 'receiver_echograms' ? 'Energy echogram' : id === 'surface_levels' ? 'Total sound level' : id;
export function NativeCalculate({ project, cap, bands, onBands, settings, onSettings, outputs, onOutputs, onApply, onRun, onModel, busy, focus, onFocus, scope, onScope, scopeLoading, job, preparing, queued, onActivity,scopeOnly=false }: {
    scopeOnly?:boolean;
    project: ProjectSnapshot;
    cap?: MethodCapability;
    bands: string[];
    onBands: (bands: string[]) => void;
    settings: Record<string, Scalar>;
    onSettings: (settings: Record<string, Scalar>) => void;
    outputs: string[];
    onOutputs: (ids: string[]) => void;
    onApply: () => void;
    onRun: () => void;
    onModel: () => void;
    busy: boolean;
    focus: NativeCalculationSection;
    onFocus: (focus: NativeCalculationSection) => void;
    scope: CalculationScope;
    onScope: (scope: CalculationScope) => void;
    scopeLoading: boolean;
    job?: Job;
    preparing: boolean;
    queued: number;
    onActivity: () => void;
}) {
    const scrollRoot = useRef<HTMLDivElement>(null);
    useEffect(() => {
        const root = scrollRoot.current;
        if (!root)
            return;
        let frame = 0;
        const win = root.ownerDocument.defaultView!;
        const update = () => {
            frame = 0;
            const top = root.getBoundingClientRect().top + 12;
            let section: NativeCalculationSection = 'outputs';
            for (const [id] of nativeCalculationSections) {
                const e = root.querySelector<HTMLElement>('#calculate-' + id);
                if (e && e.getBoundingClientRect().top <= top)
                    section = id;
            }
            if (root.scrollTop + root.clientHeight >= root.scrollHeight - 2)
                section = 'review';
            onFocus(section);
        };
        const scroll = () => {
            if (!frame)
                frame = win.requestAnimationFrame(update);
        };
        root.querySelector<HTMLElement>('#calculate-' + focus)?.scrollIntoView({ block: 'start' });
        root.addEventListener('scroll', scroll);
        scroll();
        return () => { root.removeEventListener('scroll', scroll); win.cancelAnimationFrame(frame); };
    }, [project.context.documentId, onFocus]);
    const panels = usePanels(), entities = project.entities, active = (kind: string) => entities.filter(e => e.ref.kind === kind && e.properties.find(p => ['enable', 'enabled'].includes(p.spec.key))?.value !== false);
    const actors = calculationActors(project), selected = actors.filter(e => (e.ref.kind === 'source' ? scope.sourceIds : scope.receiverIds).includes(e.ref.entityId));
    const source = selected.filter(e => e.ref.kind === 'source'), point = selected.filter(e => e.ref.kind === 'point_receiver' && outputs.includes('receiver_echograms')), mapping = selected.filter(e => e.ref.kind === 'surface_receiver' && outputs.includes('surface_levels')), problems = scopeProblems(project, scope, outputs);
    const reveal = (section: NativeCalculationSection) => { onFocus(section); document.getElementById('calculate-' + section)?.scrollIntoView({ block: 'start' }); };
    const blocked = busy || scopeLoading || !bands.length || !outputs.length || cap?.availability !== 'available' || !!problems.length;
    const detailsOpen = panels.layout.calculation.open && panels.layout.calculation.mode === 'docked', referenceOpen = panels.layout['calculation-project'].open && panels.layout['calculation-project'].mode === 'docked';
    const settingsField = (spec: NonNullable<typeof cap>['settings'][number]) => <label className="field" key={spec.key}><span>{nativeSettingLabel[spec.key] || spec.label}</span>{spec.valueType === 'boolean' ? <input disabled={busy} aria-label={'Native setting ' + spec.key} type="checkbox" checked={!!settings[spec.key]} onChange={e => onSettings({ ...settings, [spec.key]: e.target.checked })}/> : spec.choices.length ? <select disabled={busy} aria-label={'Native setting ' + spec.key} value={String(settings[spec.key] ?? '')} onChange={e => onSettings({ ...settings, [spec.key]: e.target.value })}>{spec.choices.map(c => <option key={String(c)} value={String(c)}>{spec.key === 'computation_method' ? (c === '1' ? 'Energetic' : 'Random') : spec.key === 'surf_receiv_method' ? (c === '1' ? 'SPL' : 'Intensity') : String(c)}</option>)}</select> : <input aria-label={'Native setting ' + spec.key} type="number" value={String(settings[spec.key] ?? '')} step={['nbparticules', 'random_seed'].includes(spec.key) ? '1' : 'any'} min={spec.minimum ?? undefined} max={spec.maximum ?? undefined} disabled={busy || spec.key === 'trans_epsilon' && String(settings.computation_method) !== '1'} onChange={e => onSettings({ ...settings, [spec.key]: e.target.valueAsNumber })}/>}</label>;
    if(scopeOnly)return <NativeCalculationActors project={project}scope={scope}onScope={onScope}busy={busy||scopeLoading}coherent/>;
    return <main className="native-baseline-calculate" data-scope-only={scopeOnly} data-details-side={panels.layout.calculation.side || 'right'} style={{ gridTemplateColumns: (referenceOpen ? '240px ' : '') + (detailsOpen && panels.layout.calculation.side === 'left' ? '340px ' : '') + 'minmax(0,1fr)' + (detailsOpen && panels.layout.calculation.side !== 'left' ? ' 340px' : '') }}>
 <DockablePanel id="calculation-project" title="Project reference" className="panel"><div className="calculation-project-reference"><strong>{project.name}</strong>{[['Sources', active('source')], ['Point receivers', active('point_receiver')], ['Mapping surfaces', active('surface_receiver')]].map(([label, list]) => <details key={String(label)} open><summary>{String(label)}<span>{(list as typeof source).length}</span></summary>{(list as typeof source).map(e => <p key={e.ref.entityId}>{e.label}</p>)}</details>)}<Button onClick={onModel}>{t("Edit in Model")}</Button></div></DockablePanel>
 <div className="calculate-sheet">{(preparing || job) && <div className="native-calculation-live" aria-live="polite"><div><NativeJobProgress job={job} preparing={preparing}/>{queued > 0 && <small>{queued} {t("queued")}</small>}</div><Button onClick={onActivity}>{t("Calculations")}</Button></div>}<nav className="calculation-sections" aria-label="Calculation sections">{nativeCalculationSections.map(([id, label]) => <button key={id} aria-current={focus === id ? 'location' : undefined} onClick={() => reveal(id)}>{label}</button>)}</nav><div ref={scrollRoot} className="calculation-main">
 <section id="calculate-outputs" className="calculation-section" tabIndex={-1} onFocusCapture={() => onFocus('outputs')}><div className="section-heading"><h2>{t("Outputs")}</h2><ContextHelp label="Choosing native outputs"><p>{t("Choose the results to capture. Compatible outputs share one SPPS calculation.")}</p><p>{t("Room parameters are derived from point-receiver energy responses. Choose Coherent direct for calibrated direct SPL, phase and transfer functions. Surface decay maps are derived after SPPS.")}</p></ContextHelp></div>{[...new Set(outputCatalogue.map(o => o.family))].map(family => <div className="output-family" key={family}><h3>{family}</h3><div className="output-choices">{outputCatalogue.filter(o => o.family === family && (!settings.direct_calc || o.id !== 'direct')).map(output => {
                const binding = output.id === 'echogram' ? 'receiver_echograms' : output.id === 'total' ? 'surface_levels' : null, native = cap?.outputs.find(o => o.outputId === binding), available = !!binding && native?.availability === 'available', connected = !!native, selected = !!binding && outputs.includes(binding);
                return <div key={output.id} className={'output-choice ' + (selected ? 'selected' : '')}><label title={available ? output.detail : connected ? native?.reason || 'Review calculation inputs.' : 'This separate output is not connected to the native adapter yet. ' + output.detail}><input type="checkbox" aria-label={output.name} disabled={!available} checked={selected} onChange={() => {
                        if (binding)
                            onOutputs(selected ? outputs.filter(id => id !== binding) : [...outputs, binding]);
                    }}/><span><strong>{output.id === 'total' && settings.direct_calc ? 'Direct sound level' : output.name}</strong>{!available && <small className="output-availability planned">{connected ? 'Review inputs' : 'Not connected'}</small>}</span></label><div className="output-choice-meta"><ContextHelp label={'Details · ' + output.name}><p>{output.detail}</p>{!connected && <p>{t("This separate native output is not connected. Point-receiver EDT, T20/T30 and clarity are available through Energy echogram.")}</p>}</ContextHelp></div>{selected && <div className="output-approach"><label className="approach-select"><span className="approach-label">{t("Method")}</span><strong className="single-approach">{t("SPPS \u00B7 particle tracing")}</strong></label><div className="output-approach-actions"><button onClick={() => reveal('method')}>{t("Settings")}</button></div>{binding === 'receiver_echograms' && <p className="micro">{t("Point receivers \u00B7 includes EDT, T20/T30 and clarity")}</p>}</div>}</div>;
            })}</div></div>)}</section>
 <NativeCalculationActors project={project}scope={scope}onScope={onScope}busy={busy||scopeLoading}/ >
 <section id="calculate-method" className="calculation-section" tabIndex={-1} onFocusCapture={() => onFocus('method')}><h2>{t("Method settings")}</h2><article className="method-configuration"><header><h3>{t("SPPS \u00B7 particle tracing")}</h3></header><p className="method-used-by"><strong>{t("Used by")}</strong> {outputs.map(outputName).join(' · ') || 'Select an output'}</p><div className="two-fields">{cap?.settings.map(settingsField)}</div><NativeStoredProperties title="Stored method options" properties={project.entities.find(e => e.ref.entityId === cap?.methodEntity.entityId)?.properties.filter(p => !p.spec.key.startsWith('bands.') && !cap?.settings.some(s => s.key === p.spec.key)) || []}/><p className="micro">{String(settings.computation_method) === '1' ? 'Energetic: particles lose energy until their extinction threshold.' : 'Random: absorption removes particles; late responses may run out of samples.'}</p></article></section>
 <section id="calculate-settings" className="calculation-section" tabIndex={-1} onFocusCapture={() => onFocus('settings')}><h2>{t("Frequency bands")}</h2><div className="field"><span>{t("\u2153-octave bands \u00B7 Hz \u00B7 EN base-10 convention")}</span><div className="scope-actions"><button onClick={() => onBands(cap?.frequencies.kind === 'bands' ? cap.frequencies.axis.bands.map(b => b.id) : [])}>{t("All available bands")}</button><button onClick={() => onBands(cap?.frequencies.kind === 'bands' ? cap.frequencies.axis.bands.filter(b => [63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000].includes(b.nominalHz)).map(b => b.id) : [])}>{t('Octave centres')}</button><button onClick={() => onBands([])}>{t("Clear")}</button></div><div className="band-control setup-bands">{cap?.frequencies.kind === 'bands' && cap.frequencies.axis.bands.map(b => <button key={b.id} aria-label={'Native band ' + b.nominalHz} aria-pressed={bands.includes(b.id)} className={bands.includes(b.id) ? 'active' : ''} onClick={() => onBands(bands.includes(b.id) ? bands.filter(id => id !== b.id) : [...bands, b.id])}>{b.nominalHz >= 1000 ? b.nominalHz / 1000 + 'k' : b.nominalHz}</button>)}</div></div></section>
 <section id="calculate-review" className="calculation-section" tabIndex={-1} onFocusCapture={() => onFocus('review')}><h2>{t("Review & run")}</h2><div className="calculation-work-plan"><strong>{t("1 SPPS run \u00B7")} {outputs.length} {outputs.length === 1 ? 'output' : 'outputs'}</strong><div><span>{t("SPPS")}</span><small>{source.length} {source.length === 1 ? 'source' : 'sources'} · {point.length} {t("point")} {point.length === 1 ? 'receiver' : 'receivers'} · {mapping.length} {t("mapping")} {mapping.length === 1 ? 'surface' : 'surfaces'} · {bands.length} {t("bands")}</small></div></div>{cap?.availability !== 'available' && <p className="request-problem">{cap?.reason || 'The calculation method is unavailable.'}</p>}{problems.map(p => <p className="request-problem" key={p}>{p}</p>)}{!bands.length && <p className="request-problem">{t("Select at least one frequency band.")}</p>}{!outputs.length && <p className="request-problem">{t("Select at least one output.")}</p>}<div className="native-actions"><Button disabled={busy || scopeLoading || !bands.length} onClick={onApply}>{t("Apply settings")}</Button><Button icon="play" className="primary" disabled={blocked} onClick={onRun}>{preparing ? 'Preparing…' : job ? 'Queue selected outputs' : 'Run selected outputs'}</Button></div></section>
 </div></div>
 <DockablePanel id="calculation" title="Calculation details" className="panel"><div className="calculation-details"><section><h2>{t("Summary")}</h2><p>{outputs.length} {outputs.length === 1 ? 'output' : 'outputs'} {t("\u00B7 1 SPPS run")}</p><p>{source.length} {source.length === 1 ? 'source' : 'sources'} · {point.length} {t("point")} {point.length === 1 ? 'receiver' : 'receivers'} · {mapping.length} {t("mapping")} {mapping.length === 1 ? 'surface' : 'surfaces'}</p><p>{bands.length} {bands.length === 1 ? 'band' : 'bands'} · {String(settings.duree_simulation ?? '—')} {t("s response")}</p></section><section className="calculation-context"><h2>{nativeCalculationSections.find(([id]) => id === focus)?.[1]}</h2><p>{focus === 'outputs' ? 'Selected outputs share the same captured SPPS inputs. Point responses support decay and clarity analysis.' : focus === 'scope' ? 'Choose objects for this calculation. Model activation stays unchanged. Multiple selected sources contribute to one combined energy result.' : focus === 'method' ? 'These settings reach the native SPPS calculation and are saved with its captured inputs.' : focus === 'settings' ? 'Only supported bands can be selected. Results retain the bands that were calculated.' : 'The run captures the current project, generates a fresh mesh and checks requested output files.'}</p></section></div></DockablePanel>
 </main>;
}
