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

def parse_layout(data,unit_override=None):
 raw=records(data);layers={};units=None
 # Header variables are stored in the SECTION payload; inspect raw pairs for INSUNITS.
 text=data.decode('utf-8-sig',errors='replace').splitlines()
 for i in range(0,len(text)-3,2):
  if text[i].strip()=='9' and text[i+1].strip()=='$INSUNITS' and text[i+2].strip()=='70':units=int(text[i+3]);break
 if unit_override not in (None,'m','mm','cm','ft','in'):raise ValidationError('Unsupported drawing units')
 if unit_override is None and units not in (0,6,None):raise ValidationError('CAD layout import currently requires metre coordinates ($INSUNITS=6)')
 for r in raw:
  p=dict(r['pairs'])
  if r['type']=='LAYER':layers[p.get(2,'0')]={'frozen':int(p.get(70,'0'))&1!=0,'off':int(p.get(62,'7'))<0}
 entities=[];current=None
 for r in raw:
  if r['section']!='ENTITIES':continue
  p=dict(r['pairs']);kind=r['type']
  if kind=='VERTEX' and current is not None:
   current['points'].append([float(p.get(c,'0')) for c in (10,20,30)]);continue
  if kind=='SEQEND':current=None;continue
  if kind not in ('3DFACE','POLYLINE'):
   if kind in ('INSERT','MESH','3DSOLID','LWPOLYLINE'):raise ValidationError('Unsupported spatial DXF entity for automatic layout import: '+kind)
   continue
  layer=p.get(8,'0');state=layers.get(layer,{});xdata=[];active=False
  for c,v in r['pairs']:
   if c==1001:active=v=='AE_EASE_SETUP'
   elif active and c in (1000,1040):xdata.append(v)
  role=xdata[1] if len(xdata)>1 and xdata[0]=='v1' else None
  receiving=layer.upper()=='EASE-AREAS' or role=='RECEIVER'
  if not receiving and (state.get('frozen') or state.get('off') or p.get(60)=='1'):continue
  if not p.get(5):raise ValidationError('CAD spatial entities must retain handles')
  e={'handle':p[5],'layer':layer,'role':role,'group':xdata[4] if receiving and len(xdata)>4 else layer,'name':xdata[2] if receiving and len(xdata)>2 else layer+' · '+p[5],'receiving':receiving,'points':[],'xdata':xdata,'sourceParent':xdata[3] if receiving and role=='RECEIVER' and len(xdata)>3 else None}
  if kind=='3DFACE':
   e['points']=[[float(p.get(c+j,'0')) for c in (10,20,30)] for j in range(4)]
   if e['points'][-1]==e['points'][-2]:e['points'].pop()
  else:
   flags=int(p.get(70,'0'))
   if flags&64 or not flags&1:raise ValidationError('Only closed 3D polylines are supported for CAD layout import')
   current=e
  entities.append(e)
 scale={'m':1.,'mm':.001,'cm':.01,'ft':.3048,'in':.0254}.get(unit_override,1.)
 for e in entities:
  if scale!=1:e['points']=[[v*scale for v in p] for p in e['points']]
  if len(e['name'])>512 or len(e['group'])>2048 or len(e['layer'])>2048:raise ValidationError('CAD name or group exceeds native layout limits')
  if e['points'] and e['points'][0]==e['points'][-1]:e['points'].pop()
  if len(e['points'])<3 or any(not math.isfinite(x) for p in e['points'] for x in p):raise ValidationError('Invalid CAD polygon')
  b=basis(e['points']);triangulate([local(p,b) for p in e['points']])
 if len({e['handle'] for e in entities})!=len(entities):raise ValidationError('Duplicate CAD entity handles')
 if not entities:raise ValidationError('No supported CAD faces or receiving areas found')
 return {'sha256':hashlib.sha256(data).hexdigest(),'units':'m','unitsDeclared':units==6,'boundaries':[e for e in entities if not e['receiving']],'areas':[e for e in entities if e['receiving']]}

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
  if handle in boundaries:result[entity.ref.entity_id]=boundaries[handle];continue
  # Conservative geometry matching; ambiguous layers remain unmatched.
  points=[geometry.vertices[i] for i in owned.get(entity.ref.entity_id,[])];candidates=[]
  for face,b,normal,poly in prepared:
   if points and all(abs(sum((p[i]-b[0][i])*normal[i] for i in range(3)))<1e-4 and inside(local(p,b),poly,1e-5) for p in points):candidates.append(face)
  if len({f['layer'] for f in candidates})==1 and candidates:result[entity.ref.entity_id]=candidates[0]
  else:warnings.append('No unambiguous CAD group for '+entity.label)
 return result,warnings

def receiving_lookup(document):
 result={}
 for e in document.entities(EntityKind.SURFACE_RECEIVER):
  n=document.node_for(e.ref.entity_id)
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
 layout=copy.deepcopy(parsed_layout) if parsed_layout is not None else parse_layout(data);matched,warnings=group_match(document,layout);lookup=receiving_lookup(document)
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

def apply_layout(document,data,resolution=.5,parsed_layout=None):
 if document.read_only:raise ValidationError('Read-only projects cannot import CAD layout')
 if not math.isfinite(resolution) or not .05<=resolution<=10:raise ValidationError('Use receiver spacing from 0.05 to 10 m')
 layout,matched,report=preview_layout(document,data,parsed_layout);root=document.root;container=root.find('Scene/donnees/recepteurss');created_container=False
 if container is None:
  parent=root.find('Scene/donnees')
  if parent is None:raise ValidationError('Native scene has no data section')
  container=ET.Element('recepteurss',name='Surface receivers',eid='11',wxid='0');created_container=True
 nextid=max(int(n.get('wxid','0')) for n in root.iter() if n.get('wxid','0').isdigit())+1
 def node(tag,**attrs):
  nonlocal nextid
  n=ET.Element(tag,**{k:str(v) for k,v in attrs.items()},wxid=str(nextid));nextid+=1;return n
 if created_container:container.set('wxid',str(nextid));nextid+=1
 existing=receiving_lookup(document)
 additions=[];updates=[];removals=[];aliases={};old_selection=document.selection.items;old_node_order=tuple(document._nodes)
 def metadata(area,old=None):
  values={'cad_handle':area['handle'],'group_path':area['group'],'cad_layer':area['layer'],'cad_source_sha256':layout['sha256'],'mapping_polygon':json.dumps(area['points'],separators=(',',':'))}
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
   elif json.loads(old.get(WB+'mapping_polygon','[]'))!=area['points']:raise ValidationError('A receiving area changed geometry; explicit geometry reconciliation is required')
   attrs={'name':area['name'],**{WB+k:v for k,v in metadata(area,old).items()}}
   for key,value in attrs.items():updates.append((old,key,old.get(key),value))
   continue
  n=node('recepteurscoupe',name=area['name'],eid=97);uid=str(uuid.uuid5(uuid.UUID(document.project_id),'cad-area:'+area['handle']));n.set(_ENTITY,uid)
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
  for key,value in {'group_path':n.get(WB+'group_path',face['layer']) if n.get(WB+'cad_layer')==face['layer'] else face['layer'],'cad_handle':face['handle'],'cad_layer':face['layer'],'cad_source_sha256':layout['sha256']}.items():updates.append((n,WB+key,n.get(WB+key),value))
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
