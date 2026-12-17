#!/usr/bin/env python3
"""Establish the separate CAD baseline and retain a real SPPS reference capture."""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import shutil
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/workbench'))
from isimpa_workbench.native_service import NativeService


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'build/cad-revision-20261217')
    parser.add_argument('--native-build', type=Path, default=ROOT / 'build/legacy')
    args = parser.parse_args()
    output = args.output.resolve()
    suffix = '.exe' if sys.platform == 'win32' else ''
    service = NativeService(output / 'baseline-session', args.native_build / ('src/spps/spps' + suffix), args.native_build / ('src/tetgen/tetgen' + suffix))
    def command(op, values, context=None):
        reply = service.command({'protocol': 'isimpa.workbench/1', 'kind': 'command', 'sessionId': service.session_id,
                                 'requestId': str(uuid.uuid4()), 'op': op, 'args': values, **({'context': context} if context else {})})
        if reply['status'] != 'ok':
            raise RuntimeError(reply)
        return reply['result']
    try:
        path = output / 'Example Theatre CAD study.isimpa'
        asset = service.upload(path.name, path.read_bytes())
        print('Opening separate theatre study', flush=True)
        project = command('project.open', {'assetId': asset['assetId']})
        doc = service.documents[project['context']['documentId']]
        original_ids = set(doc._nodes)
        report_members = {name: hashlib.sha256(data).hexdigest() for name, data in doc.archive_members().items() if name.startswith(doc.base_prefix + 'report/')}
        material_values = {entity.ref.entity_id: entity.properties['idmat'].value for entity in doc.entities() if entity.ref.kind.value == 'surface'}
        original_runs = list(service.jobs)
        print('Reviewing the AutoCAD baseline', flush=True)
        cad_path = output / 'example-autocad-baseline.dxf'
        asset = service.upload(cad_path.name, cad_path.read_bytes())
        preview = command('workspace.query', {'area': 'geometry-preview', 'assetId': asset['assetId'], 'format': 'dxf', 'units': 'from_file'}, project['context'])['geometryRevision']
        if any(row['status'] not in ('unchanged', 'changed') for row in preview['rows']):
            raise ValueError('The initial CAD baseline requires additional correspondence review')
        decisions = [{'index': row['index'], 'previousIds': row['previousIds'], 'confirmed': True} for row in preview['rows'] if row['needsReview']]
        project = command('workspace.apply', {'action': 'geometry-update', 'assetId': asset['assetId'], 'sourceSha256': preview['sourceSha256'],
            'geometryReview': {'previewId': preview['previewId'], 'decisions': decisions, 'acknowledgeRemoved': False, 'updateReceivingAreas': False}}, project['context'])
        assert set(doc._nodes) == original_ids
        assert material_values == {entity.ref.entity_id: entity.properties['idmat'].value for entity in doc.entities() if entity.ref.kind.value == 'surface'}
        members_after_update = doc.archive_members()
        assert report_members == {name: hashlib.sha256(members_after_update[name]).hexdigest() for name in report_members}
        print('Assignments, identities and archived reports preserved', flush=True)
        cap = command('engine.list', {}, project['context'])[0]
        props = {p['spec']['key']: p['value'] for entity in project['entities'] if entity['ref'] == cap['methodEntity'] for p in entity['properties']}
        settings = [{'key': spec['key'], 'value': {'nbparticules': 10000, 'duree_simulation': 1.5, 'pasdetemps': .005, 'random_seed': 42}.get(spec['key'], props[spec['key']])} for spec in cap['settings']]
        project = command('method.configure', {'method': cap['methodEntity'], 'settings': settings, 'requestedBandIds': ['band-1000']}, project['context'])
        cap = command('engine.list', {}, project['context'])[0]
        request = {'requestId': str(uuid.uuid4()), 'context': project['context'], 'requestedBandIds': ['band-1000'], 'methods': [
            {'configurationId': 'cad-baseline-spps', 'capabilityId': cap['capabilityId'], 'capabilityVersion': cap['capabilityVersion'],
             'outputIds': ['receiver_echograms', 'surface_levels'], **project['calculationScope'], 'settings': settings}]}
        print('Starting the fresh baseline run', flush=True)
        job = command('job.submit', {'request': request}, project['context'])
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            job = command('job.get', {'jobId': job['jobId']})
            if job['state'] in ('succeeded', 'failed', 'cancelled'):
                break
            time.sleep(.2)
        assert job['state'] == 'succeeded', job
        project = command('project.get', {}, project['context'])
        saved = command('project.save', {}, project['context'])
        destination = output / 'Example Theatre CAD baseline.isimpa'
        shutil.copy2(service.assets[saved['asset']['assetId']], destination)
        proof = {'sourceCommit': __import__('subprocess').check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                 'baselineStudy': str(destination), 'initialCadReview': dict(Counter(row['status'] for row in preview['rows'])),
                 'initialOrientationDecisions': len(decisions), 'identitiesRetained': len(original_ids), 'historicalRuns': original_runs,
                 'historicalReportMembersPreserved': len(report_members), 'allMaterialAssignmentsPreserved': True,
                 'baselineRunId': job['runId'], 'baselineRun': job['state'], 'settings': settings,
                 'datasets': command('result.list', {'runId': job['runId']}), 'protectedSourceSha256': json.loads((output / 'demo-inputs.json').read_text())['sourceSha256']}
        (output / 'baseline-proof.json').write_text(json.dumps(proof, indent=2) + '\n')
        print(json.dumps({key: value for key, value in proof.items() if key not in ('datasets', 'settings', 'historicalRuns')}, indent=2), flush=True)
    finally:
        service.close()


if __name__ == '__main__':
    main()
