"""Project material and spectrum exchange with preserved source definitions."""
import csv,io,json,re,math
from .contracts import ValidationError,EntityKind
from .native_edit import clone_material,update_entity

def metadata_property(doc,eid,name,value,label=None):
 from .model import NS
 from .contracts import EditCommand
 from .authoring import allocator,register,unregister
 import xml.etree.ElementTree as ET
 if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,80}',name):raise ValidationError('Use a simple metadata field name')
 entity=doc.entity(eid)
 if entity.ref.kind!=EntityKind.MATERIAL or doc._nodes[eid][2]!='project':raise ValidationError('Copy a material into the user library first')
 if name in ('density','resistivity') and (type(value) not in (int,float) or not math.isfinite(value) or value<=0):raise ValidationError('Density and flow resistivity must be positive finite values')
 key='metadata.'+name
 if key in entity.properties:update_entity(doc,eid,{key:value});return
 wrapper=doc.parent_for(doc.node_for(eid));parent=next((n for n in wrapper if n.tag in ('property','prop')),None)
 if parent is None:raise ValidationError('The material metadata container is unavailable')
 typ='26' if type(value) is bool else '25' if type(value) in (float,int) else '20' if type(value) is str else None
 if typ is None or type(value) in (int,float) and not math.isfinite(value):raise ValidationError('Use a finite number, boolean or text metadata value')
 node=ET.Element('p',name=name,eid=typ,label=label or name,**({'textValue':value} if typ=='20' else {'value':str(int(value)) if typ=='26' else str(value)}));allocator(doc)(node,False)
 if name in ('density','resistivity'):node.set('minValue','1e-12')
 doc.commands.execute(EditCommand('Add material metadata',lambda:(parent.append(node),register(doc,node,parent)),lambda:(parent.remove(node),unregister(doc,node))))

def import_materials(doc,data,format,name):
 text=data.decode('utf-8-sig');items=[];format=format.lower()
 if format in ('json','isimpa'):
  value=json.loads(text);items=value.get('materials',[]) if isinstance(value,dict) else value
  if not isinstance(items,list):raise ValidationError('Use a material array or an object with a materials array')
 elif format in ('odeon','li8'):
  lines=iter(l.strip() for l in text.splitlines() if l.strip())
  for line in lines:
   m=re.match(r'(\d+)\s*(.*)',line)
   if not m:continue
   vals=[float(v) for v in next(lines).split()]
   if len(vals)!=8:raise ValidationError('ODEON LI8 absorption requires eight octave values')
   items.append({'name':m[1]+' '+m[2],'absorption':dict(zip([63,125,250,500,1000,2000,4000,8000],vals)),'reference':name})
 elif format in ('catt','txt'):
  for line in text.splitlines():
   m=re.match(r'\s*([^;].*?)\s*=\s*<([^>]+)>(?:\s*L)?(?:\s*<([^>]+)>)?',line)
   if m:
    vals=[float(v)/100 for v in m[2].split()];bands={6:[125,250,500,1000,2000,4000],8:[63,125,250,500,1000,2000,4000,8000],10:[31,63,125,250,500,1000,2000,4000,8000,16000]}.get(len(vals))
    if not bands:raise ValidationError('Use CATT material rows with 6, 8 or 10 octave values')
    item={'name':m[1],'absorption':dict(zip(bands,vals)),'reference':name}
    if m[3]:item['scattering']=dict(zip(bands,[float(v)/100 for v in m[3].split()]))
    items.append(item)
 else:raise ValidationError('Choose JSON, CATT text or ODEON LI8')
 if not items or len(items)>500:raise ValidationError('Import between 1 and 500 materials')
 existing={e.label.casefold() for e in doc.materials()};base=next(iter(doc.materials()))
 with doc.commands.transaction('Import material library'):
  for item in items:
   label=str(item.get('name','Material'));unique=label;i=2
   while unique.casefold() in existing:unique=label+' '+str(i);i+=1
   existing.add(unique.casefold());eid=clone_material(doc,base.ref.entity_id,unique);entity=doc.entity(eid);changes={}
   for field,column in [('absorption','absorb'),('scattering','diffusion')]:
    values={float(f):float(v) for f,v in item.get(field,{}).items()}
    if field=='absorption' and not values:raise ValidationError('Material absorption values are required')
    if any(not math.isfinite(v) or not 0<=v<=1 for v in values.values()):raise ValidationError('Material coefficients must be finite values from zero to one')
    fs=sorted(values)
    for key in entity.properties:
     if not key.endswith('.'+column) or not fs:continue
     f=float(key.split('.')[0]);lo=max((x for x in fs if x<=f),default=fs[0]);hi=min((x for x in fs if x>=f),default=fs[-1]);v=values[lo] if hi==lo else values[lo]+(values[hi]-values[lo])*(math.log(f/lo)/math.log(hi/lo));changes[key]=v
   for key in ('reference','description'):
    p='metadata.'+key
    if p in entity.properties:changes[p]=str(item.get(key,''))
   update_entity(doc,eid,changes)
   # Our JSON export preserves every supported native property, not only α/s.
   extra={}
   for prop in item.get('properties',[]):
    key=prop['key'];value=prop['value']
    if key.startswith('metadata.') and key not in doc.entity(eid).properties:metadata_property(doc,eid,key.split('.',1)[1],value,prop.get('label'))
    if key in doc.entity(eid).properties:extra[key]=value
   if extra:update_entity(doc,eid,extra)
 # Original bytes remain with the project as import provenance.
 key=doc.base_prefix+'workbench/library-imports/'+__import__('hashlib').sha256(data).hexdigest()+'.'+format;before=doc._extension_assets.get(key)
 from .contracts import EditCommand
 doc.commands.execute(EditCommand('Retain imported material definitions',lambda:doc._extension_assets.__setitem__(key,data),lambda:doc._extension_assets.pop(key,None) if before is None else doc._extension_assets.__setitem__(key,before)))
