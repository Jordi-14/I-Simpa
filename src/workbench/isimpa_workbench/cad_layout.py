"""ASCII DXF deployment annotations: groups and real native receiving domains."""
import copy,hashlib,json,math,re,uuid,xml.etree.ElementTree as ET
from .contracts import ValidationError,EntityKind,EditCommand
from .model import NS,_ENTITY
from .mapping_polygon import basis,local,inside,cover_rectangle,triangulate
WB='{'+NS+'}'

def records(data):
 if data.startswith(b'AutoCAD Binary DXF'):raise ValidationError('Export an ASCII DXF for CAD layout import')
 if len(data)>64*1024*1024:raise ValidationError('CAD reference exceeds 64 MiB')
 try:lines=data.decode('utf-8-sig').splitlines()
 except UnicodeDecodeError:lines=data.decode('cp1252').splitlines()
 if len(lines)%2:raise ValidationError('DXF group-code pairs are incomplete')
 try:pairs=[(int(lines[i].strip()),lines[i+1].strip()) for i in range(0,len(lines),2)]
 except ValueError as e:raise ValidationError('Invalid DXF group code') from e
 section='';result=[];current=None;i=0
 while i<len(pairs):
  code,value=pairs[i]
  if code==0 and value=='SECTION':
   if current:result.append(current);current=None
   if i+1>=len(pairs) or pairs[i+1][0]!=2:raise ValidationError('DXF section has no name')
   section=pairs[i+1][1];i+=2;continue
  if code==0 and value=='ENDSEC':
   if current:result.append(current);current=None
   section='';i+=1;continue
  if code==0:
   if current:result.append(current)
   current={'type':value,'section':section,'pairs':[]}
  elif current:current['pairs'].append((code,value))
  i+=1
 if current:result.append(current)
 return result

def parse_layout(data, unit_override=None):
 from .cad_dxf import parse_layout as read_dxf
 return read_dxf(data, unit_override)

def group_match(document,layout):
 boundaries={e['handle']:e for e in layout['boundaries']};geometry=document.geometry();owned={}
 for f in geometry.faces:
  if f.entity_id:owned.setdefault(f.entity_id,set()).update(f.vertices)
 prepared=[]
 for face in layout['boundaries']:
  b=basis(face['points']);normal=(b[1][1]*b[2][2]-b[1][2]*b[2][1],b[1][2]*b[2][0]-b[1][0]*b[2][2],b[1][0]*b[2][1]-b[1][1]*b[2][0]);prepared.append((face,b,normal,[local(p,b) for p in face['points']]))
 result={};warnings=[]
 for entity in document.entities(EntityKind.SURFACE):
  node=document.node_for(entity.ref.entity_id);handle=node.get(WB+'cad_handle')
  if handle in boundaries and layout.get('sourceModelId') and node.get(WB+'cad_source_model')==layout['sourceModelId']:
   result[entity.ref.entity_id]=boundaries[handle];continue
  # Conservative geometry matching; ambiguous layers remain unmatched.
  points=[geometry.vertices[i] for i in owned.get(entity.ref.entity_id,[])];candidates=[]
  for face,b,normal,poly in prepared:
   if points and all(abs(sum((p[i]-b[0][i])*normal[i] for i in range(3)))<1e-4 and inside(local(p,b),poly,1e-5) for p in points):candidates.append(face)
  if len({f['layer'] for f in candidates})==1 and candidates:result[entity.ref.entity_id]=candidates[0]
  else:warnings.append('No unambiguous CAD group for '+entity.label)
 return result,warnings

def receiving_lookup(document, source_model=None):
 result={}
 for e in document.entities(EntityKind.SURFACE_RECEIVER):
  n=document.node_for(e.ref.entity_id)
  if source_model and n.get(WB+'cad_source_model') and source_model!=n.get(WB+'cad_source_model'):continue
  handles=json.loads(n.get(WB+'cad_handles','[]')) or [n.get(WB+'cad_handle')]
  for handle in handles:
   if handle:
    if handle in result and result[handle].ref.entity_id!=e.ref.entity_id:raise ValidationError('Duplicate receiving CAD identity')
    result[handle]=e
 return result

def _receiving_signature(node):
 # Preserve sampling, display settings and opaque extension properties.
 ignored={'wxid',_ENTITY,WB+'cad_handle',WB+'cad_handles',WB+'cad_layer',WB+'cad_source_sha256',WB+'source_parent',WB+'source_areas',WB+'mapping_polygon'}
 def tree(n,root=False):
  attrs=tuple(sorted((k,v) for k,v in n.attrib.items() if k not in ignored and not(root and k=='name')))
  return (n.tag,attrs,(n.text or '').strip(),tuple(tree(c) for c in n if c.tag!='position'))
 return tree(node,True)

def preview_layout(document,data,parsed_layout=None):
 from .receiving_domains import normalise_receiving_areas
 layout=copy.deepcopy(parsed_layout) if parsed_layout is not None else parse_layout(data);matched,warnings=group_match(document,layout);lookup=receiving_lookup(document,layout.get('sourceModelId'))
 def allowed(parts):
  entities={lookup[p['handle']].ref.entity_id for p in parts if p['handle'] in lookup}
  if not entities:return None
  if len(entities)==1:
   n=document.node_for(next(iter(entities)))
   if all(p['handle'] in json.loads(n.get(WB+'cad_handles','[]')) for p in parts):return None
   return 'only part of the original receiving domain is present'
  if len(entities)!=3:return 'the original receiving identity is ambiguous'
  nodes=[document.node_for(lookup[p['handle']].ref.entity_id) for p in parts]
  if len({_receiving_signature(n) for n in nodes})!=1:return 'sampling or other settings differ'
  return None
 raw=len(layout['areas']);layout['areas'],joined,notes=normalise_receiving_areas(layout['areas'],allowed)
 return layout,matched,{'sourceSha256':layout['sha256'],'physicalFaces':len(layout['boundaries']),'receivingAreas':len(layout['areas']),'rawReceivingAreas':raw,'triangularAreasMerged':len(joined),'groups':sorted({e['layer'] for e in layout['boundaries']}),'matchedSurfaces':len(matched),'unmatchedSurfaces':len(document.entities(EntityKind.SURFACE))-len(matched),'warnings':warnings+notes+([] if layout['unitsDeclared'] else ['DXF units are unspecified; current project metre coordinates are assumed.'])}

def apply_layout(document,data,resolution=.5,parsed_layout=None,*,review_geometry=False,receivers_only=False):
 if document.read_only:raise ValidationError('Read-only projects cannot import CAD layout')
 if not math.isfinite(resolution) or not .05<=resolution<=10:raise ValidationError('Use receiver spacing from 0.05 to 10 m')
 layout,matched,report=preview_layout(document,data,parsed_layout)
 if receivers_only:matched={}
 root=document.root;container=root.find('Scene/donnees/recepteurss');created_container=False
 if container is None:
  parent=root.find('Scene/donnees')
  if parent is None:raise ValidationError('Native scene has no data section')
  container=ET.Element('recepteurss',name='Surface receivers',eid='11',wxid='0');created_container=True
 nextid=max(int(n.get('wxid','0')) for n in root.iter() if n.get('wxid','0').isdigit())+1
 def node(tag,**attrs):
  nonlocal nextid
  n=ET.Element(tag,**{k:str(v) for k,v in attrs.items()},wxid=str(nextid));nextid+=1;return n
 if created_container:container.set('wxid',str(nextid));nextid+=1
 existing=receiving_lookup(document,layout.get('sourceModelId'))
 additions=[];updates=[];removals=[];aliases={};old_selection=document.selection.items;old_node_order=tuple(document._nodes)
 def metadata(area,old=None):
  values={'cad_handle':area['handle'],'group_path':area['group'],'cad_layer':area['layer'],'cad_source_sha256':layout['sha256'],'cad_source_model':layout.get('sourceModelId',''),'mapping_polygon':json.dumps(area['points'],separators=(',',':'))}
  if area.get('sourceParent'):values['source_parent']=area['sourceParent']
  if area.get('handles'):
   values['cad_handles']=json.dumps(area['handles'],separators=(',',':'))
   sources=[]
   for source in area['sourceAreas']:
    record=dict(source);e=existing.get(source['handle'])
    if e and len({existing[h].ref.entity_id for h in area['handles'] if h in existing})>1:
     record.update({'entityId':e.ref.entity_id,'nativeId':e.native_key,'xml':ET.tostring(document.node_for(e.ref.entity_id),encoding='unicode')})
    sources.append(record)
   values['source_areas']=old.get(WB+'source_areas') if old is not None and old.get(WB+'cad_handles') else json.dumps(sources,separators=(',',':'))
  return values
 for area in layout['areas']:
  if area['handle'] in existing:
   keeper=existing[area['handle']];old=document.node_for(keeper.ref.entity_id)
   members={existing[h].ref.entity_id:existing[h] for h in area.get('handles',[area['handle']]) if h in existing}
   merging=len(members)>1
   if merging:
    if len(members)!=3:raise ValidationError('Receiving partition is incomplete')
    for source in area['sourceAreas']:
     e=existing[source['handle']];node0=document.node_for(e.ref.entity_id)
     if json.loads(node0.get(WB+'mapping_polygon','[]'))!=source['points']:raise ValidationError('A receiving part changed geometry; explicit reconciliation is required')
     if e.ref.entity_id!=keeper.ref.entity_id:
      parent=document._parents[node0];removals.append((node0,e.ref.entity_id,parent,list(parent).index(node0),document._nodes[e.ref.entity_id]));aliases[e.ref.entity_id]=keeper.ref.entity_id
    for prefix,point in zip(['verta','vertb','vertc'],cover_rectangle(area['points'])):
     for axis,value in zip('xyz',point):
      child=old.find(f"position[@name='{prefix}']/p[@name='{axis}']");updates.append((child,'value',child.get('value'),repr(value)))
   elif json.loads(old.get(WB+'mapping_polygon','[]'))!=area['points']:
    if not review_geometry:raise ValidationError('A receiving area changed geometry; explicit geometry reconciliation is required')
    from .native_planar import polygon
    polygon(area['points'],json.loads(old.get(WB+'mapping_holes','[]')))
    for prefix,point in zip(['verta','vertb','vertc'],cover_rectangle(area['points'])):
     for axis,value in zip('xyz',point):
      child=old.find(f"position[@name='{prefix}']/p[@name='{axis}']");updates.append((child,'value',child.get('value'),repr(value)))
   attrs={'name':area['name'],**{WB+k:v for k,v in metadata(area,old).items()}}
   for key,value in attrs.items():updates.append((old,key,old.get(key),value))
   continue
  n=node('recepteurscoupe',name=area['name'],eid=97);uid=str(uuid.uuid5(uuid.UUID(document.project_id),'cad-area:'+layout.get('sourceModelId','')+':'+area['handle']));n.set(_ENTITY,uid)
  n.set(WB+'sampling_estimator','spps-polygon-area-v1')
  for key,val in metadata(area).items():n.set(WB+key,val)
  for prefix,point in zip(['verta','vertb','vertc'],cover_rectangle(area['points'])):
   position=node('position',name=prefix,eid=22,label=prefix)
   for axis,value in zip('xyz',point):position.append(node('p',name=axis,eid=25,label=axis,value=repr(value),pr=6))
   n.append(position)
  prop=node('prop',name='Properties',eid=98);prop.append(node('p',name='resolution',eid=25,label='Grid spacing (m)',ex=1,value=resolution,pr=3,minValue=.05));prop.append(node('p',name='enabled',eid=26,label='Enabled',value=1));n.append(prop)
  display=node('rendu',name='Display',eid=99)
  for key,label,value in [('showplane','Show the grid',1),('showlabels','Show vertices name',0)]:display.append(node('p',name=key,eid=26,label=label,value=value))
  display.append(node('p',name='planecolor',eid=21,label='Cut color',r=114,g=175,b=212));n.append(display);additions.append((n,uid))
 for eid,face in matched.items():
  n=document.node_for(eid)
  for key,value in {'group_path':n.get(WB+'group_path',face['layer']) if n.get(WB+'cad_layer')==face['layer'] else face['layer'],'cad_handle':face['handle'],'cad_layer':face['layer'],'cad_source_sha256':layout['sha256'],'cad_source_model':layout.get('sourceModelId','')}.items():updates.append((n,WB+key,n.get(WB+key),value))
 reference=document.base_prefix+'workbench/cad-references/'+layout['sha256']+'.dxf';previous=document._extension_assets.get(reference)
 def apply():
  document._extension_assets[reference]=data
  if created_container:root.find('Scene/donnees').append(container);document._parents[container]=root.find('Scene/donnees')
  for n,uid in additions:
   container.append(n);document._nodes[uid]=(n,EntityKind.SURFACE_RECEIVER,'project');document._node_ids[n]=uid;document._parents[n]=container
   for p in n.iter():
    for child in p:document._parents[child]=p
  for n,key,old,new in updates:n.set(key,new)
  for n,uid,parent,index,record in removals:
   parent.remove(n);document._nodes.pop(uid);document._node_ids.pop(n)
   for child in n.iter():document._parents.pop(child,None)
  if aliases:document.selection.set([document.entity(aliases.get(ref.entity_id,ref.entity_id)).ref for ref in old_selection])
 def undo():
  if previous is None:document._extension_assets.pop(reference,None)
  else:document._extension_assets[reference]=previous
  for n,uid,parent,index,record in sorted(removals,key=lambda r:r[3]):
   parent.insert(index,n);document._nodes[uid]=record;document._node_ids[n]=uid;document._parents[n]=parent
   for p in n.iter():
    for child in p:document._parents[child]=p
  for n,key,old,new in reversed(updates):
   if old is None:n.attrib.pop(key,None)
   else:n.set(key,old)
  for n,uid in additions:
   container.remove(n);document._nodes.pop(uid,None);document._node_ids.pop(n,None)
   for child in n.iter():document._parents.pop(child,None)
  if created_container:root.find('Scene/donnees').remove(container);document._parents.pop(container,None)
  document._nodes={uid:document._nodes[uid] for uid in old_node_order}
  if aliases:document.selection.set(old_selection)
 document.commands.execute(EditCommand('Import CAD groups and receiving areas',apply,undo));report['createdAreas']=len(additions);report['removedPartitions']=len(removals);return report
