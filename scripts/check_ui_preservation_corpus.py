#!/usr/bin/env python3
"""Read legacy corpus and exercise bounded preservation, without launching solvers."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,json,tempfile,uuid,sys,zipfile,subprocess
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
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--output',type=Path,default=ROOT/'build/beta-compatibility/corpus.json')
 args=parser.parse_args()
 corpus=json.loads((ROOT/'tests/redesign_baseline/original-corpus.json').read_text());records=[]
 with tempfile.TemporaryDirectory(prefix='isimpa-preservation-') as folder:
  s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
  try:
   for name,baseline in corpus['projects'].items():
    path=ROOT/name;before=sha(path);assert before==baseline['archive_sha256'];a=s.asset(path,'project_original');p=call(s,'project.open',{'assetId':a['assetId']});caps=call(s,'engine.list',{},p['context']);project=s.documents[p['context']['documentId']];stored=project.archive_members();reports={n:hashlib.sha256(b).hexdigest() for n,b in stored.items() if '/report/' in n};rec={'project':name,'sha256':before,'entityKinds':dict(Counter(e['ref']['kind'] for e in p['entities'])),'historicalReportMembers':len(reports),'nativeRunCatalogEntries':sum(j['dto']['capture']['context']['projectId']==p['context']['projectId'] for j in s.jobs.values()),'nativeMethodAvailable':bool(caps and caps[0]['availability']=='available'),'nativeMethodReason':caps[0]['reason'] if caps else 'No bound SPPS method','roundtrip':'not_run'}
    original_inputs=inputs(p)
    geometry={k:p['geometry'][k]['sha256'] for k in ('positions','triangles')} if p.get('geometry') else None
    original_members={n:hashlib.sha256(b).hexdigest() for n,b in stored.items() if n not in (project.project_xml_member,project.base_prefix+'workbench/migration-report.json')}
    saved=call(s,'project.save',{},p['context'])
    opened=call(s,'project.open',{'assetId':saved['asset']['assetId']})
    restored=s.documents[opened['context']['documentId']].archive_members()
    assert inputs(opened)==original_inputs,name+' changed entity properties'
    assert geometry==({k:opened['geometry'][k]['sha256'] for k in ('positions','triangles')} if opened.get('geometry') else None),name+' changed geometry'
    changed=[n for n,digest in original_members.items() if n not in restored or hashlib.sha256(restored[n]).hexdigest()!=digest]
    assert not changed,name+' changed retained members: '+repr(changed)
    rec['roundtrip']={'passed':True,'exactEntityProperties':True,'exactGeometryBuffers':True,'exactRetainedMembers':len(original_members),'exactHistoricalReportMembers':len(reports),'format':'isimpa'}
    rec['originalUnchanged']=sha(path)==before;assert rec['originalUnchanged'];records.append(rec)
   assert not any((s.storage/'runs').glob('*/snapshot.json'))
  finally:s.close()
 result={'passed':True,'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'scope':'Open and roundtrip all legacy corpus projects without launching solvers. Exact readable inputs, geometry buffers and retained non-document members; the generated migration report records its container transition. Full historical-reader, extension-host and scientific parity have separate checks.','solversLaunched':0,'projects':records}
 out=args.output;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'projects':len(records),'roundtrips':sum(isinstance(r['roundtrip'],dict) for r in records),'originalsUnchanged':all(r['originalUnchanged'] for r in records),'solversLaunched':0,'output':str(out)},indent=2))
if __name__=='__main__':main()
