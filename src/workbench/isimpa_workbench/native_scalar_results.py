"""Scalar band results, independent of receiver geometry and display units."""
import copy
import math
import re
import struct
from .wire_contract import validate
from .results import read_gabe


def display(value, quantity):
    if value is None or not math.isfinite(value):
        return None
    reference = quantity['referenceValue']
    return 10*math.log10(value/reference) if reference and value > 0 else None if reference else value


def selected_values(rows, columns, quantity):
    from .frequency_selection import sum_rows
    if quantity.get('spectralAggregation') == 'energy_sum':
        return sum_rows(rows, columns)
    if len(columns) != 1:
        raise ValueError('This derived quantity cannot be averaged across bands')
    return [row[columns[0]] if row[columns[0]] is not None and math.isfinite(row[columns[0]]) else None for row in rows]


def scalar(service, job, receiver_id, label, quantity_id, quantity_label, unit, bands, values, *, reference=None, position=None, hashes=(), notes=()):
    from .native_service import digest
    cap=job['dto']['capture'];identity='dataset-'+digest((cap['runId']+receiver_id+quantity_id).encode())
    finite=[v if v is not None and math.isfinite(v) else None for v in values]
    quantity={'quantityId':quantity_id,'unit':unit,'referenceValue':reference,'referenceUnit':unit if reference else None,'weighting':'Z' if reference else 'none','normalization':'none','calibration':'declared','sourceBasis':'single' if len(job['method']['sourceIds'])==1 else 'incoherent_sum','channelBasis':'monaural','spectralAggregation':'energy_sum' if reference else 'none'}
    descriptor={'kind':'scalar_band','datasetId':identity,'runId':cap['runId'],'inputHash':cap['inputHash'],'geometryHash':cap['geometryHash'],'receiverId':receiver_id,'receiverLabel':label,'receiverDomain':'point','frameId':'native-world','positionM':position,'quantity':quantity,'quantityLabel':quantity_label,'bandAxis':service.axis(bands),'sampleIds':[receiver_id],'values':service.buffer(struct.pack('<'+'d'*len(finite),*(v or 0 for v in finite)),'float64',[1,len(finite)]),'validity':service.buffer(bytes(v is not None for v in finite),'uint8',[1,len(finite)]),'status':'ready','provenance':service.provenance(hashes=list(hashes),notes=list(notes))}
    validate(descriptor,'Dataset');return identity,{'descriptor':descriptor,'rows':[finite]}


def classical_tables(service, job, config, checks):
    from .native_service import digest
    result=[];directory=job['directory'];captured={n.get('name'):n for n in config.findall('recepteursp/recepteur_ponctuel')}
    for relative,sha in checks.items():
        path=directory/relative
        if path.suffix.lower()!='.gabe':continue
        receiver=captured.get(path.stem);global_table=path.name=='Main results.gabe'
        if receiver is None and not global_table:continue
        if digest(path.read_bytes())!=sha:raise ValueError('Classical table checksum mismatch')
        table=read_gabe(path);rows=[(i,int(m.group(1))) for i,label in enumerate(table.columns[0].values) if (m:=re.fullmatch(r'(\d+) Hz',str(label)))]
        allowed={int(b['nominalHz']) for b in job['dto']['capture']['bandAxis']['bands']};rows=[r for r in rows if r[1] in allowed]
        if not rows:continue
        rid=job['receiverMap'][receiver.get('id')] if receiver is not None else 'room-'+job['dto']['capture']['context']['projectId']
        name=receiver.get('name') if receiver is not None else 'Whole project';position=list(job['receivers'][rid]) if receiver is not None else None
        for col in table.columns[1:]:
            heading,_,unit=col.label.partition('\r');unit=unit or col.label.partition('\n')[2]
            if unit not in ('dB','dB SPL','s','m²'):continue
            key=re.sub('[^a-z0-9]+','_',heading.lower()).strip('_');values=[col.values[i] for i,hz in rows]
            if unit.startswith('dB'):values=[1e-12*10**(v/10) if v is not None and math.isfinite(v) else None for v in values]
            result.append(scalar(service,job,rid,name,'native.ctr.'+('room.' if global_table else 'point.')+key,heading.replace('_',' · '),'W/m²' if unit.startswith('dB') else unit,[hz for i,hz in rows],values,reference=1e-12 if unit.startswith('dB') else None,position=position,hashes=[sha],notes=['Actual retained classicalTheory table: '+relative,'Native level columns use the engine intensity reference 1 pW/m². Area and reverberation columns retain their native linear units. Global summary rows are retained in the original file, not substituted for band data.']))
    return result
