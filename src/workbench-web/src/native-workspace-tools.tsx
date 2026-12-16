import { copyViewImage } from './native-image-clipboard';
import { useOwnedFormDraft } from './use-owned-form-draft';
import { parsePolygonHoles } from './native-editor-validation';
import { downloadConsole } from './native-console-export';
import {nativeGroupColor} from './native-surface-presentation';
import {NativeViewRecording} from './native-view-recording';
import * as THREE from 'three';
import {NativeSurfacePlayback} from './native-surface-playback';
import { t, useNativeLanguage, nativeLanguages } from './native-i18n';
import { NativeSelectionSets } from './native-selection-sets';
import { NativeTablePlot } from './native-table-plot';
import { NativeTextAsset } from './native-text-asset';
import { NativeAcousticSettings } from './native-acoustic-options';
import { NativeLibraryManager } from './native-library-manager';
import type { NativeDisplayOptions } from './native-scene';
import { completePlanarQuad } from './mapping';
import { NativeRecordedMotion } from './native-recorded-motion';
import { pendingDrafts,useDraftRegistration } from './drafts';
import type { SceneEngine } from './scene';
import { calculationScope } from './native-calculation-scope';
import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { NativeClient, ProjectSnapshot, MethodCapability, Job } from './native-client';
import type { WorkspaceReport, CalculationRequest } from './native-contract.generated';
import { LifecycleModal } from './lifecycle-ui';
import { NativeInputEditor } from './native-input-editor';
import { Button } from './components';
import { NativeScene } from './native-scene';
import { MappingGraphic,mapColour } from './native-mapping';
const titles: Record<string, string> = {'method-configurations':'Calculation configurations','region-tools':'Region tools', 'store-set': 'Selection sets', 'classical': 'Classical theory', 'geometry-tools': 'Geometry tools', 'update-geometry': 'Update geometry', 'geometry-import': 'Import geometry', groups: 'Groups', room: 'Room Properties', libraries: 'Library management', meshing: 'Meshing', extensions: 'Console & tools', 'result-catalog': 'Result catalog', 'chart-tools': 'Charts & time inspection', 'parameter-studies': 'Parameter studies', preferences: 'Preferences', 'fitting-zone': 'Create fitting zone', volume: 'Create acoustic volume', 'mapping-from-surfaces': 'Mappings from surfaces', transform: 'Numerical transform', 'geometry-protection': 'Surface protection', 'scene-binding': 'Scene bindings', 'receiver-properties': 'Receiver properties', 'named-views': 'Named views & interior inspection', 'mapping-properties': 'Edit receiving polygon' };
export function NativeWorkspaceTools({ tool, project, client, onProject, onClose, onSelect, scene, display, onDisplay, onBusyChange }: {
    tool: string;
    project: ProjectSnapshot;
    client: NativeClient;
    onProject: (p: ProjectSnapshot) => Promise<void>;
    onClose: () => void;
    onSelect: (ids: string[]) => void;
    scene: SceneEngine | null;
    display: NativeDisplayOptions;
    onDisplay: (patch: Partial<NativeDisplayOptions>) => void;
    onBusyChange?:(busy:boolean)=>void;
}) {
    const [writing,setWriting]=useState(false), [imageCopied, setImageCopied]=useState(false);
    const [originalGroup,setOriginalGroup]=useState('');
    const [groupColour,setGroupColour]=useState('#7c9fb8');
    const [language, setLanguage] = useNativeLanguage();
    const [editingCell,setEditingCell]=useState<{row:number;column:number;value:string}|null>(null),cellRef=useRef(editingCell);cellRef.current=editingCell;
    const requestVersion = useRef(0), previewVersion = useRef(0);
    const projectRef = useRef(project);
    projectRef.current = project;
    const [result, setResult] = useState<WorkspaceReport | null>(null), [busy, setBusy] = useState(false), [error, setError] = useState(''), [polygon, setPolygon] = useState<(number | null)[][]>(() => project.entities.find(e => e.ref.entityId === project.selection[0]?.entityId)?.mappingPolygonM || []), [name, setName] = useState(''), [text, setText] = useState(''), [file, setFile] = useState<File | null>(null), [upAxis, setUpAxis] = useState('z'), [importOrigin, setImportOrigin] = useState([0, 0, 0]), [reverseWinding, setReverseWinding] = useState(false), [bundleMember, setBundleMember] = useState(''), [units, setUnits] = useState('m'), [format, setFormat] = useState('ply'), [mode, setMode] = useState<string>(()=>tool==='groups'?project.entities.find(e=>e.ref.entityId===project.selection[0]?.entityId)?.ref.kind||'surface':'box'), [a, setA] = useState([0, 0, 0]), [b, setB] = useState([2, 2, 2]), [rotationAxis, setRotationAxis] = useState([0, 0, 1]), [holesText, setHolesText] = useState(() => JSON.stringify(project.entities.find(e => e.ref.entityId === project.selection[0]?.entityId)?.mappingHolesM || [])), [angle, setAngle] = useState(0), [picked, setPicked] = useState(''), [yColumn, setYColumn] = useState(1), [savedPlots, setSavedPlots] = useState<WorkspaceReport | null>(null), [restoredPlot, setRestoredPlot] = useState<Record<string, unknown> | null>(null), [showArchived, setShowArchived] = useState(false), [postStep, setPostStep] = useState(.005), [spaceId, setSpaceId] = useState(''), [spaceList, setSpaceList] = useState<WorkspaceReport | null>(null), [time, setTime] = useState<number | undefined>(), [parents, setParents] = useState<Record<string, string[]>>({}), [mergeMaterials, setMergeMaterials] = useState<Record<string, string>>({}), [sourceHash, setSourceHash] = useState(''), [geometryAsset, setGeometryAsset] = useState(''), [catalogId, setCatalogId] = useState(''), [imageHeight, setImageHeight] = useState(900), [imageFormat, setImageFormat] = useState<'png' | 'jpeg' | 'bmp'>('png'), [boundaries, setBoundaries] = useState<string[]>([]), [confirmOpen, setConfirmOpen] = useState(false), [closing, setClosing] = useState(false);
    const formDraft = useOwnedFormDraft('native-tool-' + tool, titles[tool] || tool,
        { originalGroup, groupColour, polygon, holesText, name, text, file, upAxis, importOrigin, reverseWinding, bundleMember, units, format, mode, a, b, rotationAxis, angle, picked, parents, mergeMaterials, boundaries, confirmOpen },
        value => { setOriginalGroup(value.originalGroup); setGroupColour(value.groupColour); setPolygon(value.polygon); setHolesText(value.holesText); setName(value.name); setText(value.text); setFile(value.file); setUpAxis(value.upAxis); setImportOrigin(value.importOrigin); setReverseWinding(value.reverseWinding); setBundleMember(value.bundleMember); setUnits(value.units); setFormat(value.format); setMode(value.mode); setA(value.a); setB(value.b); setRotationAxis(value.rotationAxis); setAngle(value.angle); setPicked(value.picked); setParents(value.parents); setMergeMaterials(value.mergeMaterials); setBoundaries(value.boundaries); setConfirmOpen(value.confirmOpen); },
        !['libraries', 'store-set', 'preferences', 'result-catalog', 'chart-tools', 'classical', 'room', 'meshing', 'method-configurations', 'region-tools'].includes(tool));
    useEffect(()=>{if(tool==='groups'){setOriginalGroup('');setName('')}},[tool,mode]);
    useEffect(()=>{onBusyChange?.(writing)},[writing,onBusyChange]);
    useEffect(()=>()=>{onBusyChange?.(false)},[onBusyChange]);
    const ids = project.selection.map(s => s.entityId), method = project.entities.find(e => e.ref.kind === 'method' && e.properties.some(p => p.spec.key === 'nbparticules')), sources = project.entities.filter(e => e.ref.kind === 'source'), entity = project.entities.find(e => e.ref.entityId === picked), material = project.entities.filter(e => e.ref.kind === 'material');
    const request = async (args: Record<string, unknown>) => {
        const generation = ++requestVersion.current;
        setBusy(true);
        setError('');
        try {
            const next = await client.command<WorkspaceReport>('workspace.query', args, projectRef.current.context);
            if (generation === requestVersion.current)
                setResult(next);
            if (next.asset && ['geometry-export', 'result-export'].includes(String(args.area)))
                await client.download(next.asset);
            return next;
        }
        catch (e) {
            setError((e as Error).message);
            return null;
        }
        finally {
            if (generation === requestVersion.current)
                setBusy(false);
        }
    };
    const apply = async (action: string, args: Record<string, unknown> = {}, close = false) => {
        setBusy(true);setWriting(true);
        setError('');
        try {
            const next = await client.command<ProjectSnapshot>('workspace.apply', { action, ids, ...args }, projectRef.current.context);
            projectRef.current = next;
            await onProject(next);
            if (action !== 'set-receiver-estimator' && (action !== 'store-record' || args.name !== 'tools')) formDraft.accept();
            if (close)
                onClose();
            return true;
        }
        catch (e) {
            setError((e as Error).message);
            return false;
        }
        finally {
            setBusy(false);setWriting(false);
        }
    };
    const commitCell=async()=>{const cell=cellRef.current;if(!cell)return;cellRef.current=null;const original=result?.rows[cell.row]?.values[cell.column],value=cell.value===''?null:typeof original==='number'?Number(cell.value):cell.value;if(typeof value==='number'&&!Number.isFinite(value)){setError('Use a finite numeric value');return}if(await apply('edit-table',{ids:[catalogId],text:JSON.stringify([{row:cell.row,column:cell.column,value}])})){setEditingCell(null);await request({area:'result',id:catalogId})}};
    useDraftRegistration('native-derived-table-cell',!!editingCell,{owner:'native-tool-'+tool,label:'derived table cell',apply:()=>void commitCell(),discard:()=>{cellRef.current=null;setEditingCell(null)},edit:()=>{document.querySelector<HTMLInputElement>('[aria-label="Derived table cell"]')?.focus()}});
    const load = () => request({ area: tool === 'named-views' ? 'records' : tool === 'room' ? 'room' : tool === 'result-catalog' || tool === 'chart-tools' ? 'catalog' : tool === 'libraries' ? 'libraries' : tool === 'geometry-tools' ? 'geometry' : tool === 'extensions' ? 'extensions' : tool === 'meshing' ? 'mesh' : tool === 'preferences' ? 'system' : 'records', ...(tool === 'named-views' ? { id: 'views' } : {}), ...(['groups', 'parameter-studies'].includes(tool) ? { id: tool === 'groups' ? 'groups' : 'parameter-studies' } : {}) });
    useEffect(() => {
        if(tool==='groups')setMode(project.entities.find(e=>e.ref.entityId===ids[0])?.ref.kind||'surface');
        setPicked(tool==='method-configurations'?(project.entities.find(e=>e.ref.kind==='method'&&ids.includes(e.ref.entityId))||project.entities.find(e=>e.ref.kind==='method'))?.ref.entityId||'':tool === 'region-tools'?(project.entities.find(e=>['fitting_zone','volume'].includes(e.ref.kind)&&ids.includes(e.ref.entityId))||project.entities.find(e=>['fitting_zone','volume'].includes(e.ref.kind)))?.ref.entityId||'':tool === 'receiver-properties' ? (project.entities.find(e => e.ref.kind === 'point_receiver' && ids.includes(e.ref.entityId)) || project.entities.find(e => e.ref.kind === 'point_receiver'))?.ref.entityId || '' : tool === 'scene-binding' ? (project.entities.find(e => e.ref.kind === 'surface_receiver' && !e.mappingPolygonM && ids.includes(e.ref.entityId)) || project.entities.find(e => e.ref.kind === 'surface_receiver' && !e.mappingPolygonM))?.ref.entityId || '' : tool === 'parameter-studies' ? sources[0]?.ref.entityId || '' : tool === 'libraries' ? material[0]?.ref.entityId || '' : ids[0] || '');
        if (!(tool === 'result-catalog' || tool === 'chart-tools') || !result || result.title === 'Result catalog')
            if (!['libraries', 'store-set', 'fitting-zone', 'volume', 'mapping-from-surfaces', 'transform', 'geometry-protection', 'update-geometry', 'geometry-import', 'scene-binding', 'receiver-properties'].includes(tool))
                void load();
    }, [tool, project.context.documentId, ...(['result-catalog', 'chart-tools', 'extensions', 'libraries', 'geometry-tools'].includes(tool) ? [project.context.revision] : [])]);
    useLayoutEffect(()=>{if(tool==='receiver-properties')setName(project.entities.find(e=>e.ref.entityId===picked)?.orientationTargetId||'')},[tool,picked,project.context.documentId]);
    const vectors = (label: string, value: number[], set: (v: number[]) => void) => <fieldset><legend>{label}</legend><div className="native-tool-vector">{value.map((v, i) => <label className="field" key={i}>{'XYZ'[i]} {t("\u00B7 m")}<input aria-label={label + ' ' + 'XYZ'[i]} type="number" step="any" value={v} onChange={e => set(value.map((x, j) => i === j ? e.target.valueAsNumber : x))}/></label>)}</div></fieldset>;
    const editEntity = (id: string) => { onSelect([id]); onClose(); };
    const invalidatePreview=()=>{previewVersion.current++;requestVersion.current++;setSourceHash('');setResult(null);setBusy(false)};
    useLayoutEffect(()=>{if(['geometry-import','update-geometry','geometry-tools'].includes(tool))invalidatePreview()},[tool,project.context.documentId,project.context.revision]);
    useEffect(()=>()=>{previewVersion.current++;requestVersion.current++},[]);
    const preview = async () => {
        if(!file)return;
        const version=++previewVersion.current;setBusy(true);setError('');setSourceHash('');
        try{
            const asset=await client.upload(file);
            if(version!==previewVersion.current)return;
            setGeometryAsset(asset.assetId);
            const r=await request({area:'geometry-preview',assetId:asset.assetId,format:file.name.split('.').at(-1),units,upAxis,originM:importOrigin,reverseWinding,name:bundleMember});
            if(version!==previewVersion.current)return;
            setSourceHash(r?.notices.find(s=>s.startsWith('Source SHA-256: '))?.split(': ')[1]||'');setParents({});
        }catch(e){if(version===previewVersion.current)setError((e as Error).message)}
        finally{if(version===previewVersion.current)setBusy(false)}
    };
    const table = result && <><h3>{result.title}</h3>{result.notices.map((s, i) => <p key={i} className="micro">{s}</p>)}{result.rows.some(r => r.kind === 'particle' || r.kind === 'vector') && <NativeRecordedMotion report={result}/>} {result.timeAxis&&result.timeAxis.count>1&&catalogId&&<NativeSurfacePlayback report={result} onFrame={(timeS,timeMode)=>request({area:'result',id:catalogId,timeS,timeMode})}/>} {result.geometry && <NativeToolMap client={client} result={result} project={project}/>}{result.columns.length===1&&result.columns[0]==='Text'&&result.asset?<NativeTextAsset client={client} report={result}/>:<div className={"native-tool-table" + (result.title === 'Result catalog' ? ' native-result-catalog-table' : '')}><table className="data-table"><thead><tr>{result.columns.map((c, i) => <th key={i}>{c}</th>)}</tr></thead><tbody>{result.rows.filter(r => result.title !== 'Result catalog' || showArchived || r.values[4] !== true).map(r => <tr key={r.id} onClick={() => {
                setPicked(r.id);
                if (result.title === 'Result catalog')
                    setCatalogId(r.id);
            }} className={picked === r.id ? 'selected' : ''}>{r.values.map((v, i) => <td key={i} onDoubleClick={()=>{if(result.editable&&!busy)setEditingCell({row:Number(r.id),column:i,value:v===null?'':String(v)})}}>{editingCell?.row===Number(r.id)&&editingCell.column===i?<input autoFocus aria-label="Derived table cell" value={editingCell.value} onChange={e=>setEditingCell(old=>old?{...old,value:e.target.value}:null)} onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();void commitCell()}if(e.key==='Escape'){cellRef.current=null;setEditingCell(null)}}}/>:v === null ? 'Unavailable' : String(v)}</td>)}</tr>)}</tbody></table></div>}</>;
    const plot = () => {
        if (!result)
            return null;
        const rows = result.rows.map((r, i) => ({ x: typeof r.values[0] === 'number' ? r.values[0] : i, y: r.values[yColumn] })).filter((r): r is {
            x: number;
            y: number;
        } => typeof r.y === 'number' && Number.isFinite(r.y));
        if (!rows.length)
            return null;
        const lo = rows.reduce((v, p) => Math.min(v, p.y), Infinity), hi = rows.reduce((v, p) => Math.max(v, p.y), -Infinity), xmin = rows[0].x, xmax = rows.at(-1)!.x;
        return <svg viewBox="0 0 900 280" role="img" aria-label="Selected native table curve"><path d="M50 20V240H870" fill="none" stroke="#9db2c2"/><path fill="none" stroke="#267db1" strokeWidth="1.5" d={rows.map((p, i) => (i ? 'L' : 'M') + (50 + (p.x - xmin) / (xmax - xmin || 1) * 820) + ',' + (235 - (p.y - lo) / (hi - lo || 1) * 205)).join(' ')}/><text x="55" y="18" fontSize="12">{result.columns[yColumn]} · {lo.toFixed(3)} … {hi.toFixed(3)}</text><text x="50" y="263" fontSize="12">{xmin}</text><text x="870" y="263" textAnchor="end" fontSize="12">{xmax}</text></svg>;
    };
    const queue = async () => {
        setBusy(true);
        try {
            const cases = project.study?.scenarios.filter(s => s.name.startsWith(name + ' ')) || [];
            if (!cases.length)
                throw Error('Create the variants before queuing them');
            let p = project;
            for (const c of cases) {
                p = await client.command<ProjectSnapshot>('scenario.activate', { scenarioId: c.id }, p.context);
                const cap = (await client.command<MethodCapability[]>('engine.list', {}, p.context))[0];
                if (cap?.availability !== 'available')
                    throw Error(cap?.reason || 'The case cannot calculate');
                const m = p.entities.find(e => e.ref.entityId === cap.methodEntity.entityId)!;
                const request: CalculationRequest = { requestId: crypto.randomUUID(), context: p.context, requestedBandIds: m.properties.filter(v => v.spec.key.startsWith('bands.') && v.value === true).map(v => 'band-' + v.spec.key.slice(6)), methods: [{ configurationId: 'native-spps', capabilityId: cap.capabilityId, capabilityVersion: cap.capabilityVersion, sourceIds: calculationScope(p).sourceIds, receiverIds: calculationScope(p).receiverIds, outputIds: cap.outputs.filter(o => o.availability === 'available').map(o => o.outputId), settings: cap.settings.map(s => ({ key: s.key, value: m.properties.find(v => v.spec.key === s.key)?.value ?? null })) }] };
                await client.command<Job>('job.submit', { request }, p.context);
            }
            p = await client.command<ProjectSnapshot>('scenario.activate', { scenarioId: project.context.scenarioId }, p.context);
            await onProject(p);
            onClose();
        }
        catch (e) {
            setError(String(e));
        }
        finally {
            setBusy(false);
        }
    };
    return <LifecycleModal title={t(titles[tool] || tool)} busy={writing} wide onClose={() => {
            if (writing)
                return;
            pendingDrafts().some(d => d.owner === 'native-tool-' + tool) ? setClosing(true) : onClose();
        }}><div className={"native-workspace-tools" + (['result-catalog', 'chart-tools'].includes(tool) ? ' native-catalog-tools' : '')} onChangeCapture={formDraft.touch}>{busy&&<p role="status">{writing?'Applying changes…':'Working…'}</p>}<fieldset className="native-tool-fields" disabled={writing}>{closing && <div className="inline-note"><p>{t("Keep editing, or discard the unapplied changes before closing.")}</p><Button onClick={() => setClosing(false)}>{t("Keep editing")}</Button><Button onClick={() => { pendingDrafts().filter(d => d.owner === 'native-tool-' + tool).forEach(d => d.discard()); onClose(); }}>{t("Discard and close")}</Button></div>}{error && <p role="alert" className="native-inline-error">{error}</p>}
 {['geometry-tools', 'geometry-import', 'update-geometry'].includes(tool) && <><div className="native-actions"><label className="field">{t("Geometry file")}<input aria-label="Native geometry tool file" type="file" accept=".dxf,.ply,.stl,.3ds,.poly,.mesh,.nff,.bin,.asc,.zip" onChange={e => { setFile(e.target.files?.[0] || null); invalidatePreview(); }}/></label><label className="field">{t("Units")}<select value={units} onChange={e => { setUnits(e.target.value); invalidatePreview(); }}>{['m', 'mm', 'cm', 'ft', 'in', 'from_file'].map(u => <option key={u}>{u}</option>)}</select></label><label className="field">{t("File up axis")}<select value={upAxis} onChange={e => { setUpAxis(e.target.value); invalidatePreview(); }}><option value="z">{t("Z up")}</option><option value="y">{t("Y up")}</option><option value="x">{t("X up")}</option></select></label><label className="field">{t("Primary ZIP member")}<input value={bundleMember} onChange={e => { setBundleMember(e.target.value); invalidatePreview(); }} placeholder="Automatic if one model"/></label><label className="check"><input type="checkbox" checked={reverseWinding} onChange={e => { setReverseWinding(e.target.checked); invalidatePreview(); }}/>{t("Reverse face winding")}</label>{vectors('Import origin offset', importOrigin, v => { setImportOrigin(v); invalidatePreview(); })}<Button disabled={busy || !file} onClick={() => void preview()}>{t("Preview")} {project.geometry ? 'revision' : 'import'}</Button></div>{result?.title === 'Geometry revision preview' && <div className="native-tool-matches">{result.rows.map(r => <label className="field" key={r.id}>{r.label} · {String(r.values[0])}<select multiple aria-label={'Parents for ' + r.id} value={parents[r.id] || JSON.parse(String(r.values[3] || '[]'))} onChange={e => setParents(p => ({ ...p, [r.id]: [...e.target.selectedOptions].map(o => o.value).filter(Boolean) }))}><option value="">{t("New surface \u00B7 explicit choice")}</option>{project.entities.filter(e => e.ref.kind === 'surface').map(e => <option key={e.ref.entityId} value={e.ref.entityId}>{e.label}</option>)}</select><span>{t("Merge / new material")}</span><select value={mergeMaterials[r.id] || ''} onChange={e => setMergeMaterials(p => ({ ...p, [r.id]: e.target.value }))}><option value="">{t("Preserve matched assignment")}</option>{material.map(m => <option key={m.ref.entityId} value={m.ref.entityId}>{m.label}</option>)}</select></label>)}</div>}<div className="native-actions"><Button className="primary" disabled={busy || !sourceHash} onClick={() => void apply(project.geometry ? 'geometry-update' : 'geometry-import', { assetId: geometryAsset, sourceSha256: sourceHash, units, upAxis, originM: importOrigin, reverseWinding, name: bundleMember, format: file?.name.split('.').at(-1), matches: Object.entries(parents).map(([index, previousIds]) => ({ index: Number(index), previousIds, ...(mergeMaterials[index] ? { materialId: mergeMaterials[index] } : {}) })) }, true)}>{t("Apply reviewed geometry")}</Button><label className="field">{t("Export format")}<select value={format} onChange={e => setFormat(e.target.value)}>{['ply', 'mat.ply', 'stl', 'poly', 'mesh', 'nff', 'bin', 'cbin','asc', 'json'].map(f => <option key={f}>{f}</option>)}</select></label><Button disabled={busy || !project.geometry} onClick={() => void request({ area: 'geometry-export', format, ids })}>{t("Export scene")}</Button></div><div className="native-actions"><Button disabled={busy || !ids.length} onClick={() => void apply('reverse-normals', {}, true)}>{t("Reverse selected normals")}</Button><Button disabled={busy || !ids.length} onClick={() => void apply('remove-duplicates', {}, true)}>{t("Remove duplicate triangles")}</Button></div></>}
 {tool === 'store-set' && <NativeSelectionSets client={client} project={project} onProject={onProject} onSelect={onSelect} onBusyChange={value => { setBusy(value); setWriting(value); }}/>}
 {tool==='method-configurations'&&<><label className="field">Configuration<select aria-label="Calculation configuration" value={picked} onChange={e=>setPicked(e.target.value)}><option value="">Choose…</option>{project.entities.filter(e=>e.ref.kind==='method').map(e=><option key={e.ref.entityId} value={e.ref.entityId}>{e.label}</option>)}</select></label><label className="field">Copy name<input value={name} onChange={e=>setName(e.target.value)}/></label><Button disabled={!picked||busy} onClick={()=>void apply('activate-method',{ids:[picked]},true)}>Use this configuration</Button><Button disabled={!picked||!name.trim()||busy} onClick={()=>void apply('duplicate-method',{ids:[picked],name},true)}>Duplicate configuration</Button>{entity?.ref.kind==='method'&&<NativeInputEditor draftOwner={'native-tool-' + tool} entity={entity} busy={busy} onClone={()=>{}} onApply={async changes=>{setBusy(true);setWriting(true);try{const p=await client.command<ProjectSnapshot>('entity.update',{entity:entity.ref,changes},projectRef.current.context);projectRef.current=p;await onProject(p)}catch(error){setError(String(error))}finally{setBusy(false);setWriting(false)}}}/>}</>}
 {tool==='region-tools'&&<><label className="field">Region<select aria-label="Region to manage" value={picked} onChange={e=>setPicked(e.target.value)}><option value="">Choose…</option>{project.entities.filter(e=>['fitting_zone','volume'].includes(e.ref.kind)).map(e=><option key={e.ref.entityId} value={e.ref.entityId}>{e.label} · {e.ref.kind}</option>)}</select></label><p className="micro">Detaching keeps the current closed shape independently of scene-face bindings. Conversion preserves the original definition and is one undoable operation. A volume marker does not close an open room.</p><div className="native-actions"><Button disabled={!picked||busy} onClick={()=>void apply('detach-region',{ids:[picked]},true)}>Detach region geometry</Button><Button disabled={!picked||busy} onClick={()=>void apply('region-to-fitting',{ids:[picked]},true)}>Convert to fitting zone</Button><Button disabled={!picked||busy} onClick={()=>void apply('region-to-volume',{ids:[picked]},true)}>Convert to acoustic volume</Button></div></>}
 {tool === 'groups' && <><label className="field">Existing group<select aria-label="Existing native group" value={originalGroup} onChange={e=>{setOriginalGroup(e.target.value);setName(e.target.value);setGroupColour(project.groupColors?.find(g=>g.path===e.target.value)?.color||nativeGroupColor(e.target.value))}}><option value="">Choose…</option>{[...new Set([...project.entities.filter(e=>e.ref.kind===(mode==='box'?'surface':mode)).map(e=>e.groupPath||''),...(project.treeGroups||[]).filter(g=>g.kind===(mode==='box'?'surface':mode)).map(g=>g.path)])].filter(Boolean).map(path=><option key={path}>{path}</option>)}</select></label><div className="native-actions"><Button disabled={busy||!originalGroup||!name.trim()||name===originalGroup} onClick={()=>void apply('rename-group',{name,text:originalGroup,format:mode==='box'?'surface':mode},true)}>Rename hierarchy</Button><Button disabled={busy||!originalGroup} onClick={()=>void apply('remove-group',{text:originalGroup,format:mode==='box'?'surface':mode},true)}>Remove empty group</Button></div><label className="field">Group colour<input aria-label="Group colour" type="color" value={groupColour} onChange={e=>setGroupColour(e.target.value)}/></label><Button disabled={busy||!name.trim()} onClick={()=>void apply('group-color',{name,format:groupColour},true)}>Apply group colour</Button><label className="field">{t("Group path")}<input aria-label="Native group name" value={name} onChange={e => setName(e.target.value)}/></label><label className="field">{t("Object type")}<select value={mode === 'box' ? 'surface' : mode} onChange={e => setMode(e.target.value)}>{['surface', 'source', 'point_receiver', 'surface_receiver', 'fitting_zone', 'volume'].map(k => <option key={k}>{k}</option>)}</select></label><div className="native-actions"><Button disabled={busy || !ids.length} onClick={() => void apply('set-group', { name }, true)}>{t("Move selection to group")}</Button><Button disabled={busy || !name.trim()} onClick={() => void apply('store-record', { name: 'groups', text: JSON.stringify([...(project.treeGroups || []).filter(g => g.path !== name || g.kind !== (mode === 'box' ? 'surface' : mode)), { path: name, kind: mode === 'box' ? 'surface' : mode }]) }, true)}>{t("Create empty group")}</Button><Button disabled={busy || !ids.length} onClick={() => void apply('set-group', { name: '' }, true)}>{t("Ungroup selection")}</Button></div></>}
 {['fitting-zone', 'volume'].includes(tool) && <><label className="field">{t("Name")}<input aria-label="Native region name" value={name} onChange={e => setName(e.target.value)}/></label>{tool === 'fitting-zone' && <label className="field">{t("Boundary")}<select value={mode} onChange={e => setMode(e.target.value)}><option value="box">{t("Cuboid")}</option><option value="scene">{t("Selected scene surfaces")}</option></select></label>}{tool === 'fitting-zone' && mode === 'box' ? <>{vectors('Minimum corner', a, setA)}{vectors('Maximum corner', b, setB)}</> : <><p>{ids.length} {t("selected boundary objects")}</p>{vectors('Inside point', a, setA)}</>}<Button className="primary" disabled={busy || !name.trim()} onClick={() => void apply(tool === 'volume' ? 'create-volume' : 'create-fitting', { name, kind: tool === 'volume' ? 'scene' : mode, pointsM: tool === 'fitting-zone' && mode === 'box' ? [a, b] : [a] }, true)}>{t("Create")} {tool === 'volume' ? 'volume' : 'fitting zone'}</Button></>}
 {tool === 'mapping-properties' && <><div className="native-actions"><label className="field">SPPS sampling<select aria-label="Receiving sampling estimator" disabled={busy} value={project.entities.find(e=>e.ref.entityId===ids[0])?.samplingEstimator||'legacy-cover-grid-clipped-v2'} onChange={e=>void apply('set-receiver-estimator',{name:e.target.value})}><option value="spps-polygon-area-v1">Polygon-aware · actual cell area</option><option value="legacy-cover-grid-clipped-v2">Legacy · covering grid</option></select></label><span className="micro">Changing sampling requires a new run. Captured results retain their estimator.</span></div><div className="native-actions"><Button onClick={() => { formDraft.touch(); setPolygon(p => p.length > 3 ? p.slice(0, -1) : p); }}>{t("Triangle")}</Button><Button onClick={() => { formDraft.touch(); setPolygon(p => p.length === 3 ? [...p, [null, null, null]] : p); }}>{t("Quadrilateral")}</Button></div><table className="data-table"><thead><tr><th>{t("Vertex")}</th><th>{t("X \u00B7 m")}</th><th>{t("Y \u00B7 m")}</th><th>{t("Z \u00B7 m")}</th></tr></thead><tbody>{polygon.map((p, i) => <tr key={i}><th>{i + 1}</th>{p.map((v, k) => <td key={k}><input type="number" step="any" aria-label={'Polygon ' + (i + 1) + ' ' + 'XYZ'[k]} value={v ?? ''} onChange={e => {
                        formDraft.touch();
                        const ps = polygon.map(r => [...r]);
                        ps[i][k] = e.target.value === '' ? null : e.target.valueAsNumber;
                        try {
                            setPolygon(completePlanarQuad(ps).values);
                        }
                        catch {
                            setPolygon(ps);
                        }
                    }}/></td>)}</tr>)}</tbody></table><label className="field">{t("Exclusion holes \u00B7 XYZ rings")}<textarea aria-label="Receiving polygon holes" rows={3} value={holesText} onChange={e => {formDraft.touch();setHolesText(e.target.value)}}/></label><Button disabled={busy || polygon.some(p => p.some(v => v === null || !Number.isFinite(v)))} onClick={() => { try { const holesM = parsePolygonHoles(holesText); void apply('set-mapping-polygon', { pointsM: polygon, holesM }, true); } catch (error) { setError((error as Error).message); } }}>{t("Apply polygon coordinates")}</Button></>}
 {tool === 'mapping-from-surfaces' && <><p>{ids.length} {t("selected boundary surfaces")}</p><label className="field">{t("Name")}<input value={name} onChange={e => setName(e.target.value)}/></label><Button disabled={busy || !ids.length || !name.trim()} onClick={() => void apply('create-scene-receiver', { name }, true)}>{t("Create scene receiver")}</Button></>}
 {tool === 'transform' && <>{vectors('Displacement / rotation centre', a, setA)}{vectors('Rotation axis direction', rotationAxis, setRotationAxis)}<label className="field">{t("Rotation angle \u00B7 \u00B0")}<input type="number" value={angle} onChange={e => setAngle(e.target.valueAsNumber)}/></label><Button disabled={busy || !ids.length} onClick={() => void apply('translate', { vectorM: a }, true)}>{t("Move selection")}</Button><Button disabled={busy || !ids.length} onClick={() => void apply('rotate', { vectorM: a, angleDeg: angle, axis: rotationAxis }, true)}>{t("Rotate selection")}</Button></>}
 {tool === 'geometry-protection' && <><p>{t("Room geometry is protected by default. Visibility and acoustic activation are independent.")}</p><Button disabled={!ids.length || busy} onClick={() => void apply('unlock-surfaces', { enabled: true }, true)}>{t("Allow geometry editing")}</Button><Button disabled={!ids.length || busy} onClick={() => void apply('unlock-surfaces', { enabled: false }, true)}>{t("Protect geometry")}</Button><hr /><label className="check"><input type="checkbox" checked={confirmOpen} onChange={e => setConfirmOpen(e.target.checked)}/>{t("I acknowledge an open volume; calculations require a closed enclosure")}</label><Button disabled={!ids.length || busy} onClick={() => void apply('disable-surfaces', { enabled: false, confirmOpen }, true)}>{t("Disable acoustic surfaces")}</Button><Button disabled={!ids.length || busy} onClick={() => void apply('disable-surfaces', { enabled: true }, true)}>{t("Enable acoustic surfaces")}</Button></>}
 {tool === 'room' && <><div className="native-actions"><Button onClick={async () => {
                try {
                    setSpaceList(await client.command<WorkspaceReport>('workspace.query', { area: 'spaces' }, projectRef.current.context));
                }
                catch (e) {
                    setError(String(e));
                }
            }}>{t("Inspect enclosed spaces")}</Button>{spaceList && <><label className="field">{t("Scope")}<select aria-label="Native room scope" value={spaceId} onChange={e => { setSpaceId(e.target.value); void request({ area: 'room', ...(e.target.value ? { id: e.target.value } : {}) }); }}><option value="">{t("Whole project")}</option>{spaceList.rows.map(r => <option key={r.id} value={r.id}>{r.label} · {Number(r.values[1]).toFixed(2)} {t("m\u00B3")}</option>)}</select></label><label className="field">{t("Space name")}<input value={name} onChange={e => setName(e.target.value)}/></label><Button disabled={!spaceId || !name.trim() || busy} onClick={async () => {
                    if (await apply('rename-space', { ids: [spaceId], name })) {
                        setSpaceList(await client.command<WorkspaceReport>('workspace.query', { area: 'spaces' }, projectRef.current.context));
                        void request({ area: 'room', id: spaceId });
                    }
                }}>{t("Rename space")}</Button></>}</div><Button disabled={busy} onClick={() => void request({area:"room",...(spaceId?{id:spaceId}:{}),recalculate:true})}>{t("Recalculate room estimates")}</Button><Button disabled={!project.entities.some(e => e.ref.kind === 'other' && e.properties.some(p => p.spec.key === 'temperature'))} onClick={() => {
                const e = project.entities.find(e => e.ref.kind === 'other' && e.properties.some(p => p.spec.key === 'temperature'));
                if (e)
                    editEntity(e.ref.entityId);
            }}>{t("Edit environment")}</Button>{plot()}</>}
 {tool === 'named-views' && <><label className="field">{t("View name")}<input value={name} onChange={e => setName(e.target.value)}/></label><Button disabled={!scene || !name.trim()} onClick={async () => {
                const r = await request({ area: 'records', id: 'views' });
                const old = r?.rows.flatMap(row => {
                    try {
                        const v = JSON.parse(String(row.values[0]));
                        return Array.isArray(v) ? v : [v];
                    }
                    catch {
                        return [];
                    }
                }) || [];
                await apply('store-record', { name: 'views', text: JSON.stringify([...old, { name, pose: scene?.savedViewState() }]) });
                void request({ area: 'records', id: 'views' });
            }}>{t("Save current view")}</Button><Button disabled={!scene || !picked || !result} onClick={() => {
                const row = result?.rows.find(r => r.id === picked);
                if (row) {
                    const v = JSON.parse(String(row.values[0]));
                    scene?.restoreViewState(v.pose);
                }
            }}>{t("Restore selected view")}</Button>{vectors('Eye position', a, setA)}{vectors('Look direction', b, setB)}<Button onClick={() => {
                try {
                    scene?.lookFrom(a as [
                        number,
                        number,
                        number
                    ], b as [
                        number,
                        number,
                        number
                    ]);
                }
                catch (e) {
                    setError(String(e));
                }
            }}>{t("Inspect from inside")}</Button><label className="field">{t("Image width \u00B7 px")}<input type="number" value={angle || 1600} onChange={e => setAngle(e.target.valueAsNumber)}/></label><label className="field">{t("Image height \u00B7 px")}<input type="number" min="100" max="8192" value={imageHeight} onChange={e => setImageHeight(e.target.valueAsNumber)}/></label><label className="field">{t("Image format")}<select value={imageFormat} onChange={e => setImageFormat(e.target.value as 'png' | 'jpeg' | 'bmp')}><option value="png">{t("png")}</option><option value="jpeg">{t("jpeg")}</option><option value="bmp">{t("bmp")}</option></select></label><Button onClick={() => {
                if (scene) {
                    const link = document.createElement('a');
                    link.href = scene.exportViewImage(angle || 1600, imageFormat, imageHeight);
                    link.download = 'isimpa-view.' + imageFormat;
                    link.click();
                }
            }}>{t("Export view image")}</Button><Button aria-label="Copy image" disabled={!scene || busy} onClick={async () => {
                if (!scene) return;
                setError('');setImageCopied(false);
                try { await copyViewImage(scene, angle || 1600, imageHeight); setImageCopied(true); setTimeout(() => setImageCopied(false), 2000); }
                catch (error) { setError((error as Error).message); }
            }}>{t(imageCopied ? "Copied" : "Copy image")}</Button></>}
 {tool === 'classical' && <>{project.entities.filter(e=>e.ref.kind==='method'&&!e.properties.some(p=>p.spec.key==='nbparticules')&&e.properties.some(p=>p.spec.key==='abs_atmo_calc')).map(e=><NativeInputEditor key={e.ref.entityId} entity={{...e,properties:e.properties.filter(p=>['abs_atmo_calc','output_recs_byfreq','maxvol','minratio','constraintrecepteurss','isareaconstraint','ismaxvol','appendparams','userdefineparams'].includes(p.spec.key))}} draftOwner="native-tool-classical" busy={busy} onClone={()=>{}} onApply={async changes=>{setBusy(true);setWriting(true);try{const p=await client.command<ProjectSnapshot>('entity.update',{entity:e.ref,changes},projectRef.current.context);projectRef.current=p;await onProject(p)}catch(error){setError(String(error))}finally{setBusy(false);setWriting(false)}}}/>)}<Button disabled={busy} onClick={()=>void apply('ensure-classical')}>Load classical settings</Button><p>{t("Run the compiled classical-theory engine with the selected bands, current acoustic inputs and a fresh mesh. Inspect its original tables and direct/Sabine/Eyring maps in Result catalog.")}</p><Button disabled={busy} onClick={async () => {
                setBusy(true);
                try {
                    await client.command<Job>('workspace.run', { method: 'ctr' }, project.context);
                    const p = await client.command<ProjectSnapshot>('project.get', {}, project.context);
                    await onProject(p);
                    onClose();
                }
                catch (e) {
                    setError(String(e));
                }
                finally {
                    setBusy(false);
                }
            }}>{t("Run classical theory")}</Button></>}
 {tool==='meshing'&&<div className="native-actions"><Button disabled={busy} onClick={async()=>{if(await apply('prepare-mesh'))void load()}}>Generate mesh only</Button><Button disabled={busy} onClick={()=>void request({area:'mesh-log'})}>Open meshing log</Button><Button disabled={busy} onClick={async()=>{const r=await request({area:"mesh"});if(r?.asset)await client.download(r.asset)}}>Export mesh details</Button><p className="micro">Exports current geometry and fitting regions, runs TetGen, and retains the actual mesh without starting SPPS.</p></div>}
 {tool === 'meshing' && method && <NativeInputEditor draftOwner={'native-tool-' + tool} entity={{ ...method, properties: method.properties.filter(p => ['maxvol', 'minratio', 'constraintrecepteurss', 'isareaconstraint', 'ismaxvol', 'preprocess', 'debugmode', 'appendparams', 'userdefineparams'].includes(p.spec.key)) }} busy={busy} onApply={async (changes) => {
                setBusy(true);setWriting(true);
                try {
                    await onProject(await client.command<ProjectSnapshot>('entity.update', { entity: method.ref, changes }, project.context));
                    onClose();
                }
                catch (e) {
                    setError(String(e));
                }
                finally {
                    setBusy(false);setWriting(false);
                }
            }} onClone={() => { }}/>}
 {tool === 'libraries' && <NativeLibraryManager client={client} project={project} onProject={onProject} editMaterial={editEntity} onBusyChange={value => { setBusy(value); setWriting(value); }}/>}
 {['result-catalog', 'chart-tools'].includes(tool) && <><div className="native-actions"><label className="check"><input type="checkbox" checked={showArchived} onChange={e => setShowArchived(e.target.checked)}/>{t("Show archived entries")}</label><Button disabled={busy} onClick={async () => {
                try {
                    setSavedPlots(await client.command<WorkspaceReport>('workspace.query', { area: 'records', id: 'plots' }, projectRef.current.context));
                }
                catch (e) {
                    setError(String(e));
                }
            }}>{t("Saved plots")}</Button>{savedPlots && <label className="field">{t("Plot")}<select aria-label="Saved native plot" defaultValue="" onChange={async (e) => {
                    try {
                        const row = savedPlots.rows.find(r => r.id === e.target.value);
                        if (!row)
                            return;
                        const v = JSON.parse(String(row.values[0]));
                        const r = await request({ area: 'result', id: v.catalogId });
                        if (r?.asset?.sha256 !== v.sourceSha256)
                            throw Error('The saved plot source has changed or is unavailable.');
                        setCatalogId(v.catalogId);
                        setRestoredPlot(v);
                    }
                    catch (e) {
                        setError(String(e));
                    }
                }}><option value="">{t("Choose\u2026")}</option>{savedPlots.rows.map(r => { const v = JSON.parse(String(r.values[0])); return <option key={r.id} value={r.id}>{v.name}</option>; })}</select></label>}<Button disabled={busy} onClick={() => void load()}>{t("Refresh catalog")}</Button><Button disabled={busy || !catalogId} onClick={() => void request({ area: 'result', id: catalogId, timeS: time })}>{t("Open retained result")}</Button><Button disabled={busy||!catalogId} onClick={()=>void request({area:'result-export',id:catalogId,format:'original'})}>Download original bytes</Button><Button disabled={busy || !catalogId} onClick={() => void request({ area: 'result-export', id: catalogId })}>{t("Export values / original")}</Button><label className="field">{t("Cumulative through \u00B7 s")}<input type="number" min="0" step=".01" value={time ?? ''} onChange={e => setTime(e.target.value === '' ? undefined : e.target.valueAsNumber)}/></label>{result?.asset && <Button onClick={() => void client.download(result.asset!)}>{t("Download original")}</Button>}</div><label className="field">{t("Retained result name")}<input aria-label="Native catalog name" value={name} onChange={e => setName(e.target.value)}/></label><div className="native-actions"><Button disabled={!catalogId||!name.trim()||busy} onClick={()=>void apply('copy-table',{ids:[catalogId],name}).then(()=>load())}>Create editable table copy</Button><Button disabled={!catalogId || !name.trim() || busy} onClick={() => void apply('catalog-update', { ids: [catalogId], name }).then(() => load())}>{t("Rename catalog entry")}</Button><Button disabled={!catalogId || busy} onClick={() => void apply('catalog-update', { ids: [catalogId], enabled: false }).then(() => load())}>{t("Archive entry")}</Button><Button disabled={!catalogId || busy} onClick={() => void apply('catalog-update', { ids: [catalogId], enabled: true }).then(() => load())}>{t("Restore entry")}</Button></div>{result && result.title !== 'Result catalog' && <><NativeTablePlot report={result} definition={restoredPlot} onSave={async (definition) => {
                    setBusy(true);
                    try {
                        const r = await client.command<WorkspaceReport>('workspace.query', { area: 'records', id: 'plots' }, projectRef.current.context);
                        const old = r?.rows.flatMap(row => {
                            try {
                                const v = JSON.parse(String(row.values[0]));
                                return Array.isArray(v) ? v : [v];
                            }
                            catch {
                                return [];
                            }
                        }) || [];
                        await apply('store-record', { name: 'plots', text: JSON.stringify([...old, { ...definition, catalogId }]) });
                    }
                    finally {
                        setBusy(false);
                    }
                }}/><Button onClick={() => void navigator.clipboard.writeText([result.columns.join('\t'), ...result.rows.map(r => r.values.join('\t'))].join('\n')).catch(e => setError(String(e)))}>{t("Copy values")}</Button></>}</>}
 {tool === 'parameter-studies' && <><label className="field">{t("Study name")}<input value={name} onChange={e => setName(e.target.value)}/></label><label className="field">{t("Source")}<select value={picked} onChange={e => setPicked(e.target.value)}>{sources.map(s => <option key={s.ref.entityId} value={s.ref.entityId}>{s.label}</option>)}</select></label><label className="field">{t("Parameter")}<select value={mode} onChange={e => setMode(e.target.value)}><option value="box">{t("Global sound power Lw \u00B7 dB")}</option><option value="delay">{t("Emission delay \u00B7 s")}</option></select></label><label className="field">{t("Distinct values \u00B7 comma separated")}<input value={text} onChange={e => setText(e.target.value)}/></label><Button disabled={busy || !name.trim() || !picked} onClick={() => void apply('parameter-variants', { name, ids: [picked], text: mode, values: text.split(/[,;\s]+/).filter(Boolean).map(Number) })}>{t("Create independent variants")}</Button><Button disabled={busy || !name.trim()} onClick={() => void queue()}>{t("Queue matching variants")}</Button></>}
 {tool === 'scene-binding' && <><label className="field">{t("Scene receiver")}<select value={picked} onChange={e => setPicked(e.target.value)}><option value="">{t("Select\u2026")}</option>{project.entities.filter(e=>(e.ref.kind==='surface_receiver'&&!e.mappingPolygonM)||(['fitting_zone','volume'].includes(e.ref.kind)&&!e.properties.some(p=>p.spec.key==='ba.x'))).map(e => <option key={e.ref.entityId} value={e.ref.entityId}>{e.label}</option>)}</select></label><div className="native-tool-table">{project.entities.filter(e => e.ref.kind === 'surface').map(e => <label className="check" key={e.ref.entityId}><input type="checkbox" checked={boundaries.includes(e.ref.entityId)} onChange={v => setBoundaries(b => v.target.checked ? [...b, e.ref.entityId] : b.filter(id => id !== e.ref.entityId))}/>{e.label}</label>)}</div><Button disabled={!picked || !boundaries.length || busy} onClick={() => void apply('bind-receiver', { ids: [picked, ...boundaries] }, true)}>{t("Apply scene binding")}</Button></>}
 {tool === 'receiver-properties' && <><label className="field">{t("Receiver")}<select value={picked} onChange={e => setPicked(e.target.value)}>{project.entities.filter(e => e.ref.kind === 'point_receiver').map(e => <option key={e.ref.entityId} value={e.ref.entityId}>{e.label}</option>)}</select></label><Button disabled={!picked} onClick={() => editEntity(picked)}>{t("Edit receiver")}</Button><label className="field">{t("Linked source orientation")}<select value={name} onChange={e => setName(e.target.value)}><option value="">{t("No linked target")}</option>{name&&!sources.some(s=>s.ref.entityId===name)&&<option value={name} disabled>Missing source · {name}</option>}{sources.map(s => <option key={s.ref.entityId} value={s.ref.entityId}>{s.label}</option>)}</select></label><Button disabled={!picked || busy} onClick={() => void apply('repair-target', { ids: [picked], name }, true)}>{t("Apply orientation link")}</Button></>}
 {tool === 'extensions' && <><label className="field">Tool name<input value={name} onChange={e=>setName(e.target.value)}/></label><label className="field">Application API / event<select value={mode==='box'?'manual':mode} onChange={e=>setMode(e.target.value)}><option value="manual">Manual · validated model commands</option><option value="before_run">Before calculation · read-only</option><option value="after_run">After calculation · read-only</option></select></label><label className="check"><input type="checkbox" checked={confirmOpen} onChange={e=>setConfirmOpen(e.target.checked)}/>Trust this hook in the current service session</label><Button disabled={busy||!name.trim()||!text.trim()} onClick={async()=>{if(await apply('register-tool',{name,text,format:mode==='box'?'manual':mode,enabled:confirmOpen})){setText('');void load()}}}>Register application tool</Button>{project.userTools?.map(tool=><div className="native-actions" key={tool.id}><span>{tool.name} · {tool.hook} · {tool.trusted?'trusted this session':'not trusted for automatic execution'}</span>{tool.hook==='manual'?<Button disabled={busy} onClick={()=>void apply('execute-tool',{ids:[tool.id]}).then(()=>load())}>Run registered tool</Button>:<Button disabled={busy} onClick={()=>void apply('trust-tool',{ids:[tool.id],enabled:!tool.trusted})}>{tool.trusted?'Disable hook':'Trust hook this session'}</Button>}</div>)}<label className="field">{t("Python utility")}<textarea aria-label="Native Python utility" disabled={busy} rows={12} value={text} placeholder="print(project['name'])\n# set_property(entity_id, property_key, value) stages validated model edits." onChange={e => setText(e.target.value)}/></label><p className="micro">{t("Utilities run in a separate Python process. Use project for the snapshot and set_property(id, key, value) for validated, undoable edits. Legacy GUI-toolkit plugins need a migration adapter.")}</p><Button disabled={busy || !text.trim()} onClick={async () => {
                if (await apply('run-tool', { text, name: name || 'Python utility' }))
                    void load();
            }}>{t("Run utility")}</Button><Button disabled={busy} onClick={() => void apply('store-record', { name: 'tools', text: '[]' }).then(() => load())}>{t("Clear console")}</Button><Button disabled={busy || !result} onClick={() => { if (result) downloadConsole(result, projectRef.current); }}>{t("Export console")}</Button></>}
 {tool === 'preferences' && <><div className="two-fields"><label className="field">3D label size<input aria-label="3D label size" type="range" min=".5" max="2" step=".1" value={display.labelScale||1} onChange={e=>onDisplay({labelScale:e.target.valueAsNumber})}/></label><label className="field">3D label font<select value={display.labelFont||'system-ui'} onChange={e=>onDisplay({labelFont:e.target.value as 'system-ui'|'serif'|'monospace'})}><option value="system-ui">System</option><option value="serif">Serif</option><option value="monospace">Monospace</option></select></label></div><label className="field">{t('Language')}<select aria-label="Application language" value={language} onChange={e => setLanguage(e.target.value)}>{Object.entries(nativeLanguages).map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select></label><p className="micro">{t("View defaults are saved for this browser. Current object visibility and selections remain separate.")}</p><div className="two-fields"><label className="field">{t("Visual style")}<select value={display.style} onChange={e => onDisplay({ style: e.target.value as NativeDisplayOptions['style'] })}>{['xray', 'solid', 'wire'].map(v => <option key={v}>{v}</option>)}</select></label><label className="field">{t("Color by")}<select value={display.colorBy} onChange={e => onDisplay({ colorBy: e.target.value as NativeDisplayOptions['colorBy'] })}><option value="material">{t("material")}</option><option value="group">{t("group")}</option></select></label><label className="field">{t("Face display")}<select value={display.faceSide || 'both'} onChange={e => onDisplay({ faceSide: e.target.value as NativeDisplayOptions['faceSide'] })}>{['both', 'front', 'back', 'none'].map(v => <option key={v}>{v}</option>)}</select></label><label className="field">{t("Surface lines")}<select value={display.lines || 'contour'} onChange={e => onDisplay({ lines: e.target.value as NativeDisplayOptions['lines'] })}>{['contour', 'all', 'none'].map(v => <option key={v}>{v}</option>)}</select></label></div>{(['grid', 'gridXZ', 'gridYZ', 'showNormals', 'showAim', 'snap'] as const).map(key => <label className="check" key={key}><input type="checkbox" checked={!!display[key]} onChange={e => onDisplay({ [key]: e.target.checked })}/>{{ grid: 'XY grid', gridXZ: 'XZ grid', gridYZ: 'YZ grid', showNormals: 'Selected face normals', showAim: 'Source aiming guides', snap: 'Snap pointer placement' }[key]}</label>)}<p className="micro">{t("OS data-folder selection and installed-window settings remain part of desktop integration.")}</p></>}
 {['result-catalog', 'chart-tools'].includes(tool) && catalogId && <><label className="field">{t("Captured point time step \u00B7 s")}<input aria-label="Postprocess time step" type="number" min=".000001" step="any" value={postStep} onChange={e => setPostStep(e.target.valueAsNumber)}/></label><NativeAcousticSettings busy={busy} onApply={options => void request({ area: 'postprocess', id: catalogId, text: JSON.stringify({ ...options, timeStepS: postStep }) })}/></>}{!['libraries', 'store-set'].includes(tool) && table}{busy && <p role="status">{t("Working\u2026")}</p>}<div className="modal-actions"><Button disabled={busy} onClick={() => pendingDrafts().some(d => d.owner === 'native-tool-' + tool) ? setClosing(true) : onClose()}>{t("Close")}</Button></div></fieldset></div></LifecycleModal>;
}
function NativeToolMap({ client, result, project }: {
    client: NativeClient;
    result: WorkspaceReport;
    project: ProjectSnapshot;
}) {
    const [view, setView] = useState<'plan' | '3d'>(result.title==='Captured mesh'?'3d':'plan');
    const [data, setData] = useState<{
        positions: number[];
        triangles: number[];
    } | null>(null);
    useEffect(() => {
        let stopped = false;
        const g = result.geometry;
        if (g)
            Promise.all([client.buffer(g.positions), client.buffer(g.triangles)]).then(([p, t]) => {
                if (!stopped)
                    setData({ positions: Array.from(new Float64Array(p)), triangles: Array.from(new Uint32Array(t)) });
            });
        return () => { stopped = true; };
    }, [result.geometry?.geometryHash]);
    const values = ['Geometry revision preview','Captured mesh'].includes(result.title) ? Array(data ? data.triangles.length / 3 : 0).fill(0) : result.rows.map(r => typeof r.values[1] === 'number' ? r.values[1] : null), valid = values.filter((v): v is number => v !== null);
    const minimum=valid.length?valid.reduce((a,b)=>Math.min(a,b),Infinity):0,maximum=valid.length?valid.reduce((a,b)=>Math.max(a,b),-Infinity):1,colours=data?new Array(data.positions.length).fill(.8):[];
    if(data)data.triangles.forEach((v,i)=>{const c=new THREE.Color(mapColour(values[Math.floor(i/3)]??null,minimum,maximum));colours[v*3]=c.r;colours[v*3+1]=c.g;colours[v*3+2]=c.b});
    return data ? <><div className="native-actions"><Button onClick={() => setView('plan')}>{t("Plan / XY")}</Button><Button onClick={() => setView('3d')}>{t("3D view")}</Button>{view==='3d'&&<NativeViewRecording canvas={()=>document.querySelector('[aria-label="'+(titles['chart-tools'])+'"] canvas')||document.querySelector('.native-workspace-tools canvas')} provenance={{sourceSha256:result.asset?.sha256,notices:result.notices,unit:result.valueUnit}}/>}</div>{view === '3d' ? <div style={{ height: 420 }}><NativeScene client={client} project={{ ...project, entities: [], selection: [], geometry: result.geometry }} display={result.title==='Captured mesh'?{style:'wire',colorBy:'group',grid:true,tool:'orbit',filter:'all',chooseBehind:false,hiddenIds:[]}:undefined} overlay={result.title==='Captured mesh'||result.title==='Geometry revision preview'?undefined:{...data,colours}} onPick={() => { }}/></div> : <MappingGraphic unit={result.valueUnit||"native value"} geometry={data} levels={values} min={valid.length ? valid.reduce((a, b) => Math.min(a, b), Infinity) : 0} max={valid.length ? valid.reduce((a, b) => Math.max(a, b), -Infinity) : 1}/>}</> : null;
}
