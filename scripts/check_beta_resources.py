#!/usr/bin/env python3
"""Serial sustained-use observations, with exact capture checks and real teardown."""
import argparse
import gc
import hashlib
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid
import weakref

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.native_service import NativeService


def rss():
    if os.name=='nt':
        # Optional observation; no POSIX subprocess dependency on Windows.
        return None
    return int(subprocess.check_output(['ps','-o','rss=','-p',str(os.getpid())],text=True).strip())*1024


def call(service,op,args,context=None):
    reply=service.command(dict(protocol='isimpa.workbench/1',kind='command',sessionId=service.session_id,requestId=str(uuid.uuid4()),op=op,args=args,**({'context':context} if context else {})))
    if reply['status']!='ok':raise RuntimeError(reply['error'])
    return reply['result']


def cycle(source,folder,inspections):
    service=NativeService(folder,ROOT/'build/legacy/src/spps/spps',resume=True)
    reference=weakref.ref(service);timings={};record={}
    def timed(name,fn):
        start=time.perf_counter();value=fn();timings[name]=time.perf_counter()-start;return value
    try:
        asset=service.asset(source,'project_original')
        project=timed('open',lambda:call(service,'project.open',{'assetId':asset['assetId']}))
        context=project['context'];jobs=list(service.jobs.values())
        selected=next((j for j in reversed(jobs) if j['dto']['datasetIds']),None)
        record['decodedRunsOnOpen']=sum(not j.get('results_pending',False) and bool(j['dto']['datasetIds']) for j in jobs)
        if selected:
            run_id=selected['dto']['runId']
            data=timed('firstInspection',lambda:call(service,'result.list',{'runId':run_id},context))
            captured={d['datasetId']:d['values']['sha256'] for d in data if d.get('values')}
            for _ in range(inspections):
                queried=call(service,'result.list',{'runId':run_id},context)
                assert captured=={d['datasetId']:d['values']['sha256'] for d in queried if d.get('values')}
                for d in queried:
                    if d.get('values'):
                        buffer=service.buffers[d['values']['bufferId']]
                        assert hashlib.sha256(buffer).hexdigest()==d['values']['sha256']
            record['exactRepeatedInspections']=len(captured)
        study=project['study']
        if study['comparisons']:
            value=timed('comparison',lambda:call(service,'comparison.query',{'definition':study['comparisons'][0]},context))
            record['comparisonInspected']=bool(value)
        if study['reports']:
            value=timed('report',lambda:call(service,'report.export',{'definition':study['reports'][0]},context))
            record['reportExported']=bool(value)
        saved=timed('save',lambda:call(service,'project.save',{},context))
        reopened=timed('reopen',lambda:call(service,'project.open',{'assetId':saved['asset']['assetId']}))
        assert {e['ref']['entityId'] for e in project['entities']}=={e['ref']['entityId'] for e in reopened['entities']}
        assert len(study['scenarios'])==len(reopened['study']['scenarios'])
        record.update(timingsSeconds=timings,rssBeforeClose=rss(),retainedOpenDocuments=len(service.documents),buffers=len(service.buffers),bufferBytes=sum(map(len,service.buffers.values())),capabilityProbes=len(service.probes),receipts=len(service.receipts),jobs=len(service.jobs))
    finally:service.close()
    return record,reference


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'tests/workbench/fixtures/projects/acceptance.isimpa')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cycles',type=int,default=4)
    parser.add_argument('--inspections',type=int,default=12)
    parser.add_argument('--max-retained-growth-mib',type=float,default=128)
    args=parser.parse_args()
    if args.cycles<3 or args.inspections<1:parser.error('Use at least three cycles and one inspection')
    args.output.mkdir(parents=True,exist_ok=True)
    original=hashlib.sha256(args.source.read_bytes()).hexdigest()
    report={'sourceSha256':original,'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'platform':platform.platform(),'pythonVersion':platform.python_version(),'cycles':[],'scope':'Same-process serial open/inspection/comparison/report/save/reopen and service shutdown. RSS includes allocator retention, excludes host/WebKit. Open sessions and idempotent command receipts are intentionally retained until shutdown. No user storage is deleted.','passed':False}
    try:
        for i in range(args.cycles):
            with tempfile.TemporaryDirectory(prefix='beta-resource-',dir=args.output) as folder:
                record,reference=cycle(args.source,Path(folder),args.inspections)
                gc.collect()
                record.update(serviceCollected=reference() is None,rssAfterClose=rss())
                assert record['serviceCollected'],'Service retained after close and garbage collection'
                report['cycles'].append(record)
                print(json.dumps({'cycle':i,**record}),flush=True)
        values=[r['rssAfterClose'] for r in report['cycles'][1:] if r['rssAfterClose'] is not None]
        report['postWarmupRetainedGrowthBytes']=max(values)-min(values) if values else None
        report['retainedGrowthBudgetBytes']=args.max_retained_growth_mib*1024*1024
        if values:assert report['postWarmupRetainedGrowthBytes']<=report['retainedGrowthBudgetBytes'],'Retained RSS exceeds the declared operational budget'
        assert hashlib.sha256(args.source.read_bytes()).hexdigest()==original
        report.update(passed=True,originalUnchanged=True)
    except BaseException as error:
        report['error']=str(error)
        raise
    finally:(args.output/'resources.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
