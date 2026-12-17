"""Session estimates stay explicitly stale until the user recalculates them."""
import copy,hashlib,json
from .contracts import EntityKind
from .native_surface_state import active_geometry

def signature(doc):
 g=active_geometry(doc)
 from .native_workspace import retained
 data={'boundaryRoles':retained(doc,'boundary-roles',{}),'vertices':g.vertices,'faces':[(f.vertices,f.entity_id) for f in g.faces],'materials':[(e.native_key,[(k,p.value) for k,p in e.properties.items() if k.endswith('.absorb')]) for e in doc.materials()],'assignments':[(e.ref.entity_id,e.properties['idmat'].value) for e in doc.entities(EntityKind.SURFACE) if 'idmat' in e.properties],'environment':[(k,p.value) for e in doc.entities(EntityKind.OTHER) for k,p in e.properties.items() if k in ('temperature','humidite','pression','absatmo','disable_absatmo_computation')]}
 return hashlib.sha256(json.dumps(data,sort_keys=True,allow_nan=False).encode()).hexdigest()

def query(service,did,doc,space=None,recalculate=False):
 from .native_room import calculate
 cache=getattr(service,'room_estimate_cache',None)
 if cache is None:cache=service.room_estimate_cache={}
 key=(did,space);current=signature(doc)
 if recalculate or key not in cache:
  cache[key]=(current,calculate(doc,space))
  if len(cache)>512:cache.pop(next(iter(cache)))
 saved,report=cache[key];result=copy.deepcopy(report)
 result['notices'].append('Room estimates are up to date.' if saved==current else 'Room estimates are out of date. Recalculate to update geometry, materials and atmospheric changes.')
 return result
