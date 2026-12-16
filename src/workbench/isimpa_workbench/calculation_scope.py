"""Calculation-only actor selection; never changes Model activation or geometry."""
import json
from .contracts import EntityKind, ValidationError
from .model import NS
KEY='{'+NS+'}calculation_scope'

def actors(document):
    groups={'sourceIds':[], 'receiverIds':[]}
    for e in document.entities():
        if e.ref.kind not in (EntityKind.SOURCE,EntityKind.POINT_RECEIVER,EntityKind.SURFACE_RECEIVER):continue
        if any(e.properties[k].value is False for k in ('enable','enabled') if k in e.properties):continue
        groups['sourceIds' if e.ref.kind==EntityKind.SOURCE else 'receiverIds'].append(e.ref.entity_id)
    return groups

def current(document):
    available=actors(document)
    try:record=json.loads(document.root.get(KEY,'{}'))
    except (ValueError,TypeError) as error:raise ValidationError('Invalid saved calculation selection') from error
    if not isinstance(record,dict) or record.get('schema',1)!=1:raise ValidationError('Unsupported calculation selection')
    for key in available:
        excluded=record.get('excluded'+key[0].upper()+key[1:],[])
        if not isinstance(excluded,list) or any(not isinstance(i,str) for i in excluded):raise ValidationError('Invalid saved calculation selection')
        available[key]=[i for i in available[key] if i not in excluded]
    return available

def validate(document,scope):
    available=actors(document)
    for key in available:
        values=scope[key]
        if len(values)!=len(set(values)) or not set(values)<=set(available[key]):raise ValidationError('Calculation selection contains duplicate, disabled or unknown '+key)
    return {key:list(scope[key]) for key in available}

def configure(document,scope):
    scope=validate(document,scope);available=actors(document);record={'schema':1}
    previous=json.loads(document.root.get(KEY,'{}'))
    for key,ids in available.items():
        name='excluded'+key[0].upper()+key[1:]
        # Keep exclusions of disabled objects; new active objects default to included.
        record[name]=sorted((set(previous.get(name,[]))-set(ids)) | (set(ids)-set(scope[key])))
    text=json.dumps(record,sort_keys=True,separators=(',',':'))
    if text!=document.root.get(KEY):document._execute_deltas('Choose calculation sources and receivers',[(document.root,KEY,document.root.get(KEY),text)])
