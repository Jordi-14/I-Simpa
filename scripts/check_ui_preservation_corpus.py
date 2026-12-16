#!/usr/bin/env python3
"""Read legacy corpus and exercise bounded preservation, without launching solvers."""
from pathlib import Path
from collections import Counter
import hashlib,json,tempfile,uuid,sys,zipfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.model import ProjectDocument

def call(s,op,args,context=None):
 c={'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid.uuid4()),'op':op,'args':args}
 if context:c['context']=context
 reply=s.command(c)
 if reply['status']!='ok':raise AssertionError(reply)
 return reply['result']
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def inputs(p):return {e['ref']['entityId']:{v['spec']['key']:v['value'] for v in e['properties']} for e in p['entities']}

def main():
 corpus=json.loads((ROOT/'tests/redesign_baseline/original-corpus.json').read_text());records=[]
 with tempfile.TemporaryDirectory(prefix='isimpa-preservation-') as folder:
  s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
  try:
   for name,baseline in corpus['projects'].items():
    path=ROOT/name;before=sha(path);assert before==baseline['archive_sha256'];a=s.asset(path,'project_original');p=call(s,'project.open',{'assetId':a['assetId']});caps=call(s,'engine.list',{},p['context']);project=s.documents[p['context']['documentId']];stored=project.archive_members();reports={n:hashlib.sha256(b).hexdigest() for n,b in stored.items() if '/report/' in n};rec={'project':name,'sha256':before,'entityKinds':dict(Counter(e['ref']['kind'] for e in p['entities'])),'historicalReportMembers':len(reports),'nativeRunCatalogEntries':sum(j['dto']['capture']['context']['projectId']==p['context']['projectId'] for j in s.jobs.values()),'nativeMethodAvailable':bool(caps and caps[0]['availability']=='available'),'nativeMethodReason':caps[0]['reason'] if caps else 'No bound SPPS method','roundtrip':'not_run'}
    if name.endswith(('tutorial_1.proj','Industrial.proj')):
     original_inputs=inputs(p);saved=call(s,'project.save',{},p['context']);opened=call(s,'project.open',{'assetId':saved['asset']['assetId']});restored=s.documents[opened['context']['documentId']].archive_members();assert inputs(opened)==original_inputs;assert all(n in restored and hashlib.sha256(restored[n]).hexdigest()==digest for n,digest in reports.items());rec['roundtrip']={'passed':True,'exactEntityProperties':True,'exactHistoricalReportMembers':len(reports),'format':'isimpa'}
    rec['originalUnchanged']=sha(path)==before;assert rec['originalUnchanged'];records.append(rec)
   assert not any((s.storage/'runs').glob('*/snapshot.json'))
  finally:s.close()
 result={'passed':True,'scope':'Open all 10 legacy corpus projects; roundtrip tutorial 1 and Industrial without launching solvers. Preserved bytes and readable fields do not establish native UI/scientific parity.','solversLaunched':0,'projects':records}
 out=ROOT/'Docs/redesign/gates/feature-preservation-corpus.json';out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'projects':len(records),'roundtrips':sum(isinstance(r['roundtrip'],dict) for r in records),'originalsUnchanged':all(r['originalUnchanged'] for r in records),'solversLaunched':0},indent=2))
if __name__=='__main__':main()
