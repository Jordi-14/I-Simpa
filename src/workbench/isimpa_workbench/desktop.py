"""Native-host file lifecycle. Never accepts filesystem paths from web commands."""
from pathlib import Path
import json, os, tempfile, uuid, hashlib
from .model import ProjectDocument
from .native_study import ensure
from .checkpoints import atomic

class DesktopFiles:
    def __init__(self, service):
        self.service=service
        self.paths={}
        self.versions={}
        self.index=service.storage/'desktop-files.json'
        try:self.records=json.loads(self.index.read_text())
        except (OSError,ValueError):self.records={}
        if not isinstance(self.records,dict):self.records={}
        if not isinstance(self.records.get('recent'),list) or not all(isinstance(p,str) for p in self.records['recent']):self.records['recent']=[]
        associations=self.records.get('associated',{})
        self.records['associated']={k:v for k,v in associations.items() if isinstance(k,str) and (v is None or isinstance(v,str))} if isinstance(associations,dict) else {}
        versions=self.records.get('versions',{})
        self.records['versions']={k:v for k,v in versions.items() if isinstance(k,str) and isinstance(v,str) and len(v)==64 and all(c in '0123456789abcdef' for c in v)} if isinstance(versions,dict) else {}
    def call(self,op,args,context=None):
        reply=self.service.command({'protocol':'isimpa.workbench/1','kind':'command','sessionId':self.service.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args,**({'context':context} if context else {})})
        if reply['status']!='ok':raise ValueError(reply['error']['message'])
        return reply['result']
    def remember(self,path):
        path=str(Path(path).resolve());self.records['recent']=[path]+[p for p in self.records['recent'] if p!=path][:19]
        try:atomic(self.index,json.dumps(self.records,ensure_ascii=False).encode())
        except OSError as error:
            warning='Recent-file metadata could not be saved: '+str(error)+'. The project file and current inputs are retained.'
            if warning not in self.service.recovery_warnings:self.service.recovery_warnings.append(warning)
    def open(self,path):
        path=Path(path).resolve()
        if path.suffix.lower() not in ('.isimpa','.proj'):raise ValueError('Choose an .isimpa study or legacy .proj file')
        from .native_service import asset_upload_limit
        if path.stat().st_size>asset_upload_limit(path.name):raise ValueError('This project exceeds the supported import size')
        asset=self.service.upload(path.name,path.read_bytes());p=self.call('project.open',{'assetId':asset['assetId']})
        study=ensure(self.service,p['context']['documentId']);self.paths[study.id]=path if path.suffix.lower()=='.isimpa' else None
        self.records['associated'][p['context']['projectId']]=str(path) if path.suffix.lower()=='.isimpa' else None
        if path.suffix.lower()=='.isimpa':
            self.versions[study.id]=(path,asset['sha256']);self.records['versions'][str(path)]=asset['sha256']
        self.remember(path);return p
    def destination(self,context=None):
        did=context['documentId'] if context else self.service.active_document_id
        if context and any(context[k]!=self.service.context(did)[k] for k in ('documentId','projectId','scenarioId')):raise ValueError('Document changed; retry Save')
        if not did:return None
        study=ensure(self.service,did)
        return self.paths.get(study.id,self.records['associated'].get(self.service.documents[did].project_id))
    def save(self,path,context):
        
        if context!=self.service.context(context['documentId']):raise ValueError('Project changed; retry Save')
        did=context['documentId'];doc=self.service.documents[did]
        if doc.read_only:raise ValueError('This study is read-only; unsupported features must not be rewritten')
        destination=Path(path).expanduser().resolve()
        if destination.suffix.lower()!='.isimpa':raise ValueError('Save studies as .isimpa; legacy originals are never overwritten')
        study=ensure(self.service,did)
        association=self.destination(context)
        baseline=self.versions.get(study.id)
        expected=baseline[1] if baseline and baseline[0]==destination else self.records['versions'].get(str(destination)) if association and Path(association)==destination else None
        def check_version():
            if expected is not None:
                if not destination.exists():raise ValueError('The saved file was moved or removed. Use Save As to choose its new location.')
                if file_digest(destination)!=expected:raise ValueError('The file changed on disk after opening. Reopen it or use Save As; it has not been overwritten.')
        check_version()
        saved=self.service.save_copy(did,'desktop-'+str(uuid.uuid4()),'isimpa',overwrite=False,commit=False)
        source=self.service.assets[saved['asset']['assetId']]
        # Same-filesystem replacement leaves the prior file intact on interruption.
        check_version()
        atomic_copy(source,destination,validate=True,before_replace=check_version)
        study=ensure(self.service,did);study.saved_path=destination
        study.retained=saved['_retained']
        for case in study.scenarios:
            self.service.documents[case].saved_path=destination;self.service.documents[case].container_format='isimpa'
        doc.commands.mark_clean();self.paths[study.id]=destination
        self.records['associated'][doc.project_id]=str(destination);self.versions[study.id]=(destination,saved['asset']['sha256']);self.records['versions'][str(destination)]=saved['asset']['sha256'];self.remember(destination)
        self.service._persist_document(did)
        return {'project':self.service.snapshot(did),'path':str(destination)}
    def dispatch(self,action,args):
        if action=='open':return self.open(args['path'])
        if action=='save':return self.save(args['path'],args['context'])
        if action=='recent':
            destination=self.destination(args.get('context'))
            return {'paths':self.records['recent'],'destination':str(destination) if destination else None}
        if action=='export':
            source=self.service.assets[args['assetId']];atomic_copy(source,Path(args['path']).expanduser(),validate=False);return {'path':args['path']}
        if action=='status':
            terminal={'succeeded','failed','cancelled','interrupted'}
            active=[]
            for jid,j in self.service.jobs.items():
                try:state=self.service.supervisor.state(jid).value
                except KeyError:state=j['dto']['state']
                if state not in terminal:active.append(jid)
            return {'activeJobs':len(active),'jobIds':active}
        if action=='cancel':
            active=self.dispatch('status',{})['jobIds']
            for jid in active:self.service.supervisor.cancel(jid)
            for jid in active:
                if self.service.supervisor.wait(jid,10) is None:raise RuntimeError('Cancellation is still in progress; keep the app open')
            return {'cancelled':active}
        if action=='shutdown':
            self.service.close();return {'closed':True}
        raise ValueError('Unknown desktop operation')

def atomic_copy(source,destination,validate=False,before_replace=None):
    destination=Path(destination);fd,temp=tempfile.mkstemp(prefix='.'+destination.name+'.',dir=destination.parent)
    try:
        with os.fdopen(fd,'wb') as out,Path(source).open('rb') as inp:
            __import__('shutil').copyfileobj(inp,out);out.flush();os.fsync(out.fileno())
        if validate:
            import hashlib
            def checksum(p):
                h=hashlib.sha256()
                with Path(p).open('rb') as f:
                    for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
                return h.digest()
            if checksum(source)!=checksum(temp):raise OSError('Saved copy failed byte verification')
        if before_replace:before_replace()
        if destination.exists():os.chmod(temp,destination.stat().st_mode & 0o777)
        os.replace(temp,destination)
        if os.name != 'nt':
            directory=os.open(destination.parent,os.O_RDONLY)
            try:os.fsync(directory)
            finally:os.close(directory)
    finally:
        if os.path.exists(temp):os.unlink(temp)


def file_digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
