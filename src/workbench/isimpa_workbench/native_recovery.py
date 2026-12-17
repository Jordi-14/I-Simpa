"""Recover managed documents/runs; never relaunch a previously accepted job."""
import copy
import json
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET

from .contracts import ArtifactRecord, RunSnapshot, JobState, ProcessStage, ValidationError
from .execution import _hash, verify_snapshot, process_command_matches
from .model import ProjectDocument
from .wire_contract import validate, ProtocolError
from .job_progress import native_progress


def load_snapshot(directory):
    m=json.loads((directory/'snapshot.json').read_text())
    artifacts=tuple(ArtifactRecord(**a) for a in m['artifacts'])
    manifest=directory/'snapshot.json'
    if not any(a.relative_path=='snapshot.json' for a in artifacts):
        artifacts+=(ArtifactRecord('snapshot.json',_hash(manifest),manifest.stat().st_size),)
    snapshot=RunSnapshot(m['run_id'],m['project_id'],m['scenario_id'],directory,m['method_id'],
                         directory/m['executable'],m['executable_sha256'],artifacts,
                         tuple(m['expected_outputs']),m['created_at'],'recovered captured inputs',m['runtime_identity'])
    verify_snapshot(snapshot)
    return snapshot


def runner_command_matches(snapshot,process,status,observed,processes):
    if process_command_matches(observed,process['command']):return True
    # A framework launcher can exec a different interpreter binary on macOS.
    # Bind this specific durable runner through its nonce, PID, captured script,
    # exact request arguments and independently observed native child instead
    # of accepting arbitrary executable-name similarities.
    try:
        filename=process['statusFile']
        if not filename.endswith('.status.json') or Path(filename).name!=filename:return False
        request_path=snapshot.directory/'logs'/(filename[:-len('.status.json')]+'.json')
        request=json.loads(request_path.read_text())
        expected=[str(snapshot.executable),str(snapshot.directory/'config.xml')]
        if snapshot.method_id in('coherent_direct','coherent_early'):
            import sys
            expected=[sys.executable,'-B',str(snapshot.executable),str(snapshot.directory/'direct-input.json')]
        # A macOS framework launcher becomes its signed framework interpreter.
        # The native child can already have exited while the durable wrapper is
        # waiting to write its receipt. Bind the exact trusted interpreter,
        # installed wrapper bytes, captured request, PID and nonce in that gap.
        import sys
        interpreters={str(Path(sys.executable)),str(Path(sys.executable).resolve())}
        if sys.platform=='darwin':
            for prefix in {sys.prefix,sys.base_prefix}:
                framework=Path(prefix)/'Resources/Python.app/Contents/MacOS/Python'
                if framework.is_file():interpreters.update((str(framework),str(framework.resolve())))
        trusted_wrapper=(_hash(snapshot.directory/'process_runner.py')==_hash(Path(__file__).with_name('process_runner.py'))
                         and any(observed==' '.join([exe,'-B',str(snapshot.directory/'process_runner.py'),str(request_path)])for exe in interpreters))
        return (status.get('nonce')==process['nonce']==request.get('nonce')
                and status.get('runnerPid')==process['pid']
                and request.get('argv')==expected
                and request.get('directory')==str(snapshot.directory)
                and (trusted_wrapper or (observed.endswith(' '+str(snapshot.directory/'process_runner.py')+' '+str(request_path))
                and (status.get('nativePid'),' '.join(expected)) in processes)))
    except (OSError,ValueError,KeyError):return False



def recovery_run_order(storage,item):
    """Append recovered native runs chronologically, never by random UUID."""
    run_id,record=item
    try:
        stamp=json.loads((storage/'runs'/run_id/'snapshot.json').read_text()).get('created_at')
        if not isinstance(stamp,str) or not stamp:raise ValueError('Missing creation time')
        return (stamp,run_id)
    except (OSError,ValueError,TypeError):
        return ('\uffff',run_id)

def recover(service):
    from .native_service import identity,reference
    warnings=[]
    receipt_path=service.storage/'command-receipts.json'
    try:old_receipts=json.loads(receipt_path.read_text())
    except (OSError,ValueError):old_receipts={}
    records={}
    for r in old_receipts.values():
        reply=r.get('reply',{})
        if reply.get('op')=='job.submit' and reply.get('status')=='ok':
            dto=reply['result'];records[dto['runId']]={'dto':dto}
    for path in (service.storage/'runs').glob('*/native-job.json'):
        try:
            record=json.loads(path.read_text());records[record['dto']['runId']]=record
        except (OSError,ValueError,KeyError):warnings.append('A saved run registry could not be read.')
    for path in service.storage.glob('uploads/*/*'):
        if path.suffix.lower() in ('.proj','.isimpa','.dxf','.csv','.txt','.xhn'):service.asset(path,'project_original' if path.suffix.lower() in ('.proj','.isimpa') else 'resource_bundle')
    for path in (service.storage/'exports').rglob('*'):
        if path.suffix.lower() in ('.proj','.isimpa'):service.asset(path,'saved_copy')
    checkpoint_loaded=False
    if (service.storage/'checkpoints/latest.json').exists():
        try:
            from .checkpoints import load
            doc,base,name=load(service);did=identity();service.documents[did]=doc;service.revisions[did]=0;service.selection_revision[did]=0;service.origins[did]=service.asset(base,'project_original',name);service.active_document_id=did;service.restore_runs(doc);checkpoint_loaded=True
        except Exception as error:warnings.append('Working checkpoint recovery failed: '+str(error))
    recovery=None if checkpoint_loaded else service.storage/'document-recovery.proj'
    if not checkpoint_loaded and not recovery.exists():
        candidates=sorted(service.storage.glob('preparing/*.proj'),key=lambda p:p.stat().st_mtime)
        recovery=candidates[-1] if candidates else None
    if recovery:
        try:
            doc=ProjectDocument.open(recovery);did=identity();service.documents[did]=doc
            service.revisions[did]=0;service.selection_revision[did]=0
            origin_name=recovery.name
            try:origin_name=json.loads((service.storage/'document-recovery.json').read_text())['originalName']
            except (OSError,ValueError,KeyError):
                snapshots=[r.get('reply',{}).get('result',{}) for r in old_receipts.values()]
                snapshots=[s for s in snapshots if isinstance(s,dict) and s.get('context',{}).get('projectId')==doc.project_id and 'original' in s]
                if snapshots:origin_name=max(snapshots,key=lambda s:s['context']['revision'])['original']['name']
            service.origins[did]=service.asset(recovery,'project_original',origin_name);service.active_document_id=did
            service.restore_runs(doc)
        except Exception as error:warnings.append('Working copy recovery failed: '+str(error))
    processes=[]
    try:
        result=subprocess.run(['ps','-ax','-o','pid=,command='],capture_output=True,text=True,timeout=5)
        processes=[(int(p[0]),p[1]) for line in result.stdout.splitlines() if len(p:=line.strip().split(maxsplit=1))==2]
    except (OSError,ValueError,subprocess.SubprocessError):pass
    pending=[]
    for run_id,record in sorted(records.items(),key=lambda item:recovery_run_order(service.storage,item)):
        if run_id in service.jobs:continue
        directory=service.storage/'runs'/run_id
        try:
            dto=copy.deepcopy(record['dto']);validate(dto,'Job');snapshot=load_snapshot(directory)
            if snapshot.project_id!=dto['capture']['context']['projectId']:raise ValueError('Run/project identity mismatch')
            config=ET.parse(directory/'config.xml').getroot();mapping=json.loads((directory/'entity-map.json').read_text())
            receivers={mapping['point_receivers'][n.get('id')]:[float(n.get(a)) for a in 'xyz'] for n in config.findall('recepteursp/recepteur_ponctuel')}
            j={'dto':dto,'directory':directory,'snapshot':snapshot,'method':dto['capture']['effectiveMethods'][0],
               'receiverMap':mapping['point_receivers'],'receivers':receivers}
            service.jobs[run_id]=j
            saved_dataset_ids = list(dto['datasetIds'])
            dto['progress']=native_progress(directory,dto.get('progress'));dto['datasetIds']=[]
            state=json.loads((directory/'job.json').read_text())
            # The runner can exit successfully while output adoption fails.
            # Its execution receipt must not overwrite that persisted reader
            # failure and cause the corrupt output to be imported again.
            if not (dto['state']=='failed' and dto.get('failureCode')=='reader_invalid'):
                dto['state']=state['state'];dto['message']=state['message']
            if (dto['state']=='succeeded' or dto['state']=='interrupted' and dto.get('failureCode')=='exit_status_unverified') and (directory/'outputs.json').is_file():
                j['restoring']=True
                try:
                    from .native_dataset_store import verify_retained_outputs
                    verify_retained_outputs(directory)
                    if saved_dataset_ids:
                        j['results_pending'] = True
                        dto['datasetIds'] = saved_dataset_ids
                    else:
                        service.read_results(j)
                        dto['datasetIds'] = j['readyIds']
                except (ValidationError,ProtocolError,OSError,ValueError) as error:
                    dto['state']='failed';dto['failureCode']='reader_invalid'
                    dto['message']='Result adoption failed during recovery: '+str(error)
                    dto['datasetIds']=[]
                dto['progress'] = 1. if dto['state']=='succeeded' else native_progress(directory,dto.get('progress'))
                j['imported']=True
            elif dto['state'] in ('cancelled','failed','interrupted'):
                j['imported']=True
            elif dto['state']=='queued' and not list((directory/'logs').glob('*-process.json')) and not list((directory/'logs').glob('*runner*')) and not any((directory/name).exists() for name in snapshot.expected_outputs):
                # This accepted snapshot has never started. Defer submission
                # until all existing runners are attached, preserving serial
                # execution and the original run ID rather than retrying it.
                pending.append((j,snapshot))
            else:
                attached=False
                for path in sorted((directory/'logs').glob('*-process.json')):
                    process=json.loads(path.read_text());status_path=directory/'logs'/process['statusFile']
                    try:status=json.loads(status_path.read_text())
                    except (OSError,ValueError):status={}
                    if not status:
                        deadline = time.monotonic() + 1.0
                        while not status and time.monotonic() < deadline:
                            time.sleep(.02)
                            try:status=json.loads(status_path.read_text())
                            except (OSError,ValueError):pass
                        if status:
                            observed_processes=subprocess.run(['ps','-ax','-o','pid=,command='],capture_output=True,text=True,timeout=5)
                            processes=[(int(p[0]),p[1]) for line in observed_processes.stdout.splitlines() if len(p:=line.strip().split(maxsplit=1))==2]
                    if status.get('nonce')==process['nonce'] and type(status.get('returnCode')) is int:
                        service.supervisor.adopt_completed(snapshot,status['returnCode']);attached=True;break
                    observed=next((command for pid,command in processes if pid==process['pid'] and runner_command_matches(snapshot,process,status,command,processes)),None)
                    if observed:
                        old_note='Reconnected legacy process: progress is observed; an exit receipt was not available from its original controller.'
                        notes=dto['capture']['provenance']['notes']
                        if old_note in notes:notes[notes.index(old_note)]='Reconnected to the nonce-verified durable runner; its exit receipt will establish final completion.'
                        try:service.supervisor.attach(snapshot,process['pid'],observed,status_path,process['nonce'])
                        except Exception:
                            # The verified runner can finish between ps and attach.
                            # Its nonce-bound exit receipt wins over stale liveness.
                            latest=json.loads(status_path.read_text())if status_path.is_file()else{}
                            if latest.get('nonce')==process['nonce']and type(latest.get('returnCode'))is int:service.supervisor.adopt_completed(snapshot,latest['returnCode'])
                            else:raise
                        attached=True;break
                if not attached:
                    expected=str(snapshot.executable)+' '+str(directory/'config.xml')
                    pid=next((pid for pid,cmd in processes if cmd==expected),None)
                    if pid:
                        service.supervisor.attach(snapshot,pid,expected)
                        dto['capture']['provenance']['notes'].append('Reconnected legacy process: progress is observed; an exit receipt was not available from its original controller.')
                        attached=True
                if not attached:
                    dto['state']='interrupted';dto['message']='Previous controller stopped; no active verified process found. Partial outputs retained.';j['imported']=True
                else:dto['state']=service.supervisor.state(run_id).value;dto['message']='Reconnected to the existing calculation; reading native progress.'
            # Re-register immutable captured assets, not client filesystem paths.
            for asset in dto['capture']['artifacts']:
                candidates=[directory/a.relative_path for a in snapshot.artifacts if Path(a.relative_path).name==asset['name'] and a.sha256==asset['sha256']]
                if candidates:service.assets[asset['assetId']]=candidates[0]
            service._persist_job(j)
        except Exception as error:
            service.jobs.pop(run_id,None);warnings.append('Run '+run_id+' recovery failed: '+str(error))
    for job,snapshot in sorted(pending,key=lambda item:item[1].created_at):
        try:
            if snapshot.method_id in('coherent_direct','coherent_early') and _hash(Path(__file__).with_name('early_kernel.py'if snapshot.method_id=='coherent_early'else'direct_kernel.py'))!=snapshot.executable_sha256:
                raise ValueError('The queued direct kernel differs from the trusted installed version; it will not be executed')
            if snapshot.method_id=='coherent_early'and _hash(Path(__file__).with_name('direct_kernel.py'))!=_hash(snapshot.directory/'direct_kernel.py'):raise ValueError('Queued early pressure dependency differs from trusted installation')
            stage=ProcessStage(JobState.RUNNING,(str(snapshot.executable),str(snapshot.directory/('direct-input.json'if snapshot.method_id in('coherent_direct','coherent_early')else'config.xml'))),snapshot.expected_outputs,python=snapshot.method_id in('coherent_direct','coherent_early'))
            service.supervisor.submit(snapshot,(stage,))
            job['dto']['message']='Restored queued calculation; waiting for the active run.'
            service._persist_job(job)
        except Exception as error:
            job['dto']['state']='interrupted';job['dto']['message']='Queued calculation could not be restored: '+str(error);job['imported']=True
            service._persist_job(job)
    service.recovery_warnings=warnings
