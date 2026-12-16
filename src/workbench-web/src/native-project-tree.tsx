import {nativeGroupColor} from './native-surface-presentation';
import {t} from './native-i18n';
import React, { useState } from 'react';
import type { ProjectSnapshot } from './native-client';
import { Icon, type IconName } from './components';
import { objectSelectionIntent, type SelectionIntent } from './selection-gestures';
type Item = ProjectSnapshot['entities'][number];
export function NativeProjectTree({ project, busy, onSelect, hiddenIds, onVisibility, onCreate, onCreateRoom, onCreateFitting, onSourceMenu, onGroup, onUnavailable, colorBy }: {
    project: ProjectSnapshot;
    busy: boolean;
    hiddenIds: string[];
    onVisibility: (ids: string[], visible: boolean) => void;
    onSelect: (ids: string[], intent: SelectionIntent) => void;
    onUnavailable: (message: string) => void;
    onSourceMenu?:(event:React.MouseEvent<HTMLButtonElement>)=>void;
    colorBy?:string;
    onGroup?:(ids:string[],path:string)=>void;
    onCreateRoom?:()=>void;
    onCreateFitting?:()=>void;
    onCreate?: (kind: 'source' | 'point_receiver' | 'surface_receiver') => void;
}) {
    const [search, setSearch] = useState(''), [expanded, setExpanded] = useState(['Surfaces', 'Sources', 'Receivers', 'Mapping surfaces', 'Fitting zones', 'Acoustic volumes', 'Project settings']);
    const match = (e: Item) => (e.label + ' ' + (e.groupPath || '')).toLowerCase().includes(search.toLowerCase());
    const toggle = (label: string) => setExpanded(old => old.includes(label) ? old.filter(x => x !== label) : [...old, label]);
    const selected = (id: string) => project.selection.some(s => s.entityId === id);
    const choose = (ids: string[], event: React.MouseEvent) => { if (busy) return; onSelect(ids, objectSelectionIntent(ids, project.selection.map(s => s.entityId), event)); };
    const navigateTree=(event:React.KeyboardEvent<HTMLDivElement>)=>{
        const target=event.target as HTMLElement;if(!target.matches('button')||!['ArrowDown','ArrowUp','ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
        event.preventDefault();const root=event.currentTarget,items=[...root.querySelectorAll<HTMLButtonElement>('.tree-object,[data-native-category]')].filter(e=>!e.disabled),index=items.indexOf(target as HTMLButtonElement);
        if(event.key==='ArrowRight'||event.key==='ArrowLeft'){
            const row=target.closest('.tree-item,.category-header'),toggle=row?.querySelector<HTMLButtonElement>('button[aria-label^="'+(event.key==='ArrowRight'?'Expand ':'Collapse ')+'"]');toggle?.click();return;
        }
        const next=event.key==='Home'?0:event.key==='End'?items.length-1:Math.max(0,Math.min(items.length-1,index+(event.key==='ArrowDown'?1:-1)));items[next]?.focus();const id=items[next]?.dataset.nativeEntity;if(id&&!busy&&!event.metaKey&&!event.ctrlKey&&!event.shiftKey)onSelect([id],'replace');
    };
    const eye = (items: Item[], label: string) => { if (!items.length || items.some(e => !['surface', 'source', 'point_receiver', 'surface_receiver'].includes(e.ref.kind)))
        return null; const ids = items.map(e => e.ref.entityId), hidden = ids.every(id => hiddenIds.includes(id)); return <button className="tree-eye" aria-label={(hidden ? 'Show ' : 'Hide ') + label} onClick={() => onVisibility(ids, hidden)}><Icon name={hidden ? 'hidden' : 'eye'} size={13}/></button>; };
    const drag=(event:React.DragEvent,ids:string[])=>{if(!busy)event.dataTransfer.setData('application/x-isimpa-objects',JSON.stringify(ids))};
    const drop=(event:React.DragEvent,path:string,kind:string)=>{event.preventDefault();if(busy)return;try{const ids=JSON.parse(event.dataTransfer.getData('application/x-isimpa-objects'));if(!Array.isArray(ids)||!ids.length||ids.some(id=>!project.entities.some(e=>e.ref.entityId===id&&e.ref.kind===kind)))throw Error('Drop objects onto a group of the same type.');onGroup?.(ids,path)}catch(e){onUnavailable(String(e))}};
    const rows = (items: Item[], icon: IconName, depth: number, scope: string, path = ''): React.ReactNode => {
        const groups = new Map<string, Item[]>(), leaves: Item[] = [];
        for (const item of items) {
            const parts = (item.groupPath || '').split(' / ').filter(Boolean), prefix = path ? path.split(' / ').length : 0, key = parts[prefix];
            if (key)
                groups.set(key, [...(groups.get(key) || []), item]);
            else
                leaves.push(item);
        }
        const kind = ({ 'Surfaces': 'surface', 'Sources': 'source', 'Point receivers': 'point_receiver', 'Mapping surfaces': 'surface_receiver', 'Fitting zones': 'fitting_zone', 'Acoustic volumes': 'volume' } as Record<string, string>)[scope];
        for (const entry of project.treeGroups || []) {
            if (entry.kind !== kind || search && !entry.path.toLowerCase().includes(search.toLowerCase()) || path && !entry.path.startsWith(path + ' / '))
                continue;
            const parts = entry.path.split(' / '), key = parts[path ? path.split(' / ').length : 0];
            if (key && !groups.has(key))
                groups.set(key, []);
        }
        return <>{[...groups].map(([label, children]) => { const full = path ? path + ' / ' + label : label, key = scope + ':' + full, open = !!search || expanded.includes(key), allSelected = children.length > 0 && children.every(e => selected(e.ref.entityId)); return <React.Fragment key={key}><div className={'tree-item ' + (allSelected ? 'selected' : '')} style={{ paddingLeft: 8 + depth * 13 }}><button aria-label={(open ? 'Collapse ' : 'Expand ') + full} onClick={() => toggle(key)}><Icon name={open ? 'down' : 'right'} size={13}/></button><button className="tree-object" data-native-group={full} draggable={!busy&&!!children.length} onDragStart={e=>drag(e,children.map(x=>x.ref.entityId))} onDragOver={e=>{if(e.dataTransfer.types.includes('application/x-isimpa-objects'))e.preventDefault()}} onDrop={e=>drop(e,full,kind)} aria-disabled={busy} onClick={e => choose(children.map(e => e.ref.entityId), e)}>{colorBy==='group'&&scope==='Surfaces'?<span className="group-swatch" style={{background:project.groupColors?.find(g=>g.path===full)?.color||nativeGroupColor(full)}}/>:<Icon name={icon} size={14}/>}<span>{label}</span><small>{children.length}</small></button>{eye(children, full)}</div>{open && rows(children, icon, depth + 1, scope, full)}</React.Fragment>; })}{leaves.map(e => <div key={e.ref.entityId} className={'tree-item ' + (selected(e.ref.entityId) ? 'selected ' : '') + (hiddenIds.includes(e.ref.entityId) ? 'muted-object' : '')} style={{ paddingLeft: 20 + depth * 13 }}><button className="tree-object" data-native-entity={e.ref.entityId} draggable={!busy} onDragStart={event=>drag(event,selected(e.ref.entityId)?project.selection.map(r=>r.entityId):[e.ref.entityId])} aria-disabled={busy} title={e.label} onClick={event => choose([e.ref.entityId], event)}><Icon name={icon} size={14}/><span>{e.label}</span></button>{eye([e], e.label)}</div>)}</>;
    };
    const category = (label: string, icon: IconName, kinds: string[], depth = 0, children?: React.ReactNode) => {
        const all = project.entities.filter(e => kinds.includes(e.ref.kind)), items = all.filter(match), open = !!search || expanded.includes(label);
        if (search && !items.length)
            return null;
        return <section className={'model-category depth-' + depth} key={label}><div className="category-header" style={{ paddingLeft: 8 + depth * 13 }}><button aria-label={(open ? 'Collapse ' : 'Expand ') + label} onClick={() => toggle(label)}><Icon name={open ? 'down' : 'right'} size={13}/></button><button data-native-category={label} onContextMenu={e=>{if(label==='Sources'){e.preventDefault();onSourceMenu?.(e)}}} aria-disabled={busy} onClick={e => choose(items.map(e => e.ref.entityId), e)}><Icon name={icon} size={15}/><strong>{t(label)}</strong><small>{all.length}</small></button>{onCreate && ['Sources', 'Point receivers', 'Mapping surfaces'].includes(label) && <button disabled={busy || project.readOnly} aria-label={'Create ' + label.toLowerCase()} onClick={() => onCreate(({ Sources: 'source', 'Point receivers': 'point_receiver', 'Mapping surfaces': 'surface_receiver' } as const)[label as 'Sources' | 'Point receivers' | 'Mapping surfaces'])}><Icon name="plus" size={13}/></button>}{label==='Surfaces'&&onCreateRoom&&<button disabled={busy||project.readOnly||!!project.geometry} aria-label="Create rectangular room" onClick={onCreateRoom}><Icon name="plus" size={13}/></button>}{label==='Fitting zones'&&onCreateFitting&&<button disabled={busy||project.readOnly} aria-label="Create fitting zone" onClick={onCreateFitting}><Icon name="plus" size={13}/></button>}{label !== 'Receivers' && eye(items, label)}</div>{open && (children || rows(items, icon, depth, label))}</section>;
    };
    return <><div className="object-search"><Icon name="search"/><input aria-label="Find native object" placeholder="Find an object, group or receiver" value={search} onChange={e => setSearch(e.target.value)}/></div><div className="object-tree" role="tree" aria-label="Project structure" onKeyDown={navigateTree}>{category('Surfaces', 'layers', ['surface'])}{category('Sources', 'source', ['source'])}{category('Receivers', 'receiver', ['point_receiver', 'surface_receiver'], 0, <>{category('Point receivers', 'receiver', ['point_receiver'], 1)}{category('Mapping surfaces', 'array', ['surface_receiver'], 1)}</>)}{category('Fitting zones', 'box', ['fitting_zone'])}{category('Acoustic volumes', 'box', ['volume'])}{category('Project settings', 'properties', ['other'])}</div><div className="tree-foot"><Icon name="box" size={22}/><div><strong>{project.name}</strong><small>{t("Native project \u00B7 Z up \u00B7 m")}</small></div></div></>;
}
