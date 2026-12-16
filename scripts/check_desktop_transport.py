#!/usr/bin/env python3
"""Exercise the private native-host transport without a GUI or user data."""
from pathlib import Path
import subprocess,tempfile,os,json,time,urllib.request,urllib.error,signal,sys
R=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as t:
 d=Path(t);key='desktop-integration-'+os.urandom(16).hex();env={**os.environ,'ISIMPA_DESKTOP_TOKEN':key};p=subprocess.Popen([sys.executable,str(R/'scripts/run_native_web.py'),'--port','0','--storage',str(d/'session'),'--frontend',str(R.parent/'web-prototype-v2/dist-desktop-alpha/index.html'),'--ready-file',str(d/'ready.json'),'--host-pipe'],stdin=subprocess.PIPE,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 try:
  for _ in range(400):
   if (d/'ready.json').exists():break
   time.sleep(.05)
  ready=json.loads((d/'ready.json').read_text());base='http://127.0.0.1:'+str(ready['port'])
  def call(path,headers={},body=None):
   req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json',**headers});return json.load(urllib.request.urlopen(req,timeout=90))
  try:call('/api/v1/session');raise AssertionError('Bootstrap exposed')
  except urllib.error.HTTPError as e:assert e.code==403
  s=call('/api/v1/session',{'X-Isimpa-App-Token':key});assert s['schemaSha256']
  try:call('/api/v1/desktop/status',{'Authorization':'Bearer '+s['token']},{});raise AssertionError('Filesystem capability exposed')
  except urllib.error.HTTPError as e:assert e.code==403
  h={'X-Isimpa-Desktop-Token':key};assert call('/api/v1/desktop/cancel',h,{})=={'cancelled':[]};assert call('/api/v1/desktop/status',h,{})['activeJobs']==0
  original=R/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj';project=call('/api/v1/desktop/open',h,{'path':str(original)});out=d/'Study Ω.isimpa';saved=call('/api/v1/desktop/save',h,{'path':str(out),'context':project['context']});assert out.exists() and not saved['project']['dirty']
  assert (d/'ready.json').stat().st_mode & 0o077==0
  p.stdin.close();p.wait(timeout=15);assert p.returncode==0
  print(json.dumps({'passed':True,'unauthenticatedBootstrap':'403','webTokenNotFilesystemAuthority':'403','cancelDoesNotShutdown':True,'privateOpenAndAtomicSave':True,'readyFilePrivate':True,'ownerPipeEOFStopsService':True}))
 finally:
  if p.poll() is None:p.send_signal(signal.SIGINT);p.wait(timeout=15)
