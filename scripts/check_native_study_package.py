#!/usr/bin/env python3
"""Fresh-service verification of a saved, real multi-scenario native study."""
from pathlib import Path
import argparse,hashlib,json,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_analysis import query,context
from isimpa_workbench.native_reporting import saved_html
from isimpa_workbench.native_study import ensure
p=argparse.ArgumentParser();p.add_argument('study',type=Path);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='isimpa-study-reopen-') as folder:
 s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
 try:
  from uuid import uuid4
  asset=s.asset(a.study,'project_original');reply=s.command({'protocol':'isimpa.workbench/1','kind':'command','sessionId':s.session_id,'requestId':str(uuid4()),'op':'project.open','args':{'assetId':asset['assetId']}});assert reply['status']=='ok',reply
  project=reply['result'];study=ensure(s,s.active_document_id);assert len(study.scenarios)==2 and len(study.comparisons)>=1 and len(study.reports)>=1
  cases=list(study.scenarios);assignments=[{e.ref.entity_id:e.properties['idmat'].value for e in s.documents[d].entities() if 'idmat' in e.properties} for d in cases];changed=[key for key in assignments[0] if assignments[0][key]!=assignments[1].get(key)];assert len(changed)==45
  spec=study.comparisons[0];r=query(s,spec);assert r['differenceAvailable'] and r['matchedSamples']>0;deltas=[v for surface in r['referenceMap']['surfaces'] for v in surface['differences'] if v is not None]
  report=study.reports[0];html=saved_html(s,report);assert hashlib.sha256(html).hexdigest()==report['htmlSha256'];assert b'Acoustic metrics' in html and b'Captured level maps' in html;response=query(s,report['sections'][0]);assert response['referenceResponse'] and response['alternativeResponse']
  sources=context(s,spec['referenceRunId'])['sources'];assert len(sources)==2;assert len(s.jobs)>=13
  evidence={'passed':True,'freshService':True,'projectSha256':hashlib.sha256(a.study.read_bytes()).hexdigest(),'bytes':a.study.stat().st_size,'scenarios':[v['name'] for v in study.scenarios.values()],'retainedRuns':len(s.jobs),'runStates':{state:sum(j['dto']['state']==state for j in s.jobs.values()) for state in {j['dto']['state'] for j in s.jobs.values()}},'independentChangedAssignments':len(changed),'comparison':{'matchedPatches':r['matchedSamples'],'unavailablePatches':r['excludedSamples'],'groups':spec['groups'],'frequency':spec['frequencySelection'],'meanFinitePatchDeltaDb':sum(deltas)/len(deltas),'minDeltaDb':min(deltas),'maxDeltaDb':max(deltas)},'capturedSources':sources,'metrics':response['metrics'],'savedReports':len(study.reports),'exactReportSha256':report['htmlSha256'],'noCalculationSubmitted':all(j.get('imported') for j in s.jobs.values())};a.evidence.parent.mkdir(parents=True,exist_ok=True);a.evidence.write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps(evidence,indent=2))
 finally:s.close()
