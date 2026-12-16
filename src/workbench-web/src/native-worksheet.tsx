import { t } from './native-i18n';
import React from 'react';
import type { ProjectSnapshot, Scalar } from './native-contract.generated';
import { Icon } from './components';
import { PanelControls, usePanels } from './docking';
export function NativeWorksheet({ project, busy, onEdit }: {
    project: ProjectSnapshot;
    busy: boolean;
    onEdit: (id: string, key: string, value: Scalar) => void;
}) {
    const panels = usePanels(), rows = project.selection.map(r => project.entities.find(e => e.ref.entityId === r.entityId)!).filter(Boolean);
    const mapping = rows.length > 0 && rows.every(e => e.ref.kind === 'surface_receiver');
    const cell = (e: ProjectSnapshot['entities'][number], key: string) => {
        const p = e.properties.find(v => v.spec.key === key);
        if (!p)
            return <span>—</span>;
        return p.spec.readOnly || !['source', 'point_receiver', 'surface_receiver'].includes(e.ref.kind) ? <span>{String(p.value ?? '—')}</span> : p.spec.valueType === 'boolean' ? <input aria-label={e.label + ' ' + key + ' worksheet'} key={project.context.revision + '-' + e.ref.entityId + '-' + key} type="checkbox" defaultChecked={!!p.value} disabled={busy} onChange={event => onEdit(e.ref.entityId, key, event.target.checked)}/> : <input aria-label={e.label + ' ' + key + ' worksheet'} key={project.context.revision + '-' + e.ref.entityId + '-' + key} type="number" step="any" defaultValue={String(p.value ?? '')} disabled={busy} onBlur={event => {
                const v = event.target.valueAsNumber;
                if (Number.isFinite(v) && v !== p.value)
                    onEdit(e.ref.entityId, key, v);
            }} onKeyDown={event => {
                if (event.key === 'Enter')
                    event.currentTarget.blur();
            }}/>;
    };
    return <div className="native-selection-worksheet"><div className="worksheet-header"><Icon name="array"/><strong>{t("Edit selection")}</strong><span className="pill">{rows.length} {rows.length === 1 ? 'object' : 'objects'}</span><span className="native-toolbar-spacer"/><PanelControls id="worksheet" title="Edit selection"/><button onClick={() => panels.set('worksheet', { open: false })}>{t("Collapse")}</button></div><div className="native-worksheet-scroll"><table className="data-table"><thead><tr><th>{t("Name")}</th>{mapping ? <><th>{t("Grid spacing \u00B7 m")}</th><th>{t("Included")}</th><th>{t("Group")}</th></> : <><th>{t("X \u00B7 m")}</th><th>{t("Y \u00B7 m")}</th><th>{t("Z \u00B7 m")}</th><th>{t("Sound power Lw \u00B7 dB")}</th></>}</tr></thead><tbody>{rows.map(e => <tr key={e.ref.entityId}><td>{e.label}</td>{mapping ? <><td>{cell(e, 'resolution')}</td><td>{cell(e, 'enabled')}</td><td>{e.groupPath || '—'}</td></> : <>{['x', 'y', 'z'].map(a => <td key={a}>{cell(e, 'position.' + a)}</td>)}<td>{e.ref.kind === 'source' ? cell(e, 'spectrum.cumul.lw') : '—'}</td></>}</tr>)}</tbody></table>{!rows.length && <p className="micro">{t("Select objects in the model or project structure.")}</p>}</div><div className="native-worksheet-footer">{rows.length} {t("selected")} {rows.length === 1 ? 'object' : 'objects'} {t("\u00B7 edits share the Properties panel\u2019s Undo history")}</div></div>;
}
