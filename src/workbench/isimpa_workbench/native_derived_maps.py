"""Reproducible band-specific surface derivations from immutable time records."""
import copy
import hashlib
import json
import re
import struct
import xml.etree.ElementTree as ET
from .contracts import ValidationError
from .results import read_csbin
from .acoustic_analysis import analyse
from .wire_contract import validate

METRICS={'edt':('EDT','s'),'t20':('T20','s'),'t30':('T30','s'),'c50':('C50','dB'),'c80':('C80','dB'),'d50':('D50','%'),'ts':('Centre time','s'),'stearly':('STearly','dB')}


def parameters(spec):
    # A surface value depends on its own frozen response, metric, band and
    # options; selecting another sibling surface must not create another copy.
    return {'metric':spec['metric'],'bandHz':spec['bandHz'],'options':spec.get('options',{}),'version':'energy-guards-v1'}


def identity(base_id,spec):
    return 'dataset-'+hashlib.sha256((base_id+json.dumps(parameters(spec),sort_keys=True)).encode()).hexdigest()


def definitions(doc):
    from .native_workspace import retained
    return retained(doc,'surface-derivations',[])


def derive(service, job, base, spec):
    if job['method'].get('methodId')!='spps' or base['kind']!='scalar_band' or base['receiverDomain']!='surface_samples':
        raise ValidationError('Select a time-dependent SPPS surface capture')
    if 'direct' in base['quantity']['quantityId']:
        raise ValidationError('Room parameters require a total-field response')
    if not base['quantity']['quantityId'].startswith('native.spps.surface_') or base['quantity']['referenceValue'] is None:
        raise ValidationError('Surface parameters must use the immutable native total-field energy capture')
    metric=spec['metric'];hz=spec['bandHz'];options=spec.get('options',{})
    if metric not in METRICS:raise ValidationError('Unsupported surface derivation')
    if hz not in {b['nominalHz'] for b in base['bandAxis']['bands']}:raise ValidationError('The selected band was not captured')
    directory=job['directory'];config=ET.parse(directory/'config.xml').getroot();mapping=json.loads((directory/'entity-map.json').read_text())['surface_receivers'];native=next(k for k,v in mapping.items() if v==base['receiverId']);checks=json.loads((directory/'outputs.json').read_text())['artifacts'];responses=[];dt=None;mode='Energetic' if config.find('simulation').get('computation_method')=='1' else 'Random';hashes=[]
    for record in checks:
        path=directory/record['relative_path']
        if path.suffix!='.csbin' or str(int(hz))+' Hz' not in path.parts:continue
        if hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256']:raise ValidationError('Surface output checksum mismatch')
        data=read_csbin(path)
        if data.record_type!=0 or data.time_count<2:raise ValidationError('This surface file has no energy time response')
        if len(data.faces)*data.time_count>5_000_000:raise ValidationError('Use a smaller surface/band capture for interactive derivation (five-million-bin limit)')
        dt=data.time_step_s;hashes.append(record['sha256'])
        for face in data.faces:
            if face.receiver_id!=native:continue
            row=[0.]*data.time_count
            for tick,value in face.records:row[tick]=value
            responses.append(row)
    if not responses:raise ValidationError('No matching native surface time records')
    values=[];reasons=[]
    for row in responses:
        result=analyse(row,dt,mode,options=options);item=next(m for m in result['metrics'] if m['id']==metric);values.append(item['value']);reasons.append(item['reason'])
    parents=base.get('sampling',{}).get('sourceFaceIndices') or [int(re.search(r'native-face-(\d+):',sid).group(1)) if sid.startswith('native-face-') else i for i,sid in enumerate(base['sampleIds'])]
    if any(i>=len(values) for i in parents):raise ValidationError('Captured clipped patches do not match their retained parent cells')
    selected=[values[i] for i in parents];selected_reasons=[reasons[i] for i in parents];label,unit=METRICS[metric];signature=hashlib.sha256(json.dumps(parameters(spec),sort_keys=True).encode()).hexdigest()[:16];d=copy.deepcopy(base);dataset_id=identity(base['datasetId'],spec)
    d.update(datasetId=dataset_id,quantityLabel=f'{label} · {hz:g} Hz',bandAxis=service.axis([int(hz)]),values=service.buffer(struct.pack('<'+'d'*len(selected),*(v or 0 for v in selected)),'float64',[len(selected),1]),validity=service.buffer(bytes(v is not None for v in selected),'uint8',[len(selected),1]))
    d['quantity'].update(quantityId='derived.spps.'+metric+'.'+signature,unit=unit,referenceValue=None,referenceUnit=None,weighting='none',spectralAggregation='none')
    d['provenance']=service.provenance(hashes=hashes,notes=[f'{label} derived from the frozen {hz:g} Hz native response. Source files are unchanged.','Settings: '+json.dumps(options,sort_keys=True),f'{sum(v is None for v in selected)} patches cannot support this parameter; inspect the quality table for reasons.','Physical measurement cells retain their area-normalized native response; display triangulation does not duplicate measurements.' if base.get('sampling') else 'Clipped patches retain the time response of their parent native sampling cell; no subcell acoustic sampling is invented.'])
    validate(d,'Dataset');return dataset_id,{'descriptor':d,'rows':[[v] for v in selected],'qualityReasons':selected_reasons,'derivation':spec}


def refresh(service,doc,job):
    wanted=[v for v in definitions(doc) if v['runId']==job['dto']['runId']];base_ids=[i for i in job['dto']['datasetIds'] if not service.datasets[i].get('derivation')];ids=list(base_ids)
    for spec in wanted:
        for base_id in spec['datasetIds']:
            if base_id not in base_ids:continue
            key=identity(base_id,spec);cache=job.setdefault('_derivation_cache',{})
            if key not in cache:
                dataset_id,record=derive(service,job,service.datasets[base_id]['descriptor'],spec);service.datasets[dataset_id]=record;cache[key]=dataset_id
            if cache[key] not in ids:ids.append(cache[key])
    # Views may hold different definitions for the same immutable capture.
    # Reading one view must not replace the shared job's native dataset inventory.
    return ids


def apply(service,doc,args,did=None):
    from .native_workspace import store
    ids=args['ids'];job=next((j for j in service.jobs.values() if j['dto']['capture']['context']['projectId']==doc.project_id and all(i in j['dto']['datasetIds'] for i in ids)),None)
    if not ids or job is None:raise ValidationError('Select captured surface datasets from one run')
    if len(set(ids))!=len(ids):raise ValidationError('Select each captured surface dataset once')
    requested=did or next((key for key,value in service.documents.items() if value is doc),None)
    owner=service.document_for_capture(job['dto']['capture'],requested)
    if owner is None:raise ValidationError('The captured scenario is not available in this open study')
    target=service.documents[owner]
    spec={'runId':job['dto']['runId'],'datasetIds':ids,'metric':args['format'],'bandHz':args['bandHz'],'options':json.loads(args.get('text') or '{}')}
    # Validate/compute everything before the single persistent command.
    computed=[derive(service,job,service.datasets[i]['descriptor'],spec) for i in ids]
    store(target,'surface-derivations',[v for v in definitions(target) if v!=spec]+[spec],'Derive captured surface parameters')
    # Editing result definitions must not switch the user's current Model scenario.
    if requested:service.document_studies[requested].activate(requested)
    for dataset_id,record in computed:service.datasets[dataset_id]=record;job.setdefault('_derivation_cache',{})[dataset_id]=dataset_id
    refresh(service,target,job)
