"""Explicit frozen-input replay and reversible run-list lifecycle.

Replay trusts this installation's engine and runner, never executable code from
an imported study. Raw parent artifacts remain immutable and are never reused as
outputs. Hiding a run retains its evidence in the portable study.
"""
from dataclasses import asdict,replace
from pathlib import Path
import copy,json,os,shutil,uuid,xml.etree.ElementTree as ET
from .contracts import ArtifactRecord,EditCommand,JobState,ProcessStage,ValidationError
from .execution import _hash,_now,_write_json,verify_snapshot,_expected
from .native_recovery import load_snapshot
from .native_study import ensure


def visibility(service,did,job_id,mode):
 if mode not in ('visible','archived','removed'):raise ValidationError('Unknown run-list state')
 study=ensure(service,did);doc=service.documents[did];job=service.jobs.get(job_id)
 if not job or job['dto']['capture']['context']['projectId']!=doc.project_id:raise ValidationError('The run does not belong to this study')
 if service.job(job_id)['state'] not in ('succeeded','failed','cancelled','interrupted'):raise ValidationError('Cancel or finish the run before changing its list state')
 def refers(value):
  if isinstance(value,dict):return any(refers(v) for v in value.values())
  if isinstance(value,list):return any(refers(v) for v in value)
  return value==job_id
 if mode=='removed' and refers(study.comparisons+study.reports):raise ValidationError('This run is used by a saved comparison or report. Archive it or revise those definitions before removing it from the list.')
 before=copy.deepcopy(study.run_visibility);after={**before,job_id:mode}
 doc.commands.execute(EditCommand('Change run list visibility',lambda:setattr(study,'run_visibility',after),lambda:setattr(study,'run_visibility',before)))


def captured_retry(service,did,parent_id):
 old=service.jobs.get(parent_id);doc=service.documents[did]
 if not old or old['dto']['capture']['context']['projectId']!=doc.project_id:raise ValidationError('The run does not belong to this study')
 if service.job(parent_id)['state'] not in ('succeeded','failed','cancelled','interrupted'):raise ValidationError('Finish or cancel the parent run before retrying')
 source=old.get('snapshot') or load_snapshot(old['directory']);verify_snapshot(source)
 if old['method'].get('methodId')in('coherent_direct','coherent_early'):
  from .native_direct import submit,sha
  worker='early_kernel.py'if old['method']['methodId']=='coherent_early'else'direct_kernel.py'
  if worker=='early_kernel.py'and sha(Path(__file__).with_name('direct_kernel.py'))!=sha(source.directory/'direct_kernel.py'):raise ValidationError('The installed direct pressure dependency differs from the frozen early capture')
  if sha(Path(__file__).with_name(worker))!=source.executable_sha256:raise ValidationError('The installed direct kernel differs from this capture. Run current inputs explicitly.')
  return submit(service,did,captured=old)
 if _expected(ET.parse(source.directory/'config.xml').getroot(),source.method_id)!=source.expected_outputs:raise ValidationError('Captured output paths disagree with the verified configuration; replay is unavailable')
 executable=service.engine if source.method_id=='spps' else service.engine.parent.parent/'ctr/classicalTheory' if source.method_id=='ctr' else None
 if executable is None or not executable.is_file() or _hash(executable)!=source.executable_sha256:raise ValidationError('The installed engine differs from this capture. Use Run current setup instead; imported executable code is never replayed.')
 run_id=str(uuid.uuid4());directory=service.storage/'runs'/run_id;directory.mkdir(parents=True)
 try:
  for record in source.artifacts:
   if record.relative_path=='snapshot.json':continue
   target=directory/record.relative_path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((source.directory/record.relative_path).read_bytes())
  engine=directory/source.executable.relative_to(source.directory);shutil.copyfile(executable,engine);engine.chmod(0o755)
  # The wrapper is installation-owned Python code, even for an imported capture.
  shutil.copyfile(Path(__file__).with_name('process_runner.py'),directory/'process_runner.py')
  config=ET.parse(directory/'config.xml');config.getroot().set('workingdirectory',str(directory)+os.sep);config.write(directory/'config.xml',encoding='utf-8',xml_declaration=True)
  created=_now();artifacts=tuple(ArtifactRecord(p.relative_to(directory).as_posix(),_hash(p),p.stat().st_size) for p in sorted(directory.rglob('*')) if p.is_file())
  manifest=json.loads((source.directory/'snapshot.json').read_text());manifest.update(run_id=run_id,created_at=created,original_executable=str(executable),artifacts=[asdict(a) for a in artifacts],recipe='captured-input-retry',parent_run_id=parent_id)
  _write_json(directory/'snapshot.json',manifest);path=directory/'snapshot.json';artifacts+=(ArtifactRecord(path.name,_hash(path),path.stat().st_size),)
  snapshot=replace(source,run_id=run_id,directory=directory,executable=engine,artifacts=artifacts,created_at=created,provenance='Explicit captured-input retry')
  verify_snapshot(snapshot)
  for record in artifacts:
   path=directory/record.relative_path;path.chmod(path.stat().st_mode&~0o222)
  capture=copy.deepcopy(old['dto']['capture']);capture['runId']=run_id;capture['artifacts']=[service.asset(directory/a.relative_path,'engine_input') for a in artifacts]
  capture['provenance']=service.provenance(hashes=[snapshot.executable_sha256],notes=['Explicit retry of '+parent_id+' using its frozen physical inputs and mesh. The currently installed matching engine and trusted runner are used. Current scenario inputs are unchanged.'])
  dto={'jobId':run_id,'runId':run_id,'state':'queued','sequence':0,'capture':capture,'progress':None,'message':'Queued with captured inputs','datasetIds':[],'failureCode':None,'parentJobId':parent_id}
  job={'dto':dto,'directory':directory,'snapshot':snapshot,'method':copy.deepcopy(old['method']),'receiverMap':copy.deepcopy(old['receiverMap']),'receivers':copy.deepcopy(old['receivers'])}
  service.jobs[run_id]=job;service._persist_job(job);service.supervisor.submit(snapshot,(ProcessStage(JobState.RUNNING,(str(engine),str(directory/'config.xml')),snapshot.expected_outputs),));ensure(service,did).run_version+=1;service.emit('job.changed',dto);return copy.deepcopy(dto)
 except BaseException:
  if run_id not in service.jobs:shutil.rmtree(directory,ignore_errors=True)
  raise
