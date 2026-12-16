"""Result-only spectral selection; never averages logarithms or derived metrics."""
import math
from .wire_contract import ProtocolError


def selected_columns(descriptor, selection, band_id):
    if descriptor['kind'] == 'unavailable':
        raise ProtocolError('This dataset is unavailable')
    axis = descriptor['bandAxis']; bands = axis['bands']
    if selection is None:
        indices = [i for i,b in enumerate(bands) if b['id'] == band_id]
        if not indices: raise ProtocolError('Band was not captured')
        return indices
    kind = selection['kind']
    if kind == 'single':
        indices = [i for i,b in enumerate(bands) if b['nominalHz'] == selection['hz']]
    elif kind == 'broadband':
        indices = list(range(len(bands)))
    else:
        lo, hi = selection['fromHz'], selection['toHz']
        if lo > hi or not all(any(b['nominalHz']==x for b in bands) for x in (lo,hi)):
            raise ProtocolError('Range endpoints must be captured bands in ascending order')
        indices = [i for i,b in enumerate(bands) if lo <= b['nominalHz'] <= hi]
        frequencies = sorted(bands[i]['nominalHz'] for i in indices)
        step = {'third_octave': .1, 'octave': .3}.get(axis['bandwidth'])
        if len(indices)>1 and (step is None or any(abs(math.log10(b/a)-step)>.012 for a,b in zip(frequencies,frequencies[1:]))):
            raise ProtocolError('Custom ranges require continuous captured bands; missing bands cannot be skipped')
    indices.sort(key=lambda i: bands[i]['nominalHz'])
    if not indices: raise ProtocolError('Selection contains no captured bands')
    if bands[indices[0]]['id'] != band_id:
        raise ProtocolError('Band anchor does not match the frequency selection')
    if len(indices)>1:
        q = descriptor['quantity']
        # Explicit adapter capability. New adapters must establish their
        # units, reference and common scaling before enabling band integration.
        if q.get('spectralAggregation')!='energy_sum' or q['unit'] not in {'Pa²','W/m²','J','J/m³'} or q['referenceValue'] is None or q['referenceValue']<=0 or q['referenceUnit']!=q['unit'] or q['normalization']!='none' or q['calibration']=='unknown' or q['weighting'] not in {'Z','none'}:
            raise ProtocolError('This quantity does not support spectral energy summation')
    return indices


def sum_rows(rows, columns):
    result=[]
    for row in rows:
        values=[row[i] for i in columns]
        if any(v is None or not math.isfinite(v) or v<0 for v in values): result.append(None)
        else:
            try: total=math.fsum(values)
            except OverflowError: total=float("inf")
            result.append(total if math.isfinite(total) else None)
    return result
