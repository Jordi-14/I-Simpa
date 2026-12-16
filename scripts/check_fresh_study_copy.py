#!/usr/bin/env python3
"""Independently reopen the real browser artifacts and verify scientific lineage."""
from pathlib import Path
import hashlib
import json
import math
import sys
import uuid
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.results import read_csbin


def main():
    review=json.loads((ROOT/'src/workbench-web/qa/fresh-workflow-browser-results.json').read_text())
    checks=[];observations={}
    for key in ('teaching','elmia'):
        path=Path(review[key]);original=hashlib.sha256(path.read_bytes()).hexdigest()
        service=NativeService(ROOT/'build/native-web/fresh-copy-review'/key,ROOT/'build/legacy/src/spps/spps')
        def command(op,args,context=None):
            c=dict(protocol='isimpa.workbench/1',kind='command',sessionId=service.session_id,requestId=str(uuid.uuid4()),op=op,args=args)
            if context:c['context']=context
            reply=service.command(c)
            if reply['status']!='ok':raise AssertionError(reply)
            return reply['result']
        try:
            asset=service.upload(path.name,path.read_bytes());p=command('project.open',{'assetId':asset['assetId']})
            assert len(service.jobs)==1
            job=next(iter(service.jobs.values()));j=job['dto'];assert j['state']=='succeeded' and j['capture']['provenance']['origin']=='imported'
            datasets=command('result.list',{'runId':j['runId']});point=[d for d in datasets if d['kind']=='energy_time'];surface=[d for d in datasets if d['kind']=='scalar_band']
            assert len(point)==(2 if key=='teaching' else 6) and len(surface)==(1 if key=='teaching' else 2)
            assert all(d['quantity']['unit']=='Pa²' and d['quantity']['referenceValue']==(20e-6)**2 for d in point+surface)
            checks.append(key+': fresh service restores calibrated point and surface datasets with captured provenance')
            preparation=json.loads((job['directory']/'preparation.json').read_text());assert preparation['strategy']=='fresh_tetgen'
            checks.append(key+': successful run contains a new TetGen mesh and explicit preparation lineage')
            for f in job['directory'].rglob('*.csbin'):
                data=read_csbin(f)
                for face in data.faces:
                    assert len(set(face.vertices))==3
                    assert all(v is not None and math.isfinite(v) and v>=0 for t,v in face.records)
            checks.append(key+': native surface triangle indices and all native map values are valid')
            d=point[0];page=command('result.query',dict(datasetId=d['datasetId'],runId=d['runId'],queryId='review',generation=1,bandId='band-1000',offset=0,limit=10000));details=command('result.details',dict(datasetId=d['datasetId'],runId=d['runId'],bandId='band-1000',generation=1))
            assert len(page['values'])==300
            assert abs(details['metrics'][0]['value']-10*math.log10(sum(page['values'])/(20e-6)**2))<1e-10
            assert all(m['value'] is not None or m['reason'] for m in details['metrics'])
            if key=='teaching':
                def entity(name):return next(e for e in p['entities'] if e['label']==name)
                def value(e,k):return next(v['value'] for v in e['properties'] if v['spec']['key']==k)
                assert value(entity('Source 1'),'spectrum.cumul.lw')==86
                assert value(entity('Source 1'),'position.x')==3.2 and value(entity('Receiver 1'),'position.x')==1.2
                assert value(entity('Ceiling review material'),'1000.absorb')==.45
                csv=(Path(review['folder'])/'native-spps-response.csv').read_text().splitlines()[3:]
                assert [float(row.split(',')[2]) for row in csv]==page['values']
                checks.append('teaching: exact browser CSV values, edited coefficients, source power/position and receiver placement survive fresh-service reopen')
            observations[key]={'runId':j['runId'],'mesh':{k:v for k,v in preparation.items() if k!='sourceFaceIndices'},'pointDatasets':len(point),'mappingDatasets':len(surface),'mapTriangleCounts':[d['values']['shape'][0] for d in surface],'metrics':details['metrics'],'project':str(path),'sha256':original,'executableSha256':j['capture']['executableHash']}
            assert hashlib.sha256(path.read_bytes()).hexdigest()==original
        finally:service.close()
    out=ROOT/'build/native-web/fresh-study-copy-evidence.json';out.write_text(json.dumps({'passed':len(checks),'checks':checks,'observations':observations},indent=2)+'\n')
    print('PASS',len(checks),'fresh-copy checks:',out)


if __name__=='__main__':main()
