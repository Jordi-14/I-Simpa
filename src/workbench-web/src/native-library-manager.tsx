import { t } from './native-i18n';
import React, { useEffect, useRef, useState } from 'react';
import { Button } from './components';
import { THIRD_OCTAVE_BANDS, interpolateMissing, type Spectrum } from './bands';
import { useDraftRegistration } from './drafts';
import type { NativeClient, ProjectSnapshot } from './native-client';
import type { WorkspaceReport } from './native-contract.generated';
export function NativeLibraryManager({ client, project, onProject, editMaterial, onBusyChange }: {
    client: NativeClient;
    project: ProjectSnapshot;
    onProject: (p: ProjectSnapshot) => Promise<void>;
    editMaterial: (id: string) => void;
    onBusyChange?: (busy: boolean) => void;
}) {
    const current = useRef(project);
    current.current = project;
    const [metadataName,setMetadataName]=useState('density'),[metadataValue,setMetadataValue]=useState('');
    const [kind, setKind] = useState('material'), [catalog, setCatalog] = useState<WorkspaceReport | null>(null), [id, setId] = useState(''), [name, setName] = useState(''), [levels, setLevels] = useState<Spectrum>(THIRD_OCTAVE_BANDS.map(() => 0)), [selectedBands, setSelectedBands] = useState<number[]>([]), [targets, setTargets] = useState<string[]>([]), [file, setFile] = useState<File | null>(null), [format, setFormat] = useState('json'), [busy, setBusy] = useState(false), [error, setError] = useState(''), [dirty, setDirty] = useState(false), [keepPower, setKeepPower] = useState(true), [copyName, setCopyName] = useState(''), [replacement, setReplacement] = useState('');
    const generation = useRef(0), catalogGeneration = useRef(0);
    const [loading, setLoading] = useState(false), [loadedId, setLoadedId] = useState('');
    const row = catalog?.rows.find(r => r.id === id), application = row?.values[2] === 'Application';
    const load = async () => { const version = ++catalogGeneration.current; const r = await client.command<WorkspaceReport>('workspace.query', { area: 'libraries' }, current.current.context); if (version === catalogGeneration.current) setCatalog(r); return r; };
    useEffect(() => { generation.current++; catalogGeneration.current++; setId(''); setName(''); setDirty(false); setMetadataValue(''); setLoading(false); setLoadedId(''); return () => { generation.current++; catalogGeneration.current++; }; }, [project.context.documentId]);
    useEffect(() => { void load().catch(e => setError(String(e))); }, [project.context.documentId, project.context.revision]);
    const pick = async (next: string) => {
        if (dirty||metadataValue) {
            setError('Apply or discard the current library changes first.');
            return;
        }
        const version = ++generation.current;
        setError('');
        setId(next);
        setTargets([]);
        setLoadedId('');
        setLoading(false);
        setSelectedBands([]);
        const r = catalog?.rows.find(r => r.id === next);
        setName(r?.label || '');
        setCopyName((r?.label || 'Definition') + ' copy');
        if (r?.kind === 'spectrum') {
            setLoading(true);
            try {
                const data = await client.command<WorkspaceReport>('workspace.query', { area: 'libraries', id: next }, current.current.context);
                if (version !== generation.current)
                    return;
                setLoadedId(next);
                setLevels(THIRD_OCTAVE_BANDS.map(f => { const row = data.rows.find(r => r.values[0] === f); return typeof row?.values[1] === 'number' ? row.values[1] : null; }));
            }
            catch (e) {
                if (version === generation.current) setError(String(e));
            }
            finally { if (version === generation.current) setLoading(false); }
        }
    };
    const apply = async (action: string, args: Record<string, unknown>) => {
        if (loading || busy || (kind === 'spectrum' && id && loadedId !== id)) return false;
        generation.current++;
        setBusy(true);
        onBusyChange?.(true);
        setError('');
        try {
            const p = await client.command<ProjectSnapshot>('workspace.apply', { action, ...args }, current.current.context);
            current.current = p;
            await onProject(p);
            setDirty(false);setMetadataValue('');
            await load();
            return true;
        }
        catch (e) {
            setError((e as Error).message);
            return false;
        }
        finally {
            setBusy(false);
            onBusyChange?.(false);
        }
    };
    const spectrumText = () => JSON.stringify(Object.fromEntries(THIRD_OCTAVE_BANDS.flatMap((f, i) => levels[i] === null ? [] : [[f, levels[i]]])));
    const discard = () => { generation.current++; setLoading(false); setLoadedId(''); setDirty(false); setMetadataValue(''); setId(''); setName(''); };
    const save=()=>void(kind==='material'?metadataValue?apply('material-property',{ids:[id],name:metadataName,values:[Number(metadataValue)]}):apply('rename',{ids:[id],name}):apply('library-update',{ids:[id],name,text:spectrumText()}));
    useDraftRegistration('native-library-definition', dirty||!!metadataValue, { label: 'Reusable library definition', owner: 'native-tool-libraries', apply: save, discard, edit: () => { } });
    const changeKind = (next: string) => {
        if (dirty||metadataValue) {
            setError('Apply or discard the current library changes first.');
            return;
        }
        generation.current++;
        setLoading(false);
        setLoadedId('');
        setKind(next);
        setId('');
        setName('');
        setError('');
    };
    return <section className="native-library-manager" aria-label="Reusable project libraries">
  <div className="native-actions" role="tablist" aria-label="Library type">{[['material', 'Materials'], ['spectrum', 'Spectra'], ['directivity', 'Directivities']].map(([value, label]) => <Button key={value} role="tab" aria-selected={kind === value} className={kind === value ? 'active' : ''} disabled={busy} onClick={() => changeKind(value)}>{label}</Button>)}</div>
  {error && <p role="alert" className="native-inline-error">{error}</p>}
  {loading && <p role="status">Loading definition…</p>}
  <div className="two-fields"><label className="field">{t("Definition")}<select aria-label="Native library definition" value={id} disabled={busy} onChange={e => void pick(e.target.value)}><option value="">{t("Choose\u2026")}</option>{catalog?.rows.filter(r => r.kind === kind).map(r => <option key={r.id} value={r.id}>{r.label} · {String(r.values[2])} · {String(r.values[3])} {t("uses")}</option>)}</select></label><label className="field">{t("Name")}<input aria-label="Native library name" disabled={busy || loading || !!metadataValue || (kind === 'spectrum' && !!id && loadedId !== id)} value={name} onChange={e => {
            if (loading || busy) return;
            setName(e.target.value);
            if (id && !application)
                setDirty(true);
        }}/></label></div>
  <fieldset className="native-tool-fields" disabled={busy || loading || (kind === 'spectrum' && !!id && loadedId !== id)}>
  {kind === 'material' ? <div className="native-actions"><details><summary>Physical metadata</summary><p className="micro">Stored with the material. SPPS uses the spectral boundary coefficients; density and flow resistivity are not substituted for those coefficients.</p><label className="field">Field<select value={metadataName} disabled={dirty} onChange={e=>setMetadataName(e.target.value)}><option value="density">Density · kg/m³</option><option value="resistivity">Flow resistivity · Pa·s/m²</option></select></label><label className="field">Value<input aria-label="Material physical metadata" type="number" min="0" step="any" disabled={dirty||application||!id} value={metadataValue} onChange={e=>setMetadataValue(e.target.value)}/></label><Button disabled={!id||application||dirty||busy||!metadataValue||!Number.isFinite(Number(metadataValue))||Number(metadataValue)<=0} onClick={save}>Store material metadata</Button></details><label className="field">Copy name<input value={copyName} onChange={e=>setCopyName(e.target.value)}/></label><Button disabled={!id||!copyName.trim()||busy||dirty||!!metadataValue} onClick={()=>void apply('copy-material',{ids:[id],name:copyName})}>Copy material</Button><Button disabled={!id||application||!dirty||busy} onClick={()=>void apply('rename',{ids:[id],name})}>Rename material</Button><Button disabled={(!dirty&&!metadataValue)||busy} onClick={discard}>Discard</Button><Button disabled={!id||busy||dirty||!!metadataValue} onClick={async()=>{try{const r=await client.command<WorkspaceReport>('workspace.query',{area:'library-export',id},current.current.context);if(r.asset)await client.download(r.asset)}catch(e){setError(String(e))}}}>Export material</Button><Button disabled={!id||busy||dirty||!!metadataValue} onClick={() => editMaterial(id)}>{t("Edit material")}</Button><Button disabled={!name.trim()||busy||dirty||!!metadataValue} onClick={() => void apply('new-material', { name })}>{t("New material")}</Button><label className="field">{t("Replacement")}<select value={replacement} onChange={e => setReplacement(e.target.value)}><option value="">{t("Choose\u2026")}</option>{catalog?.rows.filter(r => r.kind === 'material' && r.id !== id).map(r => <option key={r.id} value={r.id}>{r.label}</option>)}</select></label><Button disabled={!id||!replacement||busy||dirty||!!metadataValue} onClick={() => void apply('replace-material', { ids: [id], name: replacement })}>{t("Replace all uses")}</Button><Button disabled={!id||application||Number(row?.values[3])>0||busy||dirty||!!metadataValue} onClick={() => void apply('remove', { ids: [id] })}>{t("Remove unused")}</Button></div> : <>
   <div className="native-actions"><Button disabled={busy || !name.trim() || kind !== 'spectrum' || dirty} onClick={() => void apply('library-create', { format: 'spectrum', name, text: JSON.stringify(Object.fromEntries(THIRD_OCTAVE_BANDS.map(f => [f, 0]))) })}>{t("New spectrum")}</Button><label className="field">{t("Copy name")}<input aria-label="Library copy name" value={copyName} onChange={e => setCopyName(e.target.value)}/></label><Button disabled={!id || !copyName.trim() || busy || dirty} onClick={() => void apply('library-copy', { ids: [id], name: copyName })}>{t("Copy to user library")}</Button><Button disabled={!id || application || !dirty || busy} onClick={save}>{t("Apply definition")}</Button><Button disabled={!dirty || busy} onClick={discard}>{t("Discard")}</Button><Button disabled={!id || application || Number(row?.values[3]) > 0 || busy || dirty} onClick={() => void apply('library-remove', { ids: [id] })}>{t("Remove unused")}</Button><Button disabled={!id || busy || dirty} onClick={async () => {
                try {
                    const r = await client.command<WorkspaceReport>('workspace.query', { area: 'library-export', id }, current.current.context);
                    if (r.asset)
                        await client.download(r.asset);
                }
                catch (e) {
                    setError(String(e));
                }
            }}>{t("Export definition")}</Button></div>
   {kind === 'spectrum' && id && <><div className="native-actions"><Button disabled={application || busy} onClick={() => { setLevels(interpolateMissing(levels, selectedBands.length ? selectedBands : undefined)); setDirty(true); }}>{t("Interpolate blanks")}</Button><span className="micro">{application ? 'Application reference · copy to edit' : 'Changes update assigned objects in one undo step.'}</span></div><div className="native-spectrum-scroll"><table className="data-table"><thead><tr><th></th><th>{t("Band \u00B7 Hz")}</th><th>{t("Level \u00B7 dB")}</th></tr></thead><tbody>{THIRD_OCTAVE_BANDS.map((f, i) => <tr key={f}><td><input aria-label={'Select spectrum band ' + f} type="checkbox" checked={selectedBands.includes(i)} onChange={e => setSelectedBands(old => e.target.checked ? [...old, i] : old.filter(v => v !== i))}/></td><td>{f}</td><td><input aria-label={'Reusable spectrum ' + f} type="number" step="any" min="-300" max="200" disabled={application || busy} value={levels[i] ?? ''} onChange={e => { if (loading || busy || loadedId !== id) return; setLevels(old => old.map((v, j) => j === i ? (e.target.value === '' ? null : e.target.valueAsNumber) : v)); setDirty(true); }}/></td></tr>)}</tbody></table></div></>}
   {id && <details><summary>{t("Assign to")} {kind === 'spectrum' ? 'sources or receiver noise' : 'sources'}</summary>{project.entities.filter(e => e.ref.kind === 'source' || kind === 'spectrum' && e.ref.kind === 'point_receiver').map(e => <label className="check" key={e.ref.entityId}><input type="checkbox" checked={targets.includes(e.ref.entityId)} onChange={v => setTargets(old => v.target.checked ? [...old, e.ref.entityId] : old.filter(id => id !== e.ref.entityId))}/>{e.label} · {e.ref.kind === 'point_receiver' ? 'Background noise' : 'Source'}</label>)}{kind === 'spectrum' && <label className="check"><input type="checkbox" checked={keepPower} onChange={e => setKeepPower(e.target.checked)}/>{t("Keep each object\u2019s global level and attenuation")}</label>}<Button disabled={!targets.length || busy || dirty} onClick={() => void apply(kind === 'spectrum' ? 'spectrum-assign' : 'directivity-assign', { ids: targets, name: id, enabled: keepPower })}>{t("Assign definition")}</Button></details>}
  </>}
  <details><summary>{t("Import")} {kind === 'material' ? 'material library' : kind === 'spectrum' ? 'spectrum CSV' : 'native XHN directivity'}</summary><label className="field">{t("File")}<input aria-label="Native library import file" type="file" accept={kind === 'material' ? '.json,.txt,.li8' : kind === 'spectrum' ? '.csv' : '.txt,.xhn'} onChange={e => setFile(e.target.files?.[0] || null)}/></label>{kind === 'material' && <label className="field">{t("Format")}<select value={format} onChange={e => setFormat(e.target.value)}><option value="json">{t("I-Simpa JSON")}</option><option value="catt">{t("CATT text")}</option><option value="odeon">{t("ODEON LI8")}</option></select></label>}<Button disabled={!file || busy || dirty} onClick={async () => {
            if (!file)
                return;
            setBusy(true);
            onBusyChange?.(true);
            try {
                const a = await client.upload(file);
                await apply('library-import', { assetId: a.assetId, format: kind === 'material' ? format : kind, name: name || file.name.replace(/\.[^.]+$/, '') });
            }
            catch (e) {
                setError(String(e));
            }
            finally {
                setBusy(false);
                onBusyChange?.(false);
            }
        }}>{t("Import to user library")}</Button></details>
 </fieldset></section>;
}
