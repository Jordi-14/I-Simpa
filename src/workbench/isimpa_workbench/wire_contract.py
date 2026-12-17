"""Strict v1 wire validation; no HTTP server, engine execution, or document mutation.

The validator implements only the vocabulary used by the bundled contract schema,
not arbitrary JSON Schema. Python additionally owns cross-field semantic checks.
"""
from __future__ import annotations

from hashlib import sha256
from importlib.resources import files
import json
import math
import re
from typing import Any

SCHEMA = json.loads(files(__package__).joinpath('schemas/workbench-wire-v1.schema.json').read_text())


def schema_fingerprint(data: bytes) -> str:
    """A text checkout's newline convention does not change the wire contract."""
    return sha256(data.replace(b'\r\n', b'\n')).hexdigest()


# These reads address immutable captures. A changed input revision does not
# change the requested document identity or invalidate an in-flight result read.
RESULT_READ_OPS=frozenset({'result.list','result.query','result.details','result.context','result.inspect'})


class ProtocolError(ValueError):
    def __init__(self, message: str, *, code: str = 'invalid', path: str = '$'):
        self.code, self.path = code, path
        super().__init__(f'{path}: {message}')


def _finite_number(value: Any) -> bool:
    try:
        return type(value) in (int,float) and math.isfinite(value)
    except (OverflowError,ValueError):
        return False


def _check(value: Any, schema: dict, path: str) -> None:
    if '$ref' in schema:
        return _check(value, SCHEMA['$defs'][schema['$ref'].split('/')[-1]], path)
    for key in ('oneOf', 'anyOf'):
        if key in schema:
            count = 0
            for branch in schema[key]:
                try:
                    _check(value, branch, path)
                    count += 1
                except ProtocolError:
                    pass
            if count == 0 or key == 'oneOf' and count != 1:
                raise ProtocolError('unsupported or malformed variant', path=path)
            return
    kind = schema.get('type')
    valid = {'object': lambda: type(value) is dict, 'array': lambda: type(value) is list,
             'string': lambda: type(value) is str, 'boolean': lambda: type(value) is bool,
             'number': lambda: _finite_number(value),
             'integer': lambda: _finite_number(value) and abs(value) <= 9007199254740991 and value == int(value),
             'null': lambda: value is None}
    if kind and not valid[kind]():
        raise ProtocolError(f'expected {kind}', path=path)
    if 'enum' in schema and not any(type(value) is type(x) and value == x for x in schema['enum']):
        raise ProtocolError('unknown enum value', path=path)
    if kind == 'object':
        props = schema['properties']
        if set(value) - set(props) or set(schema['required']) - set(value):
            raise ProtocolError('unknown or missing fields', path=path)
        for name, item in value.items():
            _check(item, props[name], path + '.' + name)
    elif kind == 'array':
        if not schema.get('minItems', 0) <= len(value) <= schema.get('maxItems', 1000000):
            raise ProtocolError('array length outside contract', path=path)
        for i, item in enumerate(value):
            _check(item, schema['items'], f'{path}[{i}]')
    elif kind == 'string':
        if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise ProtocolError('invalid Unicode scalar', path=path)
        if not schema.get('minLength', 0) <= len(value) <= schema.get('maxLength', 1000000) or 'pattern' in schema and not re.fullmatch(schema['pattern'], value):
            raise ProtocolError('invalid string', path=path)
    elif kind in ('number', 'integer'):
        if value < schema.get('minimum', -math.inf) or value > schema.get('maximum', math.inf):
            raise ProtocolError('numeric bound exceeded', path=path)


def validate(value: Any, definition: str | None = None) -> None:
    """Validate transport shape and authoritative semantic invariants."""
    _check(value, SCHEMA['$defs'][definition] if definition else SCHEMA, '$')
    _semantics(value)


def _unique(values: list, label: str) -> None:
    encoded = [json.dumps(v, sort_keys=True) for v in values]
    if len(set(encoded)) != len(encoded):
        raise ProtocolError('duplicate ' + label)


def _semantics(value: Any) -> None:
    if isinstance(value, list):
        for v in value:
            _semantics(v)
    elif isinstance(value, dict):
        if set(('spec', 'value', 'state', 'provenance')) <= value.keys():
            v, spec = value['value'], value['spec']
            if value['state'] != 'known' and v is not None or value['state'] == 'known' and v is None:
                raise ProtocolError('missing/unprojected property values must be explicit nulls')
            if value['state'] == 'known' and not ({'number':type(v) in (int,float),'string':type(v) is str,'boolean':type(v) is bool}[spec['valueType']]):
                raise ProtocolError('property value does not match its declared type')
        if set(('bufferId', 'dtype', 'shape', 'bytes')) <= value.keys():
            size = math.prod(value['shape']) * {'float64': 8, 'float32': 4, 'uint32': 4, 'uint8': 1}[value['dtype']]
            if size != value['bytes'] or size > 128 * 1024 * 1024:
                raise ProtocolError('buffer shape/byte length mismatch or budget exceeded')
        if value.get('kind') == 'bands' and 'bands' in value:
            _unique([b['id'] for b in value['bands']], 'band identities')
            _unique([b['nominalHz'] for b in value['bands']], 'nominal bands')
            for b in value['bands']:
                lo, mid, hi = b['lowerHz'], b['centreHz'], b['upperHz']
                if mid is not None and mid <= 0 or (lo is None) != (hi is None):
                    raise ProtocolError('incomplete or nonpositive band definition')
                if lo is not None and (not 0 < lo < hi or mid is not None and not lo < mid < hi):
                    raise ProtocolError('unordered band definition')
            if value['bandwidth']=='discrete' and (value['convention']['basis']!='discrete_frequency' or any(b['centreHz']!=b['nominalHz'] or b['lowerHz'] is not None or b['upperHz'] is not None for b in value['bands'])):
                raise ProtocolError('Discrete tones need exact centres and no invented band edges')
            if value['bandwidth']!='discrete' and value['convention']['evidence'] == 'qualified' and (not value['convention']['standard'] or not value['convention']['edition'] or any(b['lowerHz'] is None or b['centreHz'] is None for b in value['bands'])):
                raise ProtocolError('qualified bands require complete standard/definition evidence')
        if set(('values', 'validity', 'offset', 'total')) <= value.keys():
            if len(value['values']) != len(value['validity']) or value['offset'] + len(value['values']) > value['total']:
                raise ProtocolError('result page bounds or validity mismatch')
            if any((state == 'valid') != (v is not None) for v, state in zip(value['values'], value['validity'])):
                raise ProtocolError('missing/invalid samples must be null; valid samples must be finite')
        if 'geometryUnavailableReason' in value and value['geometry'] is None and not value['geometryUnavailableReason']:
            raise ProtocolError('missing geometry requires an explicit unavailable reason')
        if value.get('kind') == 'pressure_time':
            q = value['quantity']
            if not (q['unit'] == 'Pa' and q['normalization'] == 'none' or q['unit'] == '1' and q['normalization'] == 'own_peak'):
                raise ProtocolError('pressure data needs explicit Pa or declared relative-amplitude semantics')
        if value.get('status') == 'ready' and 'datasetId' in value:
            n = len(value['bandAxis']['bands'])
            kind = value['kind']
            if kind == 'scalar_band':
                shape = [len(value['sampleIds']), n]
                _unique(value['sampleIds'], 'sample identities')
            elif kind in ('energy_time', 'pressure_time'):
                shape = [value['timeAxis']['values']['shape'][0], n]
                if value['timeAxis']['values']['shape'] != [shape[0]]:
                    raise ProtocolError('time axis must be one dimensional')
            elif kind == 'complex_transfer':
                shape = [n]
                if value['real']['shape'] != shape or value['imaginary']['shape'] != shape or value['real']['dtype'] not in ('float64','float32') or value['imaginary']['dtype'] not in ('float64','float32'):
                    raise ProtocolError('complex channels must share the captured frequency axis')
                if value.get('phaseValidity') and (value['phaseValidity']['shape']!=shape or value['phaseValidity']['dtype']!='uint8'):
                    raise ProtocolError('phase validity must share the captured frequency axis')
            else:
                shape = None
            if shape is not None and (value.get('values', value.get('real'))['shape'] != shape or value['validity']['shape'] != shape or value['validity']['dtype'] != 'uint8'):
                raise ProtocolError('dataset axes/value/validity shapes disagree')
            if kind in ('scalar_band', 'energy_time', 'pressure_time') and value['values']['dtype'] not in ('float64', 'float32'):
                raise ProtocolError('scientific values require floating-point buffers')
            q = value['quantity']
            if kind == 'saved_paths' and q['normalization'] == 'direct_reference' and value['directReferenceId'] is None:
                raise ProtocolError('direct-relative paths require a direct reference')
            if q['normalization'] == 'direct_reference' and kind != 'saved_paths':
                raise ProtocolError('direct reference evidence needs a qualified derivation, outside v1 energy/scalar slice')
            if q['calibration'] == 'qualified' and (q['referenceValue'] is None or q['referenceUnit'] is None):
                raise ProtocolError('qualified calibration requires an explicit reference')
        if 'requestedBandIds' in value:
            _unique(value['requestedBandIds'], 'requested bands')
            if 'methods' in value:_unique([m['configurationId'] for m in value['methods']], 'method configurations')
        if set(('effectiveMethods', 'request', 'inputHash')) <= value.keys():
            if value['context'] != value['request']['context']:
                raise ProtocolError('capture context differs from submitted context')
            requested = set(value['request']['requestedBandIds'])
            axis = {b['id'] for b in value['bandAxis']['bands']}
            if requested != axis:
                raise ProtocolError('capture must retain all requested band definitions')
            configs = {m['configurationId']: m for m in value['request']['methods']}
            if set(configs) != {m['configurationId'] for m in value['effectiveMethods']}:
                raise ProtocolError('effective configurations differ from request')
            for m in value['effectiveMethods']:
                active, excluded = set(m['effectiveBandIds']), set(m['excludedBandIds'])
                if active & excluded or active | excluded != requested:
                    raise ProtocolError('effective/excluded bands must partition the shared selection')
                scopes = m['outputScopes']
                if {o['outputId'] for o in scopes} != set(m['outputIds']) or len(scopes) != len(m['outputIds']) or any(not set(o['receiverIds']) <= set(m['receiverIds']) for o in scopes):
                    raise ProtocolError('invalid per-output receiver correspondence')
                original = configs[m['configurationId']]
                for key in ('capabilityId', 'capabilityVersion', 'outputIds', 'sourceIds', 'receiverIds', 'settings'):
                    if m[key] != original[key]:
                        raise ProtocolError('effective recipe silently changed ' + key)
        if 'state' in value and 'datasetIds' in value and 'capture' in value:
            if value['runId'] != value['capture']['runId'] or value['state'] != 'succeeded' and value['datasetIds'] and not (value['state']=='interrupted' and value.get('failureCode')=='exit_status_unverified' and value['capture']['provenance']['origin']=='imported'):
                raise ProtocolError('job/capture mismatch or premature result adoption')
        for v in value.values():
            _semantics(v)


def assert_command_context(command: dict, current: dict, selection_revision: int | None = None) -> None:
    validate(command, 'Command')
    if 'context' in command and (any(command['context'][k] != current[k] for k in ('documentId','projectId','scenarioId')) or command['op'] not in RESULT_READ_OPS|{'project.get'} and command['context']['revision'] != current['revision']):
        raise ProtocolError('refresh before retrying a stale command', code='stale_context')
    if command['op'] == 'selection.set' and command['args']['expectedSelectionRevision'] != selection_revision:
        raise ProtocolError('selection changed in another view', code='stale_selection')
    def refs(v):
        if isinstance(v, dict):
            if 'entityId' in v and (v['projectId'] != current['projectId'] or v['scenarioId'] != current['scenarioId']):
                raise ProtocolError('entity belongs to another context')
            for item in v.values(): refs(item)
        elif isinstance(v, list):
            for item in v: refs(item)
    refs(command['args'])
    if command['op'] == 'material.assign':
        if command['args']['material']['kind'] != 'material' or any(e['kind'] != 'surface' for e in command['args']['surfaces']):
            raise ProtocolError('material assignment requires material and surface references')
        _unique(command['args']['surfaces'], 'assignment targets')
    if command['op'] in ('job.submit', 'job.retry') and 'request' in command['args'] and command['args']['request']['context'] != current:
        raise ProtocolError('run request is stale', code='stale_context')


def accepts_page(page: dict, query: dict) -> bool:
    validate(page, 'ResultPage')
    return all(page[k] == query[k] for k in ('datasetId', 'runId', 'queryId', 'generation', 'bandId')) and page.get('frequencySelection') == query.get('frequencySelection')


def verify_buffer(data: bytes, descriptor: dict) -> None:
    validate(descriptor, 'BufferRef')
    if len(data) != descriptor['bytes'] or sha256(data).hexdigest() != descriptor['sha256']:
        raise ProtocolError('buffer integrity failed')


def validate_page_values(page: dict, dataset: dict) -> None:
    validate(page, 'ResultPage'); validate(dataset, 'Dataset')
    if page['datasetId'] != dataset['datasetId'] or page['runId'] != dataset['runId']:
        raise ProtocolError('page belongs to another dataset')
    if dataset['kind'] == 'unavailable' or page['bandId'] not in {b['id'] for b in dataset['bandAxis']['bands']}:
        raise ProtocolError('selected band is unavailable')
    if dataset['kind'] == 'energy_time' and any(v is not None and v < 0 for v in page['values']):
        raise ProtocolError('energy samples cannot be negative')


TERMINAL = {'succeeded', 'cancelled', 'failed', 'interrupted'}
_NEXT = {'queued': {'validating', 'cancelled'}, 'validating': {'preparing'},
         'preparing': {'meshing', 'running'}, 'meshing': {'running'},
         'running': {'postprocessing'}, 'postprocessing': {'succeeded'},
         'cancelling': {'cancelled', 'failed', 'interrupted'}}


def assert_job_transition(old: str, new: str) -> None:
    if old not in set(_NEXT) | TERMINAL or new not in set(_NEXT) | TERMINAL:
        raise ProtocolError('unknown job state')
    allowed = _NEXT.get(old, set()) | ({'failed', 'interrupted', 'cancelling'} if old not in TERMINAL and old != 'cancelling' else set())
    if new not in allowed:
        raise ProtocolError('invalid job transition')


def resolve_request(request: dict, capabilities: list[dict], receiver_domains: dict[str, str]) -> list[dict]:
    """Resolve one shared band selection without silently changing requested inputs.

    Entity existence/domain, materials, geometry and native recipe applicability
    are checked by the document/engine adapter before queueing, not inferred here.
    """
    validate(request, 'CalculationRequest')
    for cap in capabilities: validate(cap, 'MethodCapability')
    _unique([c['capabilityId'] for c in capabilities], 'capabilities')
    index = {c['capabilityId']: c for c in capabilities}
    requested = set(request['requestedBandIds']); available = set(); effective = []; definitions = {}
    for method in request['methods']:
        cap = index.get(method['capabilityId'])
        if cap is None or cap['capabilityVersion'] != method['capabilityVersion']:
            raise ProtocolError('capability changed; refresh before submitting', code='conflict')
        if cap['availability'] != 'available' or cap['frequencies']['kind'] != 'bands':
            raise ProtocolError(cap.get('reason') or 'frequency capability unavailable', code='unavailable')
        axis = cap['frequencies']['axis']
        for band in axis['bands']:
            signature = json.dumps([band, axis['bandwidth'], axis['convention']], sort_keys=True)
            if band['id'] in definitions and definitions[band['id']] != signature:
                raise ProtocolError('same band identity has incompatible definitions; explicit conversion required')
            definitions[band['id']] = signature
        bands = {b['id'] for b in axis['bands']}; available |= bands
        chosen = [f for f in request['requestedBandIds'] if f in bands]
        if not chosen: raise ProtocolError('method has no supported selected bands')
        outputs = {o['outputId']: o for o in cap['outputs']}
        if any(o not in outputs or outputs[o]['availability'] != 'available' for o in method['outputIds']):
            raise ProtocolError('requested output unavailable', code='unavailable')
        specs = {s['key']: s for s in cap['settings']}; values = {s['key']: s['value'] for s in method['settings']}
        _unique([s['key'] for s in method['settings']], 'settings')
        if set(values)-set(specs) or any(s['required'] and s['key'] not in values for s in specs.values()):
            raise ProtocolError('unknown or missing required method setting')
        for key, value in values.items():
            spec = specs[key]
            if spec['readOnly'] or (spec['valueType'] == 'number' and type(value) not in (int,float)) or (spec['valueType'] == 'string' and type(value) is not str) or (spec['valueType'] == 'boolean' and type(value) is not bool):
                raise ProtocolError('invalid or read-only setting')
            if type(value) in (int,float) and (spec['minimum'] is not None and value < spec['minimum'] or spec['maximum'] is not None and value > spec['maximum']):
                raise ProtocolError('setting out of range')
            if spec['choices'] and value not in spec['choices']: raise ProtocolError('unsupported setting value')
        for key in ('outputIds','sourceIds','receiverIds'): _unique(method[key], key)
        if any(r not in receiver_domains for r in method['receiverIds']):
            raise ProtocolError('receiver identity/domain is unresolved')
        scopes = []
        for output in method['outputIds']:
            domain = outputs[output]['receiverDomain']; receivers = [r for r in method['receiverIds'] if receiver_domains[r] == domain]
            if not receivers: raise ProtocolError('output has no compatible selected receivers')
            scopes.append({'outputId':output, 'receiverDomain':domain, 'receiverIds':receivers})
        effective.append({**method, 'outputScopes':scopes, 'methodId':cap['methodId'], 'effectiveBandIds':chosen,
                          'excludedBandIds':[f for f in request['requestedBandIds'] if f not in bands]})
    if requested-available: raise ProtocolError('bands unsupported by every selected method')
    return effective
