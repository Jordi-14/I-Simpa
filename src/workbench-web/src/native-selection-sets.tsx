import { t } from './native-i18n';
import React, { useEffect, useRef, useState } from 'react';
import { Button } from './components';
import type { NativeClient, ProjectSnapshot } from './native-client';
import type { WorkspaceReport } from './native-contract.generated';
type SetDefinition = {
    name: string;
    ids: string[];
};
export function NativeSelectionSets({ client, project, onProject, onSelect, onBusyChange }: {
    client: NativeClient;
    project: ProjectSnapshot;
    onProject: (p: ProjectSnapshot) => Promise<void>;
    onSelect: (ids: string[]) => void;
    onBusyChange?: (busy: boolean) => void;
}) {
    const current = useRef(project);
    current.current = project;
    const [sets, setSets] = useState<SetDefinition[]>([]), [picked, setPicked] = useState(-1), [name, setName] = useState(''), [busy, setBusy] = useState(false), [error, setError] = useState('');
    useEffect(() => {
        let stopped = false;
        client.command<WorkspaceReport>('workspace.query', { area: 'records', id: 'selection-sets' }, project.context).then(r => {
            if (!stopped)
                setSets(r.rows.flatMap(row => { const value = JSON.parse(String(row.values[0])); return Array.isArray(value) ? value : [value]; }));
        }).catch(e => setError(String(e)));
        return () => { stopped = true; };
    }, [project.context.documentId, project.context.revision]);
    const store = async (next: SetDefinition[]) => {
        setBusy(true);
        onBusyChange?.(true);
        setError('');
        try {
            const p = await client.command<ProjectSnapshot>('workspace.apply', { action: 'store-record', name: 'selection-sets', text: JSON.stringify(next) }, current.current.context);
            current.current = p;
            await onProject(p);
            setSets(next);
        }
        catch (e) {
            setError((e as Error).message);
        }
        finally {
            setBusy(false);
            onBusyChange?.(false);
        }
    };
    const selected = sets[picked], existing = new Set(project.entities.map(e => e.ref.entityId)), missing = selected?.ids.filter(id => !existing.has(id)) || [];
    return <section aria-label="Saved object selections"><label className="field">{t("Selection set")}<select aria-label="Native selection set" value={picked} onChange={e => { const i = Number(e.target.value); setPicked(i); setName(sets[i]?.name || ''); }}><option value="-1">{t("Choose\u2026")}</option>{sets.map((s, i) => <option key={i} value={i}>{s.name} · {s.ids.length} {t("objects")}</option>)}</select></label><label className="field">{t("Name")}<input aria-label="Native selection set name" value={name} onChange={e => setName(e.target.value)}/></label><div className="native-actions"><Button disabled={busy || !name.trim() || !project.selection.length || sets.some(s => s.name === name.trim())} onClick={() => void store([...sets, { name: name.trim(), ids: project.selection.map(s => s.entityId) }])}>{t("Store current selection")}</Button><Button disabled={busy || !selected} onClick={() => {
            onSelect(selected.ids.filter(id => existing.has(id)));
            if (missing.length)
                setError(missing.length + ' original objects are missing. No replacement objects were guessed.');
        }}>{t("Restore selection")}</Button><Button disabled={busy || !selected || !name.trim()} onClick={() => void store(sets.map((s, i) => i === picked ? { ...s, name: name.trim() } : s))}>{t("Rename set")}</Button><Button disabled={busy || !selected} onClick={() => { void store(sets.filter((_, i) => i !== picked)); setPicked(-1); }}>{t("Delete set")}</Button></div>{missing.length > 0 && <p>{missing.length} {t("saved objects are no longer in this scenario.")}</p>}{error && <p role="alert">{error}</p>}</section>;
}
