import React, {useEffect, useMemo, useState} from 'react';
import type {GeometryReview, GeometryRevision, WorkspaceReport} from './native-contract.generated';
import type {NativeClient, ProjectSnapshot} from './native-client';
import {NativeScene, type NativeDisplayOptions} from './native-scene';
import type {SceneEngine} from './scene';
import './native-geometry-revision.css';

function retiredSurfaces(revision: GeometryRevision, review: GeometryReview, project: ProjectSnapshot) {
    const used = new Set(revision.rows.flatMap(row =>
        review.decisions.find(value => value.index === row.index)?.previousIds || row.previousIds));
    return project.entities.filter(entity => entity.ref.kind === 'surface' && !used.has(entity.ref.entityId));
}

export function geometryReviewReady(revision: GeometryRevision, review: GeometryReview, project: ProjectSnapshot) {
    return revision.rows.every(row => !row.needsReview || review.decisions.some(value => value.index === row.index && value.confirmed))
        && (retiredSurfaces(revision, review, project).length === 0 || review.acknowledgeRemoved);
}

export function NativeGeometryRevision({report, project, client, review, onChange}: {
    report: WorkspaceReport;
    project: ProjectSnapshot;
    client: NativeClient;
    review: GeometryReview;
    onChange: (value: GeometryReview) => void;
}) {
    const revision = report.geometryRevision!;
    const [selected, setSelected] = useState(revision.rows.find(row => row.status !== 'unchanged')?.index || 0);
    const statuses = [...new Set(revision.rows.filter(row => row.status !== 'unchanged').map(row => row.status))];
    const [filter, setFilter] = useState(statuses.length > 1 ? 'changes' : statuses[0] || 'all');
    const [showReceivers, setShowReceivers] = useState(false);
    const display: NativeDisplayOptions = {style: 'xray', colorBy: 'group', grid: true, tool: 'select', filter: 'all', chooseBehind: false,
        hiddenIds: showReceivers ? [] : project.entities.filter(entity => entity.ref.kind === 'surface_receiver').map(entity => entity.ref.entityId)};
    const [beforeEngine, setBeforeEngine] = useState<SceneEngine | null>(null);
    const [afterEngine, setAfterEngine] = useState<SceneEngine | null>(null);
    const [fitBefore, setFitBefore] = useState<((ids: string[]) => void) | null>(null);
    const [fitAfter, setFitAfter] = useState<((ids: string[]) => void) | null>(null);
    const faces = project.entities.filter(entity => entity.ref.kind === 'surface');
    const materials = project.entities.filter(entity => entity.ref.kind === 'material');
    const row = revision.rows[selected];
    const decision = review.decisions.find(value => value.index === selected);
    const parents = decision?.previousIds || row?.previousIds || [];
    const update = (patch: Partial<GeometryReview['decisions'][number]>) => {
        const next = {index: selected, previousIds: parents, ...decision, confirmed: false, ...patch};
        onChange({...review, decisions: [...review.decisions.filter(value => value.index !== selected), next]});
    };
    const incoming = useMemo(() => ({...project,
        geometry: report.geometry,
        entities: [...project.entities.filter(entity => entity.ref.kind !== 'surface'),
            ...revision.rows.map((value, index) => {
                const prior = project.entities.find(entity => entity.ref.entityId === value.previousIds[0]);
                return {...(prior || {nativeScope: 'face_group' as const, parentId: null, properties: []}),
                    ref: report.geometry!.surfaces[index].entity,
                    label: value.name, groupPath: prior?.groupPath || value.group};
            })],
        selection: report.geometry?.surfaces[selected] ? [report.geometry.surfaces[selected].entity] : []
    }), [project, report, selected]);
    const before = {...project, selection: project.entities.filter(entity => parents.includes(entity.ref.entityId)).map(entity => entity.ref)};
    useEffect(() => {
        if (!beforeEngine || !afterEngine) return;
        let copying = false;
        const sync = (source: SceneEngine, target: SceneEngine) => {
            if (copying) return;
            copying = true;
            try {target.restoreViewState(source.savedViewState());} finally {copying = false;}
        };
        const left = () => sync(beforeEngine, afterEngine);
        const right = () => sync(afterEngine, beforeEngine);
        beforeEngine.orbit.addEventListener('change', left);
        afterEngine.orbit.addEventListener('change', right);
        sync(beforeEngine, afterEngine);
        return () => {
            beforeEngine.orbit.removeEventListener('change', left);
            afterEngine.orbit.removeEventListener('change', right);
        };
    }, [beforeEngine, afterEngine]);
    const unresolved = revision.rows.filter(value => value.needsReview && !review.decisions.some(item => item.index === value.index && item.confirmed));
    const retired = retiredSurfaces(revision, review, project);
    const parentsFor = (index: number) => review.decisions.find(value => value.index === index)?.previousIds || revision.rows[index].previousIds;
    const verifiedParents = new Set(revision.rows.filter(value => value.status === 'unchanged'
        && JSON.stringify(parentsFor(value.index)) === JSON.stringify(value.previousIds)).flatMap(value => value.previousIds));
    const affectedReferences = revision.references.filter(reference => reference.previousIds.some(id => !verifiedParents.has(id)));
    return <section className="geometry-revision" aria-label="Reviewed geometry update">
        <details><summary>Import details</summary>{report.notices.filter(value => !value.startsWith('Source SHA-256:')).map(value => <p key={value}>{value}</p>)}</details>
        <div className="geometry-revision-summary">
            {['changes', 'unchanged', 'changed', 'new', 'split', 'merge', 'ambiguous', 'all'].filter(status => status === 'all' || status === 'changes' && statuses.length > 1 || revision.rows.some(row => row.status === status)).map(status =>
                <button key={status} aria-pressed={filter === status} onClick={() => setFilter(status)}>
                    {status === 'all' ? revision.rows.length : status === 'changes' ? revision.rows.filter(value => value.status !== 'unchanged').length : revision.rows.filter(value => value.status === status).length} {status}
                </button>)}
        </div>
        <label className="check"><input type="checkbox" checked={showReceivers} onChange={event => setShowReceivers(event.target.checked)}/>Show receiving areas</label>
        <div className="geometry-revision-views">
            <div><strong>Current geometry</strong><NativeScene client={client} project={before} display={display} onReady={setBeforeEngine} onFitReady={fn => setFitBefore(() => fn)} onPick={id => {
                const index = revision.rows.findIndex(value => value.previousIds.includes(id));
                if (index >= 0) setSelected(index);
            }}/></div>
            <div><strong>Incoming geometry</strong><NativeScene client={client} project={incoming} display={display} onReady={setAfterEngine} onFitReady={fn => setFitAfter(() => fn)} onPick={id => {
                const index = report.geometry!.surfaces.findIndex(value => value.entity.entityId === id);
                if (index >= 0) setSelected(index);
            }}/></div>
        </div>
        <div className="geometry-revision-review">
            <div className="geometry-revision-list" role="list" aria-label="Incoming surfaces">
                {revision.rows.filter(value => filter === 'all' || filter === 'changes' && value.status !== 'unchanged' || value.status === filter).map(value =>
                    <button key={value.index} aria-pressed={selected === value.index} onClick={() => setSelected(value.index)}>
                        <span>{value.status}{value.needsReview && !review.decisions.some(item => item.index === value.index && item.confirmed) ? ' · review' : ''}</span>
                        <strong>{value.name}</strong>
                    </button>)}
            </div>
            {row && <div className="geometry-revision-detail">
                <div className="native-actions"><strong>{row.name}</strong><button onClick={() => {
                    fitBefore?.(parents);
                    fitAfter?.([report.geometry!.surfaces[selected].entity.entityId]);
                }}>Locate</button></div>
                <p>{row.evidence}</p>
                <label className="field">Prior surfaces<select multiple aria-label="Reviewed prior surfaces" value={parents} onChange={event => update({previousIds: Array.from(event.target.selectedOptions, option => option.value)})}>
                    {faces.map(entity => <option key={entity.ref.entityId} value={entity.ref.entityId}>{entity.label}</option>)}
                </select></label>
                <button onClick={() => update({previousIds: [], materialId: undefined, propertyParentId: undefined})}>Treat as new</button>
                <label className="field">Material<select aria-label="Reviewed revision material" value={decision?.materialId || ''} onChange={event => update({materialId: event.target.value || undefined})}>
                    <option value="">{parents.length ? 'Keep inherited material' : 'Unassigned'}</option>
                    {materials.map(entity => <option key={entity.ref.entityId} value={entity.ref.entityId}>{entity.label}</option>)}
                </select></label>
                {parents.length > 1 && <label className="field">Inherit other acoustic settings from<select aria-label="Inherited revision settings" value={decision?.propertyParentId || ''} onChange={event => update({propertyParentId: event.target.value || undefined})}>
                    <option value="">Choose a prior surface</option>
                    {faces.filter(entity => parents.includes(entity.ref.entityId)).map(entity => <option key={entity.ref.entityId} value={entity.ref.entityId}>{entity.label}</option>)}
                </select></label>}
                {row.needsReview && <label className="check"><input type="checkbox" aria-label="Confirm surface correspondence" checked={decision?.confirmed || false} onChange={event => {
                    update({confirmed: event.target.checked});
                }}/>Confirm correspondence and displayed assignment</label>}
            </div>}
        </div>
        {retired.length > 0 && <details open><summary>{retired.length} retired surfaces</summary>
            {retired.map(value => <div key={value.ref.entityId}>{value.label}</div>)}
            <label className="check"><input aria-label="Acknowledge retired surfaces" type="checkbox" checked={review.acknowledgeRemoved} onChange={event => onChange({...review, acknowledgeRemoved: event.target.checked})}/>Reviewed retirement of unmatched surfaces</label>
        </details>}
        {affectedReferences.length > 0 && <details open><summary>Geometry-dependent receivers and regions</summary>
            {affectedReferences.map(reference => {
                const choice = review.references?.find(value => value.id === reference.id);
                const incomingIndexes = revision.rows.filter(value => parentsFor(value.index).some(id => reference.previousIds.includes(id))).map(value => value.index);
                return <div key={reference.id}><label className="field">{reference.name}<select aria-label={'Revision binding ' + reference.id} value={choice?.mode || 'automatic'} onChange={event => onChange({...review, references: [
                    ...(review.references || []).filter(value => value.id !== reference.id),
                    ...(event.target.value === 'automatic' ? [] : [{id: reference.id, mode: event.target.value as 'rebind' | 'unresolved', incomingIndexes}])
                ]})}>
                    <option value="automatic">Preserve verified membership</option>
                    <option value="rebind">Bind to displayed parent replacements</option>
                    <option value="unresolved">Keep definition unresolved · review before calculation</option>
                </select></label>
                {choice?.mode === 'rebind' && <label className="field">Replacement surfaces<select multiple aria-label={'Replacement surfaces for ' + reference.id} value={choice.incomingIndexes.map(String)} onChange={event => onChange({...review, references: [
                    ...(review.references || []).filter(value => value.id !== reference.id),
                    {...choice, incomingIndexes: Array.from(event.target.selectedOptions, option => Number(option.value))}
                ]})}>{revision.rows.map(value => <option key={value.index} value={value.index}>{value.name}</option>)}</select></label>}
                </div>;
            })}
        </details>}
        {revision.receivingAreas.length > 0 && <details open><summary>{revision.receivingAreas.length} CAD receiving areas</summary>
            <label className="check"><input type="checkbox" aria-label="Update CAD receiving areas" checked={review.updateReceivingAreas || false}
                onChange={event => onChange({...review, updateReceivingAreas: event.target.checked})}/>
                Import displayed CAD areas and update their matched polygons</label>
            <div className="native-tool-table"><table className="data-table"><thead><tr><th>Area</th><th>Group</th><th>Change</th><th>Vertices · m</th></tr></thead>
                <tbody>{revision.receivingAreas.map(area => <tr key={area.handle}><td>{area.name}</td><td>{area.group}</td><td>{area.status}</td>
                    <td>{area.pointsM.map(point => point.map(value => value.toFixed(3)).join(', ')).join(' / ')}</td></tr>)}</tbody>
            </table></div>
        </details>}
        {unresolved.length > 0 && <p role="status">{unresolved.length} correspondences require review.</p>}
    </section>;
}
