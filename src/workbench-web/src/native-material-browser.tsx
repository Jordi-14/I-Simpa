import { t } from './native-i18n';
import { pendingDrafts } from './drafts';
import React, { useState, useEffect } from 'react';
import type { ProjectSnapshot, Scalar } from './native-contract.generated';
import { NativeInputEditor } from './native-input-editor';
import { Button } from './components';
export function NativeMaterialBrowser({ project, busy, onEdit, onClone, onAssign }: {
    project: ProjectSnapshot;
    busy: boolean;
    onEdit: (id: string, changes: {
        key: string;
        value: Scalar;
    }[]) => void;
    onClone: (id: string, name: string) => void;
    onAssign: (id: string) => void;
}) {
    const materials = project.entities.filter(e => e.ref.kind === 'material'), used = new Set(project.entities.filter(e => e.ref.kind === 'surface').map(e => String(e.properties.find(p => p.spec.key === 'idmat')?.value))), selected = project.selection.map(s => project.entities.find(e => e.ref.entityId === s.entityId)).filter(e => e?.ref.kind === 'surface');
    const assigned = selected[0]?.properties.find(p => p.spec.key === 'idmat')?.value;
    const [tab, setTab] = useState('library'), [search, setSearch] = useState(''), [id, setId] = useState(String(assigned || materials[0]?.ref.entityId || ''));
    const [warning, setWarning] = useState('');
    useEffect(() => {
        const chosen = project.selection.length === 1 ? materials.find(m => m.ref.entityId === project.selection[0].entityId) : undefined;
        if (chosen) {
            setId(chosen.ref.entityId);
            setTab(chosen.properties.some(p => !p.spec.readOnly) ? 'custom' : 'library');
        }
    }, [project.selection]);
    const custom = (e: typeof materials[number]) => e.properties.some(p => !p.spec.readOnly);
    const items = materials.filter(e => (tab === 'used' ? used.has(e.ref.entityId) : tab === 'custom' ? custom(e) : !custom(e)) && e.label.toLowerCase().includes(search.toLowerCase())), current = materials.find(e => e.ref.entityId === id) || items[0];
    return <div className="material-browser new-material-browser"><div className="material-list"><p className="material-project-caption">{t("Current model")}</p><div className="mini-tabs" role="tablist">{[['library', 'Library'], ['used', 'In use'], ['custom', 'Custom']].map(([key, label]) => <button key={key} role="tab" aria-selected={tab === key} className={tab === key ? 'active' : ''} onClick={() => setTab(key)}>{label}</button>)}</div><label className="search-box"><input aria-label="Search native materials" value={search} onChange={e => setSearch(e.target.value)} placeholder="Search materials…"/></label>{items.map(e => <button key={e.ref.entityId} className={'material-list-item ' + (e === current ? 'selected' : '')} onClick={() => {
                if (pendingDrafts().some(d => d.id.startsWith('native-'))) {
                    setWarning('Apply or discard the current edits before changing materials.');
                    return;
                }
                setWarning('');
                setId(e.ref.entityId);
            }}><div><strong>{e.label}</strong><small>{custom(e) ? 'Project material' : 'Library material'}{used.has(e.ref.entityId) ? ' · In use' : ''}</small></div></button>)}{!items.length && <p>{t("No matching materials.")}</p>}</div><div className="native-material-detail">{warning && <p role="alert">{warning}</p>}{current && <><NativeInputEditor draftOwner="materials" entity={current} busy={busy} onApply={changes => onEdit(current.ref.entityId, changes)} onClone={name => onClone(current.ref.entityId, name)} footerActions={<Button className="primary" disabled={busy || !selected.length} onClick={() => {
                if (pendingDrafts().some(d => d.id.startsWith('native-'))) {
                    setWarning('Apply or discard the current edits before assigning a material.');
                    return;
                }
                setWarning('');
                onAssign(current.ref.entityId);
            }}>{t("Assign to")} {selected.length} {t("selected")} {selected.length === 1 ? 'surface group' : 'surface groups'}</Button>}/></>}</div></div>;
}
