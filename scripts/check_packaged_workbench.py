#!/usr/bin/env python3
"""Verify native SPPS/edit/save/reopen using only a packaged runtime."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid


def driver(resources, output):
    import isimpa_workbench
    from isimpa_workbench.native_service import NativeService
    assert Path(isimpa_workbench.__file__).resolve().is_relative_to(resources)
    runtime=resources/'runtime/Python.framework/Versions/3.14' if (resources/'runtime/Python.framework').exists() else resources/'runtime'
    assert Path(sys.base_prefix).resolve()==runtime.resolve()
    suffix='.exe' if os.name=='nt' else ''
    engine=resources/('engines/spps/spps'+suffix);mesher=resources/('engines/tetgen/tetgen'+suffix)
    service=NativeService(output/'session',engine,mesher)
    def command(op,args,context=None):
        reply=service.command(dict(protocol='isimpa.workbench/1',kind='command',sessionId=service.session_id,requestId=str(uuid.uuid4()),op=op,args=args,**({'context':context} if context else {})))
        assert reply['status']=='ok',reply
        return reply['result']
    try:
        project=command('project.new',dict(name='Packaged SPPS acceptance',geometry='box',dimensionsM=[10,8,3]))
        for kind,objects in [('source',[dict(name='S',positionM=[2,2,1.5],powerDb=90)]),('point_receiver',[dict(name='R',positionM=[6,5,1.2])]),('surface_receiver',[dict(name='Audience',polygonM=[[1,1,1.2],[9,1,1.2],[9,7,1.2],[1,7,1.2]],spacingM=1)])]:
            project=command('entity.create',dict(kind=kind,objects=objects),project['context'])
        material=next(e for e in project['entities'] if e['ref']['kind']=='material' and '20%' in e['label'])
        project=command('material.assign',dict(surfaces=[e['ref'] for e in project['entities'] if e['ref']['kind']=='surface'],material=material['ref'],side='front'),project['context'])
        capability=command('engine.list',{},project['context'])[0]
        native=next(e for e in project['entities'] if e['ref']==capability['methodEntity'])
        values={v['spec']['key']:v['value'] for v in native['properties']}
        settings=[dict(key=spec['key'],value={'nbparticules':10000,'duree_simulation':.5,'pasdetemps':.005,'random_seed':42}.get(spec['key'],values[spec['key']])) for spec in capability['settings']]
        project=command('method.configure',dict(method=capability['methodEntity'],settings=settings,requestedBandIds=['band-1000']),project['context'])
        capability=command('engine.list',{},project['context'])[0]
        request=dict(requestId=str(uuid.uuid4()),context=project['context'],requestedBandIds=['band-1000'],methods=[dict(configurationId='packaged-spps',capabilityId=capability['capabilityId'],capabilityVersion=capability['capabilityVersion'],outputIds=['receiver_echograms','surface_levels'],**project['calculationScope'],settings=settings)])
        job=command('job.submit',dict(request=request),project['context']);deadline=time.monotonic()+120
        while time.monotonic()<deadline:
            job=command('job.get',dict(jobId=job['jobId']))
            if job['state'] in ('succeeded','failed','cancelled'):break
            time.sleep(.05)
        assert job['state']=='succeeded',job
        records=command('result.list',dict(runId=job['runId']))
        assert {d['kind'] for d in records}>={'energy_time','scalar_band'}
        captured={d['datasetId']:d['values']['sha256'] for d in records}
        fresh=json.loads((service.jobs[job['jobId']]['directory']/'preparation.json').read_text());assert fresh['strategy']=='fresh_tetgen'
        project=service.snapshot(service.active_document_id)
        saved=command('project.save',{},project['context']);path=service.assets[saved['asset']['assetId']]
        reopened=command('project.open',dict(assetId=saved['asset']['assetId']))
        restored=command('result.list',dict(runId=job['runId']))
        assert sorted(e['ref']['entityId'] for e in reopened['entities'])==sorted(e['ref']['entityId'] for e in project['entities'])
        assert all(next(v['value'] for v in e['properties'] if v['spec']['key']=='idmat')==material['ref']['entityId'] for e in reopened['entities'] if e['ref']['kind']=='surface')
        assert captured=={d['datasetId']:d['values']['sha256'] for d in restored}
        report=dict(passed=True,package=str(resources.parent.parent),backendModule=str(Path(isimpa_workbench.__file__).resolve()),pythonBasePrefix=sys.base_prefix,freshMeshing=True,runId=job['runId'],datasets=len(records),exactResultBuffersAfterReopen=True,materialAssignmentAfterReopen=True,stableEntityIdentities=True,savedStudy=str(path),sourceCommit=json.loads((resources/'bundle-manifest.json').read_text())['sourceCommit'])
        (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    finally:service.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--app',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--driver',action='store_true');args=parser.parse_args()
    resources=args.app.resolve()/('Contents/Resources' if args.app.suffix=='.app' else 'resources');args.output.mkdir(parents=True,exist_ok=True)
    if args.driver:return driver(resources,args.output.resolve())
    runtime=resources/'runtime/Python.framework/Versions/3.14' if (resources/'runtime/Python.framework').exists() else resources/'runtime'
    python=runtime/('python.exe' if os.name=='nt' else 'bin/python3.14')
    env={**os.environ,'PYTHONHOME':str(runtime),'PYTHONPATH':os.pathsep.join([str(resources/'service'),str(resources/'python-deps')]),'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1'}
    env.pop('ISIMPA_DESKTOP_TOKEN',None)
    env['PATH']=str(resources/'engines/lib')+os.pathsep+env.get('PATH','')
    if os.name!='nt':env['LD_LIBRARY_PATH']=os.pathsep.join([str(runtime/'lib'),str(resources/'engines/lib')])
    subprocess.run([str(python),'-B',str(Path(__file__).resolve()),'--driver','--app',str(args.app.resolve()),'--output',str(args.output.resolve())],env=env,check=True,timeout=180)
if __name__=='__main__':main()
