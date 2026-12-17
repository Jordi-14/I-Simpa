import React, {useEffect, useState} from 'react';
import type {NativeClient, ProjectSnapshot, MethodCapability} from './native-client';
import type {WorkspaceReport, ModelChecks, ModelFinding} from './native-contract.generated';
import {LifecycleModal} from './lifecycle-ui';
import {Button} from './components';
import './native-model-checks.css';

type Edges = [number, number, number][][];
export function NativeModelChecks({client, project, onProject, onSelect, onHighlight, onClose, locked = false}: {
 client: NativeClient; project: ProjectSnapshot;
 onProject: (project: ProjectSnapshot) => Promise<void>;
 locked?: boolean;
 onSelect: (ids: string[]) => Promise<boolean>; onHighlight: (edges: Edges) => void; onClose: () => void;
}) {
 const [checks, setChecks] = useState<ModelChecks | null>(null), [error, setError] = useState(''), [busy, setBusy] = useState(false);
 const [methods, setMethods] = useState<MethodCapability[]>([]);
 const [spaceNames, setSpaceNames] = useState<Record<string,string>>({});
 const [filter, setFilter] = useState<'all' | 'error' | 'warning'>('all');
 useEffect(() => {
  let live = true; setChecks(null); setError('');
  Promise.all([client.command<WorkspaceReport>('workspace.query', {area: 'model-checks'}, project.context), client.command<MethodCapability[]>('engine.list', {}, project.context), client.command<WorkspaceReport>('workspace.query', {area: 'spaces'}, project.context)])
   .then(([report, capabilities, spaces]) => {if (live) {setChecks(report.modelChecks || null); setMethods(capabilities); setSpaceNames(Object.fromEntries(spaces.rows.map(s => [s.id,s.label])))}})
   .catch(e => {if (live) setError(String(e))});
  return () => {live = false};
 }, [client, project.context.documentId, project.context.revision]);
 const errors = checks?.findings.filter(f => f.severity === 'error').length || 0;
 const warnings = checks?.findings.filter(f => f.severity === 'warning').length || 0;
 const locate = async (finding: ModelFinding) => {
  setBusy(true); setError('');
  try {
   if (await onSelect(finding.entityIds)) {onHighlight(finding.edgesM as Edges); onClose()}
   else setError('Finish the pending operation or apply/discard editor changes before locating this item.');
  } catch (e) {setError(String(e))} finally {setBusy(false)}
 };
 const setRole = async (id: string, role: string) => {
  setBusy(true); setError('');
  try {await onProject(await client.command<ProjectSnapshot>('workspace.apply', {action: 'boundary-role', ids: [id], name: role}, project.context))}
  catch (e) {setError(String(e))} finally {setBusy(false)}
 };
 return <LifecycleModal title="Check model" onClose={onClose} busy={busy || locked}>
  {error && <p role="alert">{error}</p>}
  {!checks && !error && <p role="status">Checking geometry and acoustic objects…</p>}
  {checks && <div className="native-model-checks">
   <div className="native-check-summary" role="status">
    <strong>{errors ? `${errors} errors` : 'No errors found'}</strong>
    <span>{warnings} warnings · {checks.spaceCount} air {checks.spaceCount === 1 ? 'space' : 'spaces'} · {checks.airVolumeM3.toLocaleString('en-GB', {maximumFractionDigits: 2})} m³</span>
    <Button onClick={() => onHighlight([])}>Clear highlights</Button>
   </div>
   {checks.findings.length > 6 && <div className="native-check-filter" role="group" aria-label="Filter model findings">
    {(['all', 'error', 'warning'] as const).map(f => <Button key={f} className={filter === f ? 'active' : ''} onClick={() => setFilter(f)}>{f === 'all' ? 'All' : f === 'error' ? 'Errors' : 'Warnings'}</Button>)}
   </div>}
   <div className="native-check-findings">
    {checks.findings.filter(f => filter === 'all' || f.severity === filter).map(f => <div key={f.id} className={'native-check-finding ' + f.severity} data-finding-code={f.code}>
     <span><strong>{f.severity === 'error' ? 'Error' : 'Review'}</strong> {f.message}</span>
     {!!f.entityIds.length && <Button disabled={busy || locked} onClick={() => void locate(f)}>Locate</Button>}
    </div>)}

   </div>
   <details className="native-boundary-roles"><summary>Air spaces and solid boundaries · {checks.boundaries.length}</summary>
    <p className="micro">Nested closed boundaries default to solid obstacles. Choose enclosed air for a separate room or cavity. Changes affect room estimates and future meshes; Undo restores the previous role.</p>
    <div className="native-boundary-head" aria-hidden="true"><span>Boundary</span><span>Shell volume</span><span>Role</span></div>
    {checks.boundaries.map((boundary,index) => <div className="native-boundary-row" key={boundary.id}>
     <Button disabled={busy || locked} onClick={() => void locate({id: boundary.id, code: 'boundary', severity: 'warning', message: '', entityIds: boundary.entityIds, edgesM: []})}>{spaceNames[boundary.id] || 'Solid obstacle ' + (index + 1)}</Button>
     <span>{boundary.shellVolumeM3.toLocaleString('en-GB', {maximumFractionDigits: 3})} m³</span>
     <label className="field"><span className="sr-only">Boundary role</span><select aria-label={'Boundary role ' + boundary.id} value={boundary.override} disabled={busy || locked || project.readOnly} onChange={e => void setRole(boundary.id, e.target.value)}>
      <option value="auto">Automatic · {boundary.role === 'air' ? 'air' : 'solid'}</option><option value="air">Enclosed air</option><option value="solid">Solid obstacle</option>
     </select></label>
    </div>)}
    {checks.retiredBoundaryRoleIds.map(id => <div className="native-boundary-row" key={id}><span>Retired boundary role</span><Button disabled={busy || locked || project.readOnly} onClick={() => void setRole(id, 'auto')}>Clear retired role</Button></div>)}
   </details>
   <details><summary>Calculation availability</summary>{methods.map(m => <p key={m.capabilityId}>{m.label}: {m.availability === 'available' ? 'Available' : m.reason || m.availability}</p>)}{project.warnings.map((w,i) => <p key={i}>{w}</p>)}</details>
   <p className="micro">Read-only geometry checks. Other intersections and mesh suitability are checked during native preparation.</p>
  </div>}
 </LifecycleModal>;
}
