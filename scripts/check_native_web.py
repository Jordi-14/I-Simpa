#!/usr/bin/env python3
from pathlib import Path
import sys, time, uuid, json, hashlib
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/workbench'))
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.wire_contract import validate

def main():
    s = NativeService(ROOT / 'build/native-web/service-smoke', ROOT / 'build/legacy/src/spps/spps')
    checks = []

    def cmd(op, args, ctx=None):
        c = {'protocol': 'isimpa.workbench/1', 'kind': 'command', 'sessionId': s.session_id, 'requestId': str(uuid.uuid4()), 'op': op, 'args': args}
        if ctx:
            c['context'] = ctx
        r = s.command(c)
        if r['status'] == 'error':
            raise RuntimeError(r['error'])
        return r['result']
    try:
        source = ROOT / 'build/native-web/public-projects/teaching-room.proj'
        original = hashlib.sha256(source.read_bytes()).hexdigest()
        a = s.upload(source.name, source.read_bytes())
        p = cmd('project.open', {'assetId': a['assetId']})
        checks.append('Open public native project and decode actual geometry')
        print('OPEN', len(p['entities']), len(p['geometry']['surfaces']), flush=True)

        def run(p):
            caps = cmd('engine.list', {})
            print('CAP', caps[0]['availability'], caps[0]['reason'], flush=True)
            request = {'requestId': str(uuid.uuid4()), 'context': p['context'], 'requestedBandIds': ['band-1000'], 'methods': [{'configurationId': 'spps-1', 'capabilityId': caps[0]['capabilityId'], 'capabilityVersion': caps[0]['capabilityVersion'], 'outputIds': [o['outputId'] for o in caps[0]['outputs'] if o['availability']=='available'], 'sourceIds': [e['ref']['entityId'] for e in p['entities'] if e['ref']['kind'] == 'source'], 'receiverIds': [e['ref']['entityId'] for e in p['entities'] if e['ref']['kind'] in ('point_receiver','surface_receiver')], 'settings': [{'key': spec['key'], 'value': next(v['value'] for e in p['entities'] if e['ref']==caps[0]['methodEntity'] for v in e['properties'] if v['spec']['key']==spec['key'])} for spec in caps[0]['settings']]}]}
            j = cmd('job.submit', {'request': request}, p['context'])
            print('JOB', j['jobId'], flush=True)
            for _ in range(300):
                j = cmd('job.get', {'jobId': j['jobId']})
                if j['state'] in ['succeeded', 'failed', 'cancelled', 'interrupted']:
                    break
                time.sleep(0.2)
            print('END', j['state'], j['message'], flush=True)
            if j['state'] != 'succeeded':
                raise RuntimeError(j)
            return (j, cmd('result.list', {'runId': j['runId']}))
        method_ref = cmd('engine.list', {})[0]['methodEntity']
        native_method = next((e for e in p['entities'] if e['ref'] == method_ref))
        initial_settings={v['spec']['key']:v['value'] for v in native_method['properties'] if v['spec']['key'] in {s['key'] for s in cmd('engine.list',{})[0]['settings']}};initial_settings.update(nbparticules=50000,duree_simulation=1,pasdetemps=.01,random_seed=42)
        p = cmd('method.configure', {'method': native_method['ref'], 'requestedBandIds': ['band-1000'], 'settings': [{'key': k, 'value': v} for k,v in initial_settings.items()]}, p['context'])
        baseline, base = run(p)
        checks.append('Native baseline SPPS run completes and actual .recp files decode')
        ceiling = next((e for e in p['entities'] if e['label'] == 'Ceiling' and e['ref']['kind'] == 'surface'))
        floor = next((e for e in p['entities'] if e['label'] == 'Floor' and e['ref']['kind'] == 'surface'))
        mid = next((v['value'] for v in floor['properties'] if v['spec']['key'] == 'idmat'))
        material = next((e for e in p['entities'] if e['ref']['entityId'] == mid))
        p = cmd('material.assign', {'surfaces': [ceiling['ref']], 'material': material['ref'], 'side': 'front'}, p['context'])
        checks.append('Change native ceiling material through revision-checked command')
        edited, results = run(p)
        checks.append('Native edited SPPS run completes independently')

        def values(d):
            return cmd('result.query', {'datasetId': d['datasetId'], 'runId': d['runId'], 'queryId': 'query-1', 'generation': 1, 'bandId': 'band-1000', 'offset': 0, 'limit': 10000})['values']
        a, b = (values(base[0]), values(results[0]))
        assert a != b
        assert baseline['capture']['materialsHash'] != edited['capture']['materialsHash']
        checks.append('Material change alters actual receiver values with fixed seed/settings')
        saved = cmd('project.save_copy', {'destinationToken': 'review-' + str(uuid.uuid4()), 'format': 'legacy_proj'}, p['context'])
        savedpath = s.assets[saved['asset']['assetId']]
        checks.append('Save native copy containing original members and new native run archives')
        assert hashlib.sha256(source.read_bytes()).hexdigest() == original
        checks.append('Public downloaded original is unchanged')
        evidence = {'checks': checks, 'baseline': baseline, 'edited': edited, 'baseline_values': a, 'edited_values': b, 'saved': str(savedpath), 'source_sha256': original, 'scope': 'Real native SPPS energy with fixed-seed sample settings; not a convergence or scientific-equivalence certification'}
    finally:
        s.close()
    fresh = NativeService(ROOT / 'build/native-web/reopen-smoke', ROOT / 'build/legacy/src/spps/spps')
    try:
        asset = fresh.upload(savedpath.name, savedpath.read_bytes())
        c = {'protocol': 'isimpa.workbench/1', 'kind': 'command', 'sessionId': fresh.session_id, 'requestId': str(uuid.uuid4()), 'op': 'project.open', 'args': {'assetId': asset['assetId']}}
        reply = fresh.command(c)
        if reply['status'] == 'error':
            raise RuntimeError(reply['error'])
        reopened = reply['result']
        assert reopened['context']['projectId'] == p['context']['projectId']
        assert len(fresh.jobs) == 2
        restored_ceiling = next((e for e in reopened['entities'] if e['ref']['entityId'] == ceiling['ref']['entityId']))
        assert next((v['value'] for v in restored_ceiling['properties'] if v['spec']['key'] == 'idmat')) == mid
        restored_method = next((e for e in reopened['entities'] if e['ref']['entityId'] == method_ref['entityId']))
        assert next((v['value'] for v in restored_method['properties'] if v['spec']['key'] == 'nbparticules')) == 50000
        assert sorted((x['descriptor']['values']['sha256'] for x in fresh.datasets.values())) == sorted((x['descriptor']['values']['sha256'] for x in s.datasets.values()))
        checks.append('Fresh service reopens saved copy with stable identity, edited material and exact actual result buffers')
        evidence['passed'] = len(checks)
    finally:
        fresh.close()
    out = ROOT / 'build/native-web/service-evidence.json'
    out.write_text(json.dumps(evidence, indent=2) + '\n')
    print('PASS', len(checks), 'native workflow checks:', out)
if __name__ == '__main__':
    main()
