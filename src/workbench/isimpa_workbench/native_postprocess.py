"""Explicit post-processing of retained point bins and native surface records.

Original binary files are read-only. Exports retain the source checksum, bin
convention, settings and individual unavailability reasons.
"""
import csv
import io
import json
import math
import re
from .contracts import ValidationError
from .results import read_gabe, read_csbin
from .acoustic_analysis import analyse


def retained_report(service, doc, args):
    from .native_workspace import catalog, asset_bytes, report
    key = args['id']
    entries = catalog(service, doc)
    if key not in entries:
        raise ValidationError('Refresh the retained result catalog')
    name, data = entries[key]
    asset = asset_bytes(service, data, name.rsplit('/',1)[-1])
    path = service.assets[asset['assetId']]
    options = json.loads(args.get('text') or '{}')
    if not isinstance(options,dict):raise ValidationError('Post-processing settings must be an object')
    calibrated_pressure=path.suffix.lower() in ('.recp','.recps')
    if not calibrated_pressure and 'strengthReferencePa2' in options:raise ValidationError('This raw file does not establish a Pa² basis for Strength G; use a calibrated captured point response')
    mode = options.pop('mode', 'unknown')
    requested_step = options.pop('timeStepS', 0)
    samples = []
    if path.suffix.lower()=='.gap':
        from .native_advanced_parameters import read,metrics
        native=read(path);rows=[]
        for hz in native['channels']:
            for m in metrics(native,[{'nominalHz':hz}]):rows.append((str(hz)+m['id'],str(hz)+' Hz','parameter',[hz,m['label'],m['value'],m['unit'],m['status'],m['reason']]))
        return report('Native directional parameters',['Hz','Parameter','Value','Unit','Status','Basis'],rows,['Recorded GAP channels. LF uses cos² projection; LFC uses absolute-cos projection. No STI standard compliance is inferred.'],asset)
    if path.suffix.lower() == '.csbin':
        source = read_csbin(path)
        if source.record_type != 0 or source.time_count < 2:
            raise ValidationError('These are scalar/steady-field surface results, not an energy-time response. Decay parameters cannot be inferred.')
        dt = source.time_step_s
        for index, face in enumerate(source.faces):
            values = [0.] * source.time_count
            for tick, value in face.records:
                values[tick] = value
            samples.append((str(index), face.receiver_name+' · patch '+str(index+1), values))
    elif path.suffix.lower() in ('.recp', '.recps', '.gabe'):
        source = read_gabe(path)
        if len(source.columns) < 2:
            raise ValidationError('Select an energy-time table')
        # Native labels have historically rounded/truncated millisecond text.
        # Require the caller's captured bin interval, rather than deriving a
        # spurious irregular time grid from that presentation text.
        dt = float(requested_step)
        if not math.isfinite(dt) or dt <= 0:
            raise ValidationError('Enter the captured positive time step in seconds')
        if not all(re.fullmatch(r'[-+\d.eE]+\s*ms', str(v).strip()) for v in source.columns[0].values):
            raise ValidationError('The selected table does not declare native millisecond energy-bin rows')
        for column in source.columns[1:]:
            if re.fullmatch(r'\d+ Hz', column.label):
                samples.append((column.label, column.label, list(column.values)))
    else:
        raise ValidationError('Select a native point energy table or a time-dependent CSBIN surface result')
    if not samples:
        raise ValidationError('No supported energy responses in this retained file')
    if len(samples)*len(samples[0][2]) > 5_000_000:
        raise ValidationError('Select a smaller retained band/receiver file for interactive post-processing (limit: 5 million bins)')
    rows = []
    for identity, title, values in samples:
        result = analyse(values, dt, mode, options=options)
        for metric in result['metrics']:
            if metric['id']=='total_spl' and not calibrated_pressure:
                metric.update(label='Integrated native value',unit='native value',value=None if any(v is None for v in values) else sum(values),status='available' if all(v is not None for v in values) else 'unavailable',reason='Uncalibrated native integral; no SPL reference is inferred from this raw file.')
            rows.append((identity+':'+metric['id'], title+' · '+metric['label'], 'parameter', [title, metric['label'], metric['value'], metric['unit'], metric['status'], metric['reason'], metric['fitStartS'], metric['fitEndS'], metric['rSquared']]))
    columns = ['Response','Parameter','Value','Unit','Status','Reason','Fit start · s','Fit end · s','R²']
    out = io.StringIO(); writer=csv.writer(out);writer.writerow(columns);writer.writerows(r[3] for r in rows)
    export = asset_bytes(service, out.getvalue().encode(), path.stem+'-parameters.csv')
    return report('Acoustic parameters · '+name, columns, rows, ['Source SHA-256: '+asset['sha256'], f'Native bin interval: {dt:g} s. No additional time-step multiplier is applied to energy-bin contributions.', 'Settings: '+json.dumps(options, sort_keys=True), 'Fit quality and finite-window guards are retained per result. STearly requires an explicitly declared stage reference; Strength G requires a calibrated matching free-field 10 m reference. STI and lateral parameters require their separate qualified channels; no values are inferred from a monaural response.'], export)
