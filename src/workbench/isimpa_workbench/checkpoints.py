"""Atomic input checkpoints over immutable, hash-verified base assets.

Only changed XML/assets are rewritten per edit; large archived runs are not
recompressed. Portable .isimpa saves still contain the complete study.
"""
from pathlib import Path
import hashlib,json,os,time
from .contracts import ValidationError
from .model import ProjectDocument

def sha(data):return hashlib.sha256(data).hexdigest()
def atomic(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.tmp')
 with tmp.open('wb') as stream:
  stream.write(data);stream.flush();os.fsync(stream.fileno())
 os.replace(tmp,path)
def obj(storage,data):
 key=sha(data);path=storage/'checkpoints/objects'/key
 if not path.exists():atomic(path,data)
 return {'sha256':key,'bytes':len(data)}
def get(storage,ref):
 key=ref.get('sha256','')
 if len(key)!=64 or any(c not in '0123456789abcdef' for c in key):raise ValidationError('Invalid checkpoint object identity')
 data=(storage/'checkpoints/objects'/key).read_bytes()
 if len(data)!=ref['bytes'] or sha(data)!=key:raise ValidationError('Checkpoint object integrity mismatch')
 return data

def prune_unreferenced(storage,protected=()):
 """Collect only internal blobs unreachable from the retained checkpoint set.

 A malformed record cancels collection: recovery evidence must never be guessed.
 Project files, exports, uploads and native run directories are outside this scope.
 Call under the service command lock, after the new latest record is committed.
 """
 folder=storage/'checkpoints';objects=set();bases=set()
 directories=[folder,*(folder/n for n in ('history','objects','bases'))]
 if any(p.is_symlink() or not p.resolve().is_relative_to(storage.resolve()) for p in directories):
  return {'skipped':True,'removedBytes':0,'removedFiles':0}
 for path in protected:
  path=Path(path)
  if path.parent==folder/'bases':bases.add(path.name)
 records=[folder/'latest.json',*sorted((folder/'history').glob('*.json'))]
 def key(value):
  if not isinstance(value,str) or len(value)!=64 or any(c not in '0123456789abcdef' for c in value):raise ValueError('Invalid checkpoint blob identity')
  return value
 try:
  for path in records:
   if path.is_symlink():raise ValueError('Linked checkpoint record')
   record=json.loads(path.read_text())
   if record['schema']!=1:raise ValueError('Unknown checkpoint schema')
   base=record['base'];extension=base['extension']
   if extension not in ('.proj','.isimpa'):raise ValueError('Unknown checkpoint base format')
   bases.add(key(base['sha256'])+extension)
   refs=[*record['delta'].values(),*record.get('opaque',{}).values(),*(o['object'] for o in record['originals'])]
   objects.update(key(r['sha256']) for r in refs)
 except (OSError,ValueError,KeyError,TypeError):
  return {'skipped':True,'removedBytes':0,'removedFiles':0}
 removed=0;size=0
 for name,live in [('objects',objects),('bases',bases)]:
  for path in (folder/name).glob('*'):
   stem=path.stem if name=='bases' else path.name
   if len(stem)!=64 or any(c not in '0123456789abcdef' for c in stem):continue
   if path.is_symlink() or not path.is_file() or path.name in live:continue
   if name=='bases' and path.suffix not in ('.proj','.isimpa'):continue
   count=path.stat().st_size;path.unlink();removed+=1;size+=count
 return {'skipped':False,'removedBytes':size,'removedFiles':removed}

def persist(service,did):
 doc=service.documents[did];storage=service.storage
 baseline=getattr(doc,'_checkpoint_baseline',doc._members)
 origin=service.origins[did];source=service.assets[origin['assetId']];raw=source.read_bytes();basehash=sha(raw);extension='.isimpa' if doc.container_format=='isimpa' and source.suffix.lower()=='.isimpa' else '.proj'
 basepath=storage/'checkpoints/bases'/(basehash+extension)
 if not basepath.exists():atomic(basepath,raw)
 from .native_study import bundle
 members=bundle(service,did);delta={name:obj(storage,data) for name,data in members.items() if name==doc.project_xml_member or baseline.get(name)!=data}
 originals=[{'name':o['name'],'role':o.get('role','legacy_input'),'metadata':o.get('metadata',{}),'object':obj(storage,o['data'])} for o in doc._original_imports]
 last_saved=None
 if doc.saved_path and doc.saved_path.exists():
  saved=doc.saved_path.read_bytes();last_saved={'sha256':sha(saved),'extension':doc.saved_path.suffix.lower(),'filename':doc.saved_path.name}
 record={'schema':1,'lastSaved':last_saved,'dirty':doc.dirty,'createdAt':time.time(),'projectId':doc.project_id,'scenarioId':doc.scenario_id,'name':doc.title,'base':{'sha256':basehash,'bytes':len(raw),'extension':extension},'origin':origin,'documentMember':doc.project_xml_member,'delta':delta,'removed':[n for n in baseline if n not in members],'originals':originals,'format':doc.container_format,'manifestExtra':doc._container_manifest_extra,'memberExtra':doc._container_member_extra,'opaque':{name:obj(storage,data) for name,data in doc._container_opaque.items()}}
 data=(json.dumps(record,ensure_ascii=False,separators=(',',':'))+'\n').encode();folder=storage/'checkpoints';previous=folder/'latest.json'
 if previous.exists():
  old=previous.read_bytes();key=sha(old);atomic(folder/'history'/(str(time.time_ns())+'-'+key+'.json'),old)
  for p in sorted((folder/'history').glob('*.json'))[:-9]:p.unlink()
 atomic(previous,data);doc._checkpoint_baseline=baseline
 try:prune_unreferenced(storage,[*service.assets.values(),*(d.source_path for d in service.documents.values())])
 except OSError as error:
  warning='Obsolete checkpoint cache could not be cleaned: '+str(error)
  if warning not in service.recovery_warnings:service.recovery_warnings.append(warning)
 return record

def load(service,checkpoint='latest',as_recovery=False):
 folder=service.storage/'checkpoints'
 if checkpoint=='latest':path=folder/'latest.json'
 else:
  if '/' in checkpoint or '\\' in checkpoint or '..' in checkpoint:raise ValidationError('Invalid recovery checkpoint')
  path=folder/'history'/(checkpoint+'.json')
 record=json.loads(path.read_text())
 if record.get('schema')!=1:raise ValidationError('Unsupported recovery schema')
 base=record['base'];key=base['sha256']
 if len(key)!=64 or any(c not in '0123456789abcdef' for c in key) or base['extension'] not in ('.proj','.isimpa'):raise ValidationError('Invalid recovery base')
 basepath=folder/'bases'/(key+base['extension']);raw=basepath.read_bytes()
 if len(raw)!=base['bytes'] or sha(raw)!=key:raise ValidationError('Recovery base integrity mismatch')
 original=ProjectDocument.open(basepath);members=original._members.copy()
 for name in record['removed']:members.pop(name,None)
 for name,ref in record['delta'].items():
  from .model import _member_name
  if _member_name(name)!=name:raise ValidationError('Unsafe recovery member')
  members[name]=get(service.storage,ref)
 doc=ProjectDocument(basepath,members,original._infos,record['documentMember'])
 if doc.project_id!=record['projectId'] or doc.scenario_id!=record['scenarioId']:raise ValidationError('Recovery identities disagree')
 saved=record.get('lastSaved')
 if saved and saved.get('extension') in ('.isimpa','.proj'):
  snapshot=service.storage/'exports/.assets'/(saved['sha256']+saved['extension'])
  fallback=service.storage/'exports'/Path(saved.get('filename','')).name
  for candidate in (snapshot,fallback):
   if candidate.is_file() and sha(candidate.read_bytes())==saved['sha256']:doc.saved_path=candidate;break
 doc.container_format=record['format'];doc._checkpoint_baseline=original._members;doc._recovered=True if as_recovery else bool(record.get('dirty',True))
 doc._original_imports=[{'name':o['name'],'role':o['role'],'metadata':o.get('metadata',{}),'data':get(service.storage,o['object'])} for o in record['originals']]
 doc._container_manifest_extra=record.get('manifestExtra',{});doc._container_member_extra=record.get('memberExtra',{});doc._container_opaque={name:get(service.storage,ref) for name,ref in record.get('opaque',{}).items()}
 return doc,basepath,record['origin']['name']

def list_checkpoints(storage):
 folder=storage/'checkpoints';result=[]
 paths=([folder/'latest.json'] if (folder/'latest.json').exists() else [])+list(reversed(sorted((folder/'history').glob('*.json'))))
 for p in paths:
  try:
   m=json.loads(p.read_text());result.append({'checkpointId':'latest' if p.name=='latest.json' else p.stem,'name':m['name'],'projectId':m['projectId'],'createdAt':m['createdAt']})
  except (OSError,ValueError,KeyError):continue
 return result
