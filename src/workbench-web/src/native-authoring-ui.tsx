import { t } from './native-i18n';
import { NativeScene } from './native-scene';
import type { AssetRef } from './native-contract.generated';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Button } from './components';
import { LifecycleModal } from './lifecycle-ui';
import { completePlanarQuad, analyseMappingPolygon } from './mapping';
import { useDraftRegistration } from './drafts';
import type { SourceCreate, PointReceiverCreate, MappingCreate, ProjectSnapshot, GeometryIntakeReport, SourceImportPreview, LegacyExportReport, ProjectEntry, RecoveryEntry } from './native-contract.generated';
import type { NativeClient } from './native-client';
import './native-authoring.css';
type Vec = [
    number,
    number,
    number
];
export type ActorRequest = {
    kind: 'source' | 'point_receiver' | 'surface_receiver';
    line?: boolean;
    tab?: string;
    serial: number;
};
const xyz = (label: string, value: Vec, onChange: (v: Vec) => void) => <div className="native-xyz">{value.map((v, i) => <label className="field" key={i}>{['X', 'Y', 'Z'][i]} {t("\u00B7 m")}<input aria-label={label + ' ' + ['X', 'Y', 'Z'][i]} type="number" step="any" value={Number.isFinite(v) ? v : ''} onChange={e => onChange(value.map((x, j) => i === j ? e.target.valueAsNumber : x) as Vec)}/></label>)}</div>;
const unique = (project: ProjectSnapshot, base: string) => {
    let i = 1;
    while (project.entities.some(e => e.label === base + ' ' + i))
        i++;
    return base + ' ' + i;
};
export function NativeActorDraft({ request, project, client, busy, onCreate, onImported, onClose, onPlace }: {
    request: ActorRequest;
    project: ProjectSnapshot;
    client: NativeClient;
    busy: boolean;
    onCreate: (kind: ActorRequest['kind'], objects: (SourceCreate | PointReceiverCreate | MappingCreate)[]) => Promise<void>;
    onImported: (p: ProjectSnapshot) => Promise<void>;
    onClose: () => void;
    onPlace?: (z: number, callback: (p: Vec) => void) => void;
}) {
    const source = request.kind === 'source', mapping = request.kind === 'surface_receiver';
    const [name, setName] = useState(unique(project, source ? 'Source' : mapping ? 'Mapping surface' : 'Receiver')), [group, setGroup] = useState(source ? 'Sound system' : mapping ? 'Mapping surfaces' : 'Listeners'), [position, setPosition] = useState<Vec>([1, 1, source ? 1.5 : 1.2]), [end, setEnd] = useState<Vec>([4, 1, 1.5]), [count, setCount] = useState(request.line ? 4 : 1), [rows, setRows] = useState(2), [spacingXY, setSpacingXY] = useState<[
        number,
        number
    ]>([1, 1]), [tab, setTab] = useState(request.tab || 'placement'), [power, setPower] = useState(90), [delay, setDelay] = useState(0), [spectrum, setSpectrum] = useState('0'), [directivity, setDirectivity] = useState('0'), [yaw, setYaw] = useState(0), [elevation, setElevation] = useState(0), [spacing, setSpacing] = useState(.5), [coordinates, setCoordinates] = useState<string[][]>([['1', '1', '1.2'], ['5', '1', '1.2'], ['5', '4', '1.2']]), [error, setError] = useState(''), [loading, setLoading] = useState(false), [preview, setPreview] = useState<SourceImportPreview | null>(null), [asset, setAsset] = useState(''), [units, setUnits] = useState('m');
    const file = useRef<File | null>(null);
    useDraftRegistration('native-authoring-' + request.serial, true, { label: source ? 'New source' : mapping ? 'New receiving area' : 'New receiver', discard: onClose, edit: () => { document.querySelector('.native-authoring-panel input')?.scrollIntoView({ block: 'center' }); } });
    const completion = useMemo(() => {
        try {
            const p = coordinates.map(r => r.map(v => v.trim() ? Number(v) : null));
            const result = completePlanarQuad(p);
            const effective = coordinates.map(r => [...r]);
            if (result.automatic) {
                const a = result.automatic;
                effective[a.vertex][a.axis] = String(+a.value.toFixed(8));
            }
            return { rows: effective, automatic: result.automatic, error: '' };
        }
        catch (e) {
            return { rows: coordinates, automatic: null, error: (e as Error).message };
        }
    }, [coordinates]);
    const edit = (vertex: number, axis: number, value: string) => setCoordinates(old => { const auto = completion.automatic; const p = (auto && ((auto.vertex === vertex && auto.axis === axis) || !value.trim()) ? completion.rows : old).map(r => [...r]); p[vertex][axis] = value; return p; });
    const importFile = async (f: File, unit = units) => {
        file.current = f;
        setLoading(true);
        setError('');
        setPreview(null);
        try {
            const a = await client.upload(f);
            const p = await client.command<SourceImportPreview>('source.preview', { assetId: a.assetId, units: unit }, project.context);
            setPreview(p);
            setAsset(a.assetId);
        }
        catch (e) {
            setError((e as Error).message);
        }
        finally {
            setLoading(false);
        }
    };
    const submit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        try {
            if (source && tab === 'import') {
                if (!preview || preview.warnings.length)
                    throw Error('Review the source layout first');
                await onImported(await client.command<ProjectSnapshot>('source.import', { assetId: asset, units }, project.context));
                onClose();
                return;
            }
            if (mapping) {
                if (completion.error)
                    throw Error(completion.error);
                const points = completion.rows.map(r => r.map(v => {
                    if (!v.trim())
                        throw Error('Complete every vertex coordinate');
                    return Number(v);
                }) as Vec);
                analyseMappingPolygon(points);
                await onCreate(request.kind, [{ name, group, polygonM: points, spacingM: spacing }]);
            }
            else if (source) {
                if (!Number.isInteger(count) || count < 1 || count > 200)
                    throw Error('Create 1–200 sources');
                if (count > 1 && Math.hypot(...end.map((v, i) => v - position[i])) < 1e-7)
                    throw Error('Line endpoints must differ');
                const objects = Array.from({ length: count }, (_, i) => ({ name: count === 1 ? name : name + ' ' + (i + 1), group, positionM: count === 1 ? position : position.map((v, j) => v + i / (count - 1) * (end[j] - v)), powerDb: power, delayS: delay / 1000, directivity: directivity as SourceCreate['directivity'], spectrumId: spectrum as '0' | '1', azimuthDeg: yaw, elevationDeg: elevation }));
                await onCreate('source', objects);
            }
            else {
                const cols = request.line ? count : 1, nrows = request.line ? rows : 1;
                if (!Number.isInteger(cols) || !Number.isInteger(nrows) || cols < 1 || nrows < 1 || cols * nrows > 200)
                    throw Error('Create 1–200 receivers');
                const objects = Array.from({ length: cols * nrows }, (_, i) => ({ name: cols * nrows === 1 ? name : name + ' ' + (i + 1), group, positionM: [position[0] + (i % cols) * spacingXY[0], position[1] + Math.floor(i / cols) * spacingXY[1], position[2]] }));
                await onCreate('point_receiver', objects);
            }
            onClose();
        }
        catch (e) {
            setError((e as Error).message);
        }
    };
    return <form className="native-authoring-panel" onSubmit={submit}><h2>{source ? 'New source' : mapping ? 'New mapping surface' : request.line ? 'Receiver array' : 'New point receiver'}</h2>{source && <div className="native-source-tabs" role="tablist" aria-label="Source creator">{[['placement', 'Placement'], ['power', 'Sound power'], ['directivity', 'Directivity'], ['import', 'Import']].map(([id, label]) => <button type="button" key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}>{label}</button>)}</div>}<fieldset disabled={busy || loading}>
 {tab === 'import' && source ? <><label className="field">{t("Source layout")}<input aria-label="Native source layout file" type="file" accept=".csv" onChange={e => {
                const f = e.target.files?.[0];
                if (f)
                    void importFile(f);
            }}/></label><label className="field">{t("Coordinate units")}<select aria-label="Source import units" value={units} onChange={e => {
                setUnits(e.target.value);
                if (file.current)
                    void importFile(file.current, e.target.value);
            }}>{['m', 'mm', 'cm', 'ft', 'in'].map(u => <option key={u}>{u}</option>)}</select></label><p className="micro">{t("CSV: name, x, y, z. Optional group, horizontal, vertical, lw_db, delay_ms, trim_db and directivity. Angles follow World XYZ.")}</p>{preview && <><strong>{preview.sources.length} {t("sources")}</strong><div className="native-import-table"><table className="data-table"><thead><tr><th>{t("Name")}</th><th>{t("X")}</th><th>{t("Y")}</th><th>{t("Z")}</th><th>{t("Lw \u00B7 dB")}</th></tr></thead><tbody>{preview.sources.map((s, i) => <tr key={i}><td>{s.name}</td>{s.positionM.map((v, j) => <td key={j}>{v}</td>)}<td>{s.powerDb}</td></tr>)}</tbody></table></div>{preview.warnings.map((w, i) => <p role="alert" key={i}>{w}</p>)}</>}</> : <>
 {(!source || tab === 'placement') && <><label className="field">{t("Name")}<input aria-label="Native object name" required value={name} onChange={e => setName(e.target.value)}/></label><label className="field">{t("Group")}<input aria-label="Native object group" value={group} onChange={e => setGroup(e.target.value)}/></label>{!mapping && <><h3>{t("Position")}<small>{t("World XYZ \u00B7 m")}</small></h3>{xyz('Native position', position, setPosition)}{onPlace && <Button type="button" icon="aim" onClick={() => onPlace(position[2], setPosition)}>{t("Place in 3D")}</Button>}</>}
 {source && request.line && <><label className="field">{t("Number of sources")}<input aria-label="Native source count" type="number" min="1" max="200" value={count} onChange={e => setCount(e.target.valueAsNumber)}/></label><h3>{t("Line end")}</h3>{xyz('Native line end', end, setEnd)}</>}
 {!source && !mapping && request.line && <><div className="two-fields"><label className="field">{t("Columns")}<input aria-label="Receiver columns" type="number" min="1" value={count} onChange={e => setCount(e.target.valueAsNumber)}/></label><label className="field">{t("Rows")}<input aria-label="Receiver rows" type="number" min="1" value={rows} onChange={e => setRows(e.target.valueAsNumber)}/></label></div><div className="two-fields">{spacingXY.map((v, i) => <label className="field" key={i}>{i ? 'Y' : 'X'} {t("spacing \u00B7 m")}<input aria-label={(i ? 'Y' : 'X') + ' receiver spacing'} type="number" step="any" value={v} onChange={e => setSpacingXY(spacingXY.map((x, j) => i === j ? e.target.valueAsNumber : x) as [
                            number,
                            number
                        ])}/></label>)}</div></>}
 {mapping && <><table className="data-table native-vertices"><thead><tr><th>{t("Vertex")}</th><th>{t("X \u00B7 m")}</th><th>{t("Y \u00B7 m")}</th><th>{t("Z \u00B7 m")}</th></tr></thead><tbody>{completion.rows.map((r, i) => <tr key={i}><td>{i + 1}</td>{r.map((v, j) => <td key={j}><input aria-label={'Vertex ' + (i + 1) + ' ' + ['X', 'Y', 'Z'][j]} type="number" step="any" value={v} onChange={e => edit(i, j, e.target.value)} className={completion.automatic?.vertex === i && completion.automatic.axis === j ? 'automatic-coordinate' : ''}/></td>)}</tr>)}</tbody></table><Button type="button" onClick={() => setCoordinates(old => old.length === 3 ? [...old, ['', '', '']] : old.slice(0, 3))}>{coordinates.length === 3 ? 'Add fourth vertex' : 'Use three vertices'}</Button>{completion.error && <p role="alert">{completion.error}</p>}<label className="field">{t("Grid spacing \u00B7 m")}<input aria-label="Native mapping spacing" type="number" min=".05" max="10" step="any" value={spacing} onChange={e => setSpacing(e.target.valueAsNumber)}/></label></>}
 </>}
 {source && tab === 'power' && <><label className="field">{t("Global sound power Lw \u00B7 dB")}<input aria-label="Native new source power" type="number" step="any" value={power} onChange={e => setPower(e.target.valueAsNumber)}/></label><label className="field">{t("Spectrum")}<select aria-label="Native source spectrum" value={spectrum} onChange={e => setSpectrum(e.target.value)}><option value="0">{t("White noise")}</option><option value="1">{t("Pink noise")}</option></select></label><label className="field">{t("Emission delay \u00B7 ms")}<input aria-label="Native new source delay" type="number" min="0" step="any" value={delay} onChange={e => setDelay(e.target.valueAsNumber)}/></label><p className="micro">{t("The selected native reference spectrum is normalized to this total sound power. Band attenuation is editable after creation.")}</p></>}
 {source && tab === 'directivity' && <><label className="field">{t("Directivity")}<select aria-label="Native new source directivity" value={directivity} onChange={e => setDirectivity(e.target.value)}>{['Omnidirectional', 'Unidirectional', 'XY plane', 'YZ plane', 'XZ plane'].map((l, i) => <option key={i} value={i}>{l}</option>)}</select></label><div className="two-fields"><label className="field">{t("Horizontal \u00B7 \u00B0")}<input aria-label="Source horizontal angle" type="number" step="any" value={yaw} onChange={e => setYaw(e.target.valueAsNumber)}/></label><label className="field">{t("Vertical \u00B7 \u00B0")}<input aria-label="Source vertical angle" type="number" step="any" min="-90" max="90" value={elevation} onChange={e => setElevation(e.target.valueAsNumber)}/></label></div><p className="micro">{t("Import a native directivity balloon from the source editor after creating the source.")}</p></>}
 </>}
 </fieldset>{error && <p role="alert">{error}</p>}<div className="native-editor-actions"><Button type="button" onClick={onClose}>{t("Discard")}</Button><Button className="primary" type="submit" disabled={busy || loading || (source && tab === 'import' && (!preview || !!preview.warnings.length))}>{source && tab === 'import' ? 'Import sources' : source ? 'Create source' + (count > 1 ? 's' : '') : mapping ? 'Create mapping surface' : 'Create receiver' + (request.line ? 's' : '')}</Button></div></form>;
}
export function NativeNewProject({ busy, onClose, onCreate, roomOnly = false }: {
    busy: boolean;
    onClose: () => void;
    onCreate: (name: string, geometry: 'empty' | 'box', dimensions: Vec) => Promise<void>;
    roomOnly?: boolean;
}) {
    const [name, setName] = useState('Untitled study'), [geometry, setGeometry] = useState<'empty' | 'box'>(roomOnly ? 'box' : 'empty'), [dimensions, setDimensions] = useState<Vec>([10, 8, 3]), [error, setError] = useState('');
    return <LifecycleModal title={roomOnly ? 'Create rectangular room' : 'New project'} onClose={onClose}><form onSubmit={async (e) => {
            e.preventDefault();
            try {
                await onCreate(name, geometry, dimensions);
                onClose();
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}><label className="field" hidden={roomOnly}>{t("Project name")}<input aria-label="New native project name" required value={name} onChange={e => setName(e.target.value)}/></label><label className="field" hidden={roomOnly}>{t("Geometry")}<select aria-label="New native project geometry" value={geometry} onChange={e => setGeometry(e.target.value as 'empty' | 'box')}><option value="empty">{t("Empty \u00B7 import a model")}</option><option value="box">{t("Rectangular room")}</option></select></label>{geometry === 'box' && <div className="native-xyz">{dimensions.map((v, i) => <label className="field" key={i}>{['Length', 'Width', 'Height'][i]} {t("\u00B7 m")}<input aria-label={['Room length', 'Room width', 'Room height'][i]} type="number" min=".1" max="1000" step="any" value={v} onChange={e => setDimensions(dimensions.map((x, j) => i === j ? e.target.valueAsNumber : x) as Vec)}/></label>)}</div>}{error && <p role="alert">{error}</p>}<div className="modal-actions"><Button type="button" onClick={onClose}>{t("Cancel")}</Button><Button className="primary" disabled={busy}>{roomOnly ? 'Create room' : 'Create project'}</Button></div></form></LifecycleModal>;
}
export function NativeGeometryIntake({ project, client, busy, onClose, onImport }: {
    project: ProjectSnapshot;
    client: NativeClient;
    busy: boolean;
    onClose: () => void;
    onImport: (asset: string, units: string, sha: string) => Promise<void>;
}) {
    const [asset, setAsset] = useState(''), [units, setUnits] = useState('from_file'), [report, setReport] = useState<GeometryIntakeReport | null>(null), [error, setError] = useState(''), [loading, setLoading] = useState(false);
    const current = useRef<File | null>(null);
    const read = async (f: File, unit = units) => {
        current.current = f;
        setLoading(true);
        setReport(null);
        setError('');
        try {
            const a = await client.upload(f);
            setAsset(a.assetId);
            setReport(await client.command<GeometryIntakeReport>('geometry.preview', { assetId: a.assetId, units: unit }, project.context));
        }
        catch (e) {
            setError((e as Error).message);
        }
        finally {
            setLoading(false);
        }
    };
    return <LifecycleModal title="Import room geometry" onClose={onClose} wide><form onSubmit={async (e) => {
            e.preventDefault();
            if (!report)
                return;
            setError('');
            try {
                await onImport(asset, units, report.sourceSha256);
                onClose();
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}><label className="field">{t("Acoustic model")}<input aria-label="Native room DXF file" type="file" accept=".dxf" disabled={busy || loading} onChange={e => {
            const f = e.target.files?.[0];
            if (f)
                void read(f);
        }}/></label><label className="field">{t("Drawing units")}<select aria-label="Native drawing units" value={units} disabled={busy || loading} onChange={e => {
            setUnits(e.target.value);
            if (current.current)
                void read(current.current, e.target.value);
        }}><option value="from_file">{t("Use declared drawing units")}</option>{['m', 'mm', 'cm', 'ft', 'in'].map(u => <option key={u}>{u}</option>)}</select></label>{report && <><div className="native-geometry-review">{report.previewGeometry && <div className="native-geometry-preview"><NativeScene client={client} project={{ ...project, geometry: report.previewGeometry, entities: [], selection: [] }} onPick={() => { }} diagnosticEdges={report.diagnostics.issueEdgesM as [
                    number,
                    number,
                    number
                ][][]}/></div>}<div><dl className="native-review-values"><dt>{t("Room faces")}</dt><dd>{report.diagnostics.faces}</dd><dt>{t("CAD layers")}</dt><dd>{report.groups.length}</dd><dt>{t("Receiving areas")}</dt><dd>{report.receivingAreas}</dd><dt>{t("Open edges")}</dt><dd>{report.diagnostics.openEdges}</dd><dt>{t("Non-manifold edges")}</dt><dd>{report.diagnostics.nonManifoldEdges}</dd><dt>{t("Dimensions \u00B7 m")}</dt><dd>{report.diagnostics.boundsM[1].map((v, i) => (v - report.diagnostics.boundsM[0][i]).toFixed(3)).join(' × ')}</dd></dl><p className="micro">{t("Room faces initially use the native Default material. Assign the intended materials before calculating. Source geometry is retained; no automatic repair is performed.")}</p>{report.diagnostics.openEdges > 0 && <p className="inline-note">{t("Review open edges and internal panels before calculation. The native mesher checks topology during preparation. Open/non-manifold edges are shown in red.")}</p>}</div></div></>}{error && <p role="alert">{error}</p>}<div className="modal-actions"><Button type="button" onClick={onClose}>{t("Cancel")}</Button><Button className="primary" disabled={busy || loading || !report}>{t("Import geometry")}</Button></div></form></LifecycleModal>;
}
export function NativeSaveAs({ project, busy, legacy, client, onSave, onClose }: {
    project: ProjectSnapshot;
    busy: boolean;
    legacy?: boolean;
    client: NativeClient;
    onSave: (name: string, format: 'isimpa' | 'legacy_proj') => Promise<void>;
    onClose: () => void;
}) {
    const [name, setName] = useState(project.name), [report, setReport] = useState<LegacyExportReport | null>(null), [error, setError] = useState('');
    useEffect(() => {
        if (legacy)
            client.command<LegacyExportReport>('project.legacy_check', {}, project.context).then(setReport).catch(e => setError(String(e)));
    }, []);
    return <LifecycleModal title={legacy ? 'Export legacy .proj' : 'Save project as'} onClose={onClose}><form onSubmit={async (e) => {
            e.preventDefault();
            try {
                await onSave(name, legacy ? 'legacy_proj' : 'isimpa');
                onClose();
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}><label className="field">{t("File name")}<input aria-label="Native save file name" required value={name} onChange={e => setName(e.target.value)}/></label><span className="pill">{legacy ? '.proj · legacy core-input profile' : '.isimpa · complete study'}</span>{report && <><p>{report.compatible ? 'Supported acoustic inputs can be exported.' : 'This project cannot be exported faithfully to the legacy format.'}</p>{report.blockers.map((x, i) => <p role="alert" key={i}>{x}</p>)}{report.warnings.map((x, i) => <p className="micro" key={i}>{x}</p>)}</>}{error && <p role="alert">{error}</p>}<div className="modal-actions"><Button type="button" onClick={onClose}>{t("Cancel")}</Button><Button className="primary" disabled={busy || !!legacy && (!report || !report.compatible)}>{legacy ? 'Export .proj' : 'Save .isimpa'}</Button></div></form></LifecycleModal>;
}
export function NativeProjectManager({ client, busy, onOpen, onActivate, onRecover, onClose, recovery = false }: {
    client: NativeClient;
    busy: boolean;
    onOpen: (asset: string) => Promise<void>;
    onActivate: (id: string) => Promise<void>;
    onRecover: (id: string) => Promise<void>;
    onClose: () => void;
    recovery?: boolean;
}) {
    const [projects, setProjects] = useState<ProjectEntry[]>([]), [checkpoints, setCheckpoints] = useState<RecoveryEntry[]>([]), [error, setError] = useState('');
    useEffect(() => {
        if (recovery)
            client.command<RecoveryEntry[]>('project.recovery_list', {}).then(setCheckpoints).catch(e => setError(String(e)));
        else
            client.command<ProjectEntry[]>('project.list', {}).then(setProjects).catch(e => setError(String(e)));
    }, []);
    const run = async (fn: () => Promise<void>) => {
        try {
            await fn();
            onClose();
        }
        catch (e) {
            setError((e as Error).message);
        }
    };
    return <LifecycleModal title={recovery ? 'Recover working inputs' : 'Recent projects'} onClose={onClose}><div className="native-project-list">{recovery ? checkpoints.map(c => <article key={c.checkpointId}><strong>{c.name}</strong><span>{new Date(c.createdAt * 1000).toLocaleString()}</span><Button disabled={busy} onClick={() => void run(() => onRecover(c.checkpointId))}>{t("Recover")}</Button></article>) : projects.map(p => <article key={p.documentId || p.asset.assetId}><strong>{p.name}</strong><span>{p.dirty ? 'Modified in this session' : p.asset.name}</span><Button disabled={busy} onClick={() => void run(() => p.documentId ? onActivate(p.documentId) : onOpen(p.asset.assetId))}>{t("Open")}</Button></article>)}</div>{!projects.length && !checkpoints.length && <p>{t("No")} {recovery ? 'working checkpoints' : 'recent projects'}.</p>}{error && <p role="alert">{error}</p>}</LifecycleModal>;
}
export function NativeCopyDialog({ busy, onClose, onCopy }: {
    busy: boolean;
    onClose: () => void;
    onCopy: (offset: Vec) => Promise<void>;
}) {
    const [offset, setOffset] = useState<Vec>([1, 0, 0]), [error, setError] = useState('');
    return <LifecycleModal title="Copy selection" onClose={onClose}><form onSubmit={async (e) => {
            e.preventDefault();
            try {
                await onCopy(offset);
                onClose();
            }
            catch (e) {
                setError((e as Error).message);
            }
        }}><h3>{t("Displacement \u00B7 m")}</h3>{xyz('Copy offset', offset, setOffset)}{error && <p role="alert">{error}</p>}<div className="modal-actions"><Button type="button" onClick={onClose}>{t("Cancel")}</Button><Button className="primary" disabled={busy}>{t("Create copy")}</Button></div></form></LifecycleModal>;
}
export function NativeBalloonImport({ busy, client, project, entityId, onImported, onClose }: {
    busy: boolean;
    client: NativeClient;
    project: ProjectSnapshot;
    entityId: string;
    onImported: (p: ProjectSnapshot) => Promise<void>;
    onClose: () => void;
}) {
    const [type, setType] = useState<'balloon' | 'spectrum'>('balloon'), [file, setFile] = useState<File | null>(null), [error, setError] = useState(''), [loading, setLoading] = useState(false);
    return <LifecycleModal title="Import source data" onClose={onClose}><form onSubmit={async (e) => {
            e.preventDefault();
            if (!file)
                return;
            setLoading(true);
            setError('');
            try {
                const a = await client.upload(file);
                await onImported(await client.command<ProjectSnapshot>(type === 'balloon' ? 'source.balloon_import' : 'source.spectrum_import', { entity: project.entities.find(e => e.ref.entityId === entityId)!.ref, assetId: a.assetId }, project.context));
                onClose();
            }
            catch (e) {
                setError((e as Error).message);
            }
            finally {
                setLoading(false);
            }
        }}><label className="field">{t("Data type")}<select aria-label="Source data import type" value={type} onChange={e => { setType(e.target.value as 'balloon' | 'spectrum'); setFile(null); setError(''); }}><option value="balloon">{t("Native directivity balloon")}</option><option value="spectrum">{t("Sound power spectrum")}</option></select></label><label className="field">{type === 'balloon' ? 'Native XHN balloon' : 'Sound power CSV'}<input aria-label="Native balloon file" type="file" accept={type === 'balloon' ? '.txt,.xhn' : '.csv'} onChange={e => setFile(e.target.files?.[0] || null)}/></label><p className="micro">{type === 'balloon' ? 'Complete native 5-degree frequency/angular tables are validated and retained.' : 'CSV: frequency_hz,lw_db. Only supplied bands are available; missing bands are not invented.'}</p>{error && <p role="alert">{error}</p>}<div className="modal-actions"><Button type="button" onClick={onClose}>{t("Cancel")}</Button><Button className="primary" disabled={busy || loading || !file}>{t("Import data")}</Button></div></form></LifecycleModal>;
}
export function NativeUnsavedReview({ busy, onSave, onDiscard, onCancel }: {
    busy: boolean;
    onSave: () => Promise<void>;
    onDiscard: () => Promise<void>;
    onCancel: () => void;
}) {
    const [error, setError] = useState('');
    const run = async (fn: () => Promise<void>) => {
        try {
            await fn();
        }
        catch (e) {
            setError((e as Error).message);
        }
    };
    return <LifecycleModal title="Unsaved changes" onClose={onCancel}><p>{t("Save your current project before continuing?")}</p>{error && <p role="alert">{error}</p>}<div className="modal-actions"><Button disabled={busy} onClick={onCancel}>{t("Cancel")}</Button><Button disabled={busy} onClick={() => void run(onDiscard)}>{t("Discard changes")}</Button><Button className="primary" disabled={busy} onClick={() => void run(onSave)}>{t("Save and continue")}</Button></div></LifecycleModal>;
}
export function NativeOriginals({ project, client, onClose }: {
    project: ProjectSnapshot;
    client: NativeClient;
    onClose: () => void;
}) {
    const [assets, setAssets] = useState<AssetRef[]>([]), [error, setError] = useState('');
    useEffect(() => { client.command<AssetRef[]>('project.originals', {}, project.context).then(setAssets).catch(e => setError(String(e))); }, []);
    return <LifecycleModal title="Original imports" onClose={onClose}><div className="native-project-list">{assets.map(a => <article key={a.assetId}><strong>{a.name}</strong><span>{(a.bytes / 1024).toFixed(1)} {t("KB \u00B7 original bytes")}</span><Button onClick={() => void client.download(a)}>{t("Download")}</Button></article>)}</div>{!assets.length && <p>{t("No imported originals in this project.")}</p>}{error && <p role="alert">{error}</p>}</LifecycleModal>;
}
