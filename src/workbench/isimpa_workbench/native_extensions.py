"""Versioned Python tools and explicit, session-trusted read-only job hooks.

Imported project code is inert until the user explicitly trusts it in the current
service session. Hooks cannot change captured model inputs through this API.
Legacy GUI-toolkit extensions still require the installed host adapter.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
from .contracts import ValidationError


def definitions(doc):
    from .native_workspace import retained
    raw=retained(doc,'registered-tools',[])
    if not isinstance(raw,list):return []
    return [t for t in raw if isinstance(t,dict) and t.get('api')=='isimpa.python/1' and t.get('hook') in ('manual','before_run','after_run') and all(isinstance(t.get(k),str) for k in ('id','name','code'))]


def token(doc,tool):return (doc.project_id,tool['id'],hashlib.sha256(tool['code'].encode()).hexdigest())


def trust_set(service):
    if not hasattr(service,'trusted_tools'):service.trusted_tools=set()
    return service.trusted_tools


def register(service,doc,args):
    from .native_workspace import store,label
    hook=args.get('format','manual')
    if hook not in ('manual','before_run','after_run'):raise ValidationError('Choose a manual tool, before-run hook or after-run hook')
    code=args.get('text','')
    if not code.strip() or len(code)>100000:raise ValidationError('Use a Python tool below 100 KB')
    compile(code,'<I-Simpa tool>','exec')
    tool={'id':str(uuid.uuid4()),'name':label(args['name']),'api':'isimpa.python/1','hook':hook,'code':code,'enabled':args.get('enabled',False)}
    store(doc,'registered-tools',definitions(doc)+[tool],'Register Python application tool')
    if tool['enabled']:trust_set(service).add(token(doc,tool))


def authorize(service,doc,args):
    selected=[t for t in definitions(doc) if t['id'] in args['ids']]
    if len(selected)!=len(args['ids']):raise ValidationError('The registered tool is no longer available')
    for tool in selected:
        if args.get('enabled',True):trust_set(service).add(token(doc,tool))
        else:trust_set(service).discard(token(doc,tool))


def hook(service,did,event,job=None):
    doc=service.documents[did]
    for tool in definitions(doc):
        if tool['api']!='isimpa.python/1' or tool['hook']!=event or token(doc,tool) not in trust_set(service):continue
        payload={'code':tool['code'],'project':service.snapshot(did),'event':{'kind':event,'run':({**job['dto'],'state':'succeeded'} if job else None)}}
        driver='''import json,sys,io,contextlib,traceback
p=json.load(sys.stdin);out=io.StringIO();status='ok'
def set_property(*args):raise RuntimeError('Automatic hooks are read-only; use a manual validated tool to edit model inputs')
try:
 with contextlib.redirect_stdout(out),contextlib.redirect_stderr(out):exec(compile(p['code'],'<I-Simpa hook>','exec'),{'project':p['project'],'event':p['event'],'set_property':set_property,'__name__':'__main__'})
except BaseException:status='error';out.write(traceback.format_exc())
print(json.dumps({'status':status,'output':out.getvalue()[-48000:]}))
'''
        root=Path(__file__).resolve().parents[3];env={**os.environ,'PYTHONPATH':os.pathsep.join([str(root/'src/workbench'),str(root/'build/legacy/src/python_bindings'),os.environ.get('PYTHONPATH','')])}
        try:
            process=subprocess.run([sys.executable,'-c',driver],input=json.dumps(payload),capture_output=True,text=True,timeout=30,env=env);result=json.loads(process.stdout) if process.returncode==0 else {'status':'error','output':process.stderr[-48000:]}
        except (subprocess.TimeoutExpired,ValueError) as error:result={'status':'error','output':str(error)}
        if not hasattr(service,'hook_logs'):service.hook_logs=[]
        service.hook_logs.append({'time':time.strftime('%Y-%m-%d %H:%M:%S'),'name':tool['name']+' · '+event,**result})
        if result['status']=='error' and event=='before_run':raise ValidationError('Before-run hook failed: '+tool['name']+'. Open Console & tools for its recorded output.')


def execute(service,doc,args):
    tool=next((t for t in definitions(doc) if t['id']==args['ids'][0]),None)
    if tool is None or tool['api']!='isimpa.python/1':raise ValidationError('The selected tool has no supported application API')
    if tool['hook']!='manual':raise ValidationError('Use the explicit hook trust control; automatic hooks are not manual model editors')
    return tool
