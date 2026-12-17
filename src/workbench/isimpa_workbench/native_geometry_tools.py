"""Geometry format intake, staged identity matching, and atomic native revisions."""
from pathlib import Path
from collections import defaultdict,Counter
import copy,hashlib,io,json,math,struct,uuid,xml.etree.ElementTree as ET
from .contracts import ValidationError,EditCommand,EntityKind
from .authoring import allocator,register,unregister,point,label,write_mesh,geometry_diagnostics
from .model import NS
WB='{'+NS+'}'
SCALE={'m':1,'mm':.001,'cm':.01,'ft':.3048,'in':.0254}

def decode(data,format,units='m'):
 format=format.lower().lstrip('.');records=[];master_scale=1.
 def add(points,group='',handle=None,persistent=False):
  ps=[point(p) for p in points]
  if len(ps)>=4 and ps[-1]==ps[-2]:ps.pop()
  records.append({'name':group or format.upper(),'layer':group or format.upper(),'handle':handle or '', 'persistent':persistent,'points':ps})
 if format=='dxf':
  from .cad_layout import parse_layout
  from .geometry_intake import declared_units
  units=declared_units(data) if units=='from_file' else units
  if units not in SCALE:raise ValidationError('Select the drawing units')
  layout=parse_layout(data,units)
  for r in layout['boundaries']:
   add(r['points'],r['layer'],r.get('handle'),bool(r.get('sourceModelId')))
   records[-1].update(name=r['name'],sourceModelId=r.get('sourceModelId',''),intakeNotes=layout.get('skipped',{}))
  if records:records[0]['cadLayout']=layout
  # parse_layout already returns metres.
  units='m'
 elif format=='stl':
  if len(data)>=84 and 84+50*struct.unpack_from('<I',data,80)[0]==len(data):
   for off in range(84,len(data),50):add([struct.unpack_from('<3f',data,off+12+i*12) for i in range(3)])
  else:
   ps=[]
   for line in data.decode('utf-8-sig').splitlines():
    p=line.split()
    if p and p[0].lower()=='vertex':ps.append([float(v) for v in p[1:4]])
    if len(ps)==3:add(ps);ps=[]
 elif format=='ply':
  end=data.find(b'end_header')
  if end<0:raise ValidationError('PLY header is missing')
  stop=data.find(b'\n',end)+1;header=data[:stop].decode('ascii');lines=header.splitlines();group_names={}
  for line in lines:
   if line.startswith('comment isimpa_group '):
    _,_,index,value=line.split(' ',3);group_names[int(index)]=json.loads(value)
  mode=next(x.split()[1] for x in lines if x.startswith('format '));elements=[];element=None
  for l in lines:
   p=l.split()
   if p[:1]==['element']:element=[p[1],int(p[2]),[]];elements.append(element)
   elif p[:1]==['property']:element[2].append(p[1:])
  types={'char':'b','int8':'b','uchar':'B','uint8':'B','short':'h','int16':'h','ushort':'H','uint16':'H','int':'i','int32':'i','uint':'I','uint32':'I','float':'f','float32':'f','double':'d','float64':'d'};rows=iter(data[stop:].decode().splitlines()) if mode=='ascii' else None;offset=stop;verts=[];faces=[];native_layers=[]
  for name,count,props in elements:
   for _ in range(count):
    values={};tokens=iter(next(rows).split()) if rows else None
    def number(typ):
     nonlocal offset
     if tokens is not None:return float(next(tokens)) if types[typ] in 'fd' else int(next(tokens))
     fmt=('>' if mode=='binary_big_endian' else '<')+types[typ];v=struct.unpack_from(fmt,data,offset)[0];offset+=struct.calcsize(fmt);return v
    for p in props:
     if p[0]=='list':n=number(p[1]);values[p[3]]=[number(p[2]) for i in range(n)]
     else:values[p[1]]=number(p[0])
    if name=='vertex':verts.append([values[a] for a in 'xyz'])
    elif name=='face':faces.append(values)
    elif name=='layer':native_layers.append(bytes(values.get('layer_name',[])).decode('utf-8',errors='replace'))
  for i,r in enumerate(faces):
   key=r.get('layer_id',r.get('material_index',r.get('group','PLY')));metadata=group_names.get(key,{})
   if type(key) is int and 0<=key<len(native_layers):metadata={'name':native_layers[key],'layer':native_layers[key],**metadata}
   add([verts[v] for v in r.get('vertex_indices',r.get('vertex_index',[]))],metadata.get('name',str(key)),str(i));records[-1]['layer']=metadata.get('layer',str(key))
 elif format in ('poly','asc','nff','mesh'):
  lines=[l.split('#')[0].strip() for l in data.decode('utf-8-sig').splitlines()];lines=iter(l for l in lines if l);verts={}
  if format=='poly':
   n,dim,*_=map(int,next(lines).split())
   if dim!=3:raise ValidationError('Use a 3D POLY file')
   if n==0:raise ValidationError('A POLY file requiring a separate .node file must be bundled before import')
   for i in range(n):r=next(lines).split();verts[int(r[0])]=[float(v) for v in r[1:4]]
   n,*_=map(int,next(lines).split())
   for i in range(n):
    r=next(lines).split();loops,holes=int(r[0]),int(r[1])
    rings=[]
    for _ in range(loops):
     p=list(map(int,next(lines).split()));rings.append([verts[v] for v in p[1:p[0]+1]])
    hole_points=[[float(v) for v in next(lines).split()[1:4]] for _ in range(holes)]
    if len(rings)==1 and not holes:add(rings[0],'POLY',str(i))
    else:
     from .native_planar import polygon,triangles,geometry_library
     from .mapping_polygon import basis,local
     frame=basis(rings[0]);shapes=[polygon(ring,frame=frame)[0] for ring in rings];engine=geometry_library();filled=[]
     # TetGen facet polygons are boundary loops, not implicit holes. Split
     # their linework into cells and remove only cells with declared hole seeds.
     linework=engine.union_all([shape.boundary for shape in shapes]);cells=list(engine.get_parts(engine.polygonize(engine.get_parts(linework))))
     removed=set()
     for hp in hole_points:
      hole_seed=engine.Point(local(hp,frame));owners=[j for j,cell in enumerate(cells) if cell.contains(hole_seed)]
      if len(owners)!=1:raise ValidationError('POLY facet hole seed is outside its loops or lies on a boundary')
      removed.add(owners[0])
     domain=engine.union_all([cell for j,cell in enumerate(cells) if j not in removed])
     for tri in triangles(domain,frame):add(tri,'POLY',str(i))
   if int(next(lines).split()[0])!=0:raise ValidationError('POLY volume holes cannot be imported as acoustic boundaries silently')
  elif format=='nff':
   for l in lines:
    r=l.split()
    if r[0]=='p':add([[float(v) for v in next(lines).split()[:3]] for _ in range(int(r[1]))])
    elif r[0]=='pp':raise ValidationError('NFF smooth patches require explicit tessellation')
  elif format=='mesh':
   for l in lines:
    if l=='Vertices':
     for i in range(int(next(lines))):verts[i+1]=[float(v) for v in next(lines).split()[:3]]
    elif l in ('Triangles','Quadrilaterals'):
     size=3 if l=='Triangles' else 4
     for i in range(int(next(lines))):r=next(lines).split();add([verts[int(v)] for v in r[:size]],r[size] if len(r)>size else 'MESH')
  else:
   for l in lines:
    r=l.split()
    if len(r)==9:add([[float(v) for v in r[i:i+3]] for i in (0,3,6)])
    else:raise ValidationError('ASC intake expects one triangle as nine XYZ numbers per row')
 elif format=='bin':
  from .legacy_geometry import read_scene_mesh
  g=read_scene_mesh(data)
  for f in g.faces:add([g.vertices[i] for i in f.vertices],str(f.group_index))
 elif format=='3ds':
  def chunks(start,end):
   pos=start
   while pos+6<=end:
    kind,size=struct.unpack_from('<HI',data,pos)
    if size<6 or pos+size>end:raise ValidationError('Corrupt 3DS chunk')
    yield kind,pos+6,pos+size;pos+=size
  def mesh(start,end,name):
   vertices=[];faces=[];groups={};matrix=None;uv=[]
   for k,a,b in chunks(start,end):
    if k==0x4110:
     n=struct.unpack_from('<H',data,a)[0];vertices=[struct.unpack_from('<3f',data,a+2+i*12) for i in range(n)]
    elif k==0x4120:
     n=struct.unpack_from('<H',data,a)[0];faces=[struct.unpack_from('<4H',data,a+2+i*8)[:3] for i in range(n)]
     for sub,x,y in chunks(a+2+n*8,b):
      if sub==0x4130:
       z=data.index(0,x,y);mat=data[x:z].decode('cp1252',errors='replace');num=struct.unpack_from('<H',data,z+1)[0]
       for i in range(num):groups[struct.unpack_from('<H',data,z+3+i*2)[0]]=mat
    elif k==0x4140:
     count=struct.unpack_from('<H',data,a)[0];uv=[list(struct.unpack_from('<2f',data,a+2+i*8)) for i in range(count)]
    elif k==0x4160:matrix=struct.unpack_from('<12f',data,a)
   for i,f in enumerate(faces):
    ps=[vertices[v] for v in f]
    # 3DS mesh vertices are stored in scene coordinates. The local matrix is
    # canceled by the native object placement; applying it again moves the mesh twice.
    add(ps,name+(' / '+groups[i] if i in groups else ''),str(i))
    appearance=dict(materials.get(groups.get(i,''),{}))
    if uv and len(uv)==len(vertices):appearance['uvTriangles']=[[uv[v] for v in f]]
    if appearance:records[-1]['appearance']=appearance
  materials={}
  def material(a,b):
   name='';appearance={}
   for kind,x,y in chunks(a,b):
    if kind==0xa000:name=data[x:data.index(0,x,y)].decode('cp1252',errors='replace')
    elif kind==0xa020:
     for color,c,d in chunks(x,y):
      if color in (0x0011,0x0012):appearance['color']=[v/255 for v in data[c:c+3]]
      elif color in (0x0010,0x0013):appearance['color']=list(struct.unpack_from('<3f',data,c))
    elif kind==0xa200:
     for texture,c,d in chunks(x,y):
      if texture==0xa300:appearance['textureName']=data[c:data.index(0,c,d)].decode('cp1252',errors='replace')
   materials[name]=appearance
  def collect(a,b):
   nonlocal master_scale
   for kind,x,y in chunks(a,b):
    if kind in (0x4d4d,0x3d3d):collect(x,y)
    elif kind==0xafff:material(x,y)
    elif kind==0x0100:
     master_scale=struct.unpack_from('<f',data,x)[0]
     if not math.isfinite(master_scale) or master_scale<=0:raise ValidationError('Invalid 3DS master scale')
  collect(0,len(data))
  def visit(a,b,name='3DS'):
   for k,x,y in chunks(a,b):
    if k in (0x4d4d,0x3d3d):visit(x,y,name)
    elif k==0x4000:z=data.index(0,x,y);visit(z+1,y,data[x:z].decode('cp1252',errors='replace'))
    elif k==0x4100:mesh(x,y,name)
  visit(0,len(data))
 else:raise ValidationError('Unsupported geometry format: '+format)
 if units not in SCALE:raise ValidationError('Select supported units')
 if not records or len(records)>200000:raise ValidationError('No supported faces, or more than 200,000 faces')
 for r in records:r['points']=[[v*SCALE[units]*master_scale for v in p] for p in r['points']]
 if format in ('ply','3ds','stl','mesh','bin','asc','poly'):
  grouped={}
  for r in records:
   key=r['name']
   if key not in grouped:grouped[key]={**r,'handle':'','persistent':False,'trianglesM':[]}
   grouped[key]['trianglesM'].append(r['points'])
   if 'appearance' in r and 'uvTriangles' in r['appearance']:
    if grouped[key]['trianglesM'][:-1]:grouped[key]['appearance']['uvTriangles'].extend(r['appearance']['uvTriangles'])
  records=list(grouped.values())
 return records

def flattened(rows):
 return [{**r,'points':tri} for r in rows for tri in r.get('trianglesM',[r['points']])]

def mesh_groups(rows):
 vertices=[];lookup={};groups=[]
 from .mapping_polygon import basis,local,triangulate
 for r in rows:
  faces=[]
  for p in r.get('trianglesM',[r['points']]):
   frame=basis(p);ls=[local(q,frame) for q in p]
   ids=[]
   for q in p:
    key=tuple(q)
    if key not in lookup:lookup[key]=len(vertices);vertices.append(q)
    ids.append(lookup[key])
   faces.extend(tuple(ids[ls.index(q)] for q in tri) for tri in triangulate(ls))
  groups.append((r['name'],faces))
 blocks=[(0,struct.pack('<I',len(vertices))+b''.join(struct.pack('<3f',*p) for p in vertices))]
 for name,ts in groups:
  body=name.encode()[:254].ljust(255,b'\0')+b'\0'+struct.pack('<I',len(ts))
  for t in ts:row=bytearray(32);struct.pack_into('<IIIH',row,0,*t,0);body+=row
  blocks.append((1,body))
 result=struct.pack('<II',1,2);offset=8
 for i,(kind,body) in enumerate(blocks):
  next_offset=offset+12+len(body) if i+1<len(blocks) else 0;result+=struct.pack('<H2xII',kind,0,next_offset)+body;offset=next_offset
 return result,groups

def records(doc):
 try:g=doc.geometry()
 except ValidationError:
  if any(doc.entities(EntityKind.SURFACE)):raise
  return []
 result={}
 for face in g.faces:
  eid=face.entity_id;n=doc.node_for(eid);ps=[list(g.vertices[i]) for i in face.vertices]
  if eid not in result:result[eid]={'name':doc.entity(eid).label,'layer':n.get(WB+'group_path',''),'handle':n.get(WB+'cad_handle',''),'entityId':eid,'persistent':bool(n.get(WB+'cad_source_model')),'sourceModelId':n.get(WB+'cad_source_model',''),'points':ps,'trianglesM':[]}
  result[eid]['trianglesM'].append(ps)
  if n.get(WB+'appearance'):result[eid]['appearance']=json.loads(n.get(WB+'appearance'))
 return list(result.values())

def signature(rows):return tuple(sorted(tuple(sorted(tuple(round(v,6) for v in p) for p in r['points'])) for r in flattened(rows)))

def match(doc,new):
 old=records(doc);by_id=defaultdict(list)
 for r in old:by_id[r['entityId']].append(r)
 answers=[]
 for i,r in enumerate(new):
  exact=[eid for eid,rs in by_id.items() if signature(rs)==signature([r])];stable=[eid for eid,rs in by_id.items() if r.get('persistent') and r.get('handle') and rs[0].get('handle')==r['handle'] and rs[0].get('layer')==r.get('layer')]
  candidates=stable or exact
  answers.append({'index':i,'status':'matched' if len(candidates)==1 else 'ambiguous' if candidates else 'new','previousIds':candidates if len(candidates)==1 else [],'candidates':candidates})
 return answers

def replace_geometry(doc,new,matches=None,reference=None,reference_name=None,reference_overrides=None,revision_evidence=None):
 old=records(doc);old_groups=defaultdict(list)
 for r in old:old_groups[r['entityId']].append(r)
 choices={r['index']:r for r in (matches or [])};resolved=[]
 for answer in match(doc,new):
  c=choices.get(answer['index'],answer)
  if answer['status']=='ambiguous' and answer['index'] not in choices:raise ValidationError('Resolve every ambiguous surface before applying the revision')
  if any(eid not in old_groups for eid in c['previousIds']):raise ValidationError('A reviewed parent surface no longer exists')
  mats={doc.node_for(eid).find("p[@name='idmat']").get('value') for eid in c['previousIds']}
  if len(mats)>1 and not c.get('materialId'):raise ValidationError('A merge with different materials requires an explicit material')
  resolved.append(c)
 uses=Counter(eid for c in resolved for eid in c['previousIds']);fresh=allocator(doc);polys=[];items=[];token=str(uuid.uuid4());assets={};sourcepairs={}
 for i,(r,c) in enumerate(zip(new,resolved)):
  parents=c['previousIds'];eid=parents[0] if len(parents)==1 and uses[parents[0]]==1 else str(uuid.uuid4());r={**r,'entityId':eid};polys.append(r)
 from .native_planar import triangulate as planar_triangles
 for row in polys:row['trianglesM']=[tri for p in row.get('trianglesM',[row['points']]) for tri in ([p] if len(p)==3 else planar_triangles(p))]
 from .native_rebinding import prepare
 binding_pairs=prepare(doc,polys,resolved,old_groups,reference_overrides)
 mesh,groups=mesh_groups(polys)
 for i,(r,c) in enumerate(zip(polys,resolved)):
  parents=c['previousIds'];n=copy.deepcopy(doc.node_for(parents[0])) if parents else ET.Element('gr',name=label(r['name'].replace('/',' · ').replace('\\',' · ').replace(':','-')[:200]),eid='5')
  if not parents:ET.SubElement(n,'p',name='idmat',eid='24',value='-1',label='Material')
  n.set('name',n.get('name') if parents else label(r['name'].replace('/',' · ').replace('\\',' · ').replace(':','-')[:200]));n.set(WB+'entity_id',r['entityId']);n.set(WB+'group_path',n.get(WB+'group_path','') if parents else r.get('layer',''));n.set(WB+'cad_layer',r.get('layer',''));n.set(WB+'cad_handle',r.get('handle',''));n.set(WB+'cad_source_model',r.get('sourceModelId',''));n.set(WB+'parents',json.dumps(parents));n.set('facesFile',f'workbench/geometry/{token}-{i}.finfo');n.attrib.pop('pointer',None)
  appearance=copy.deepcopy(r.get('appearance',{}))
  if appearance:
   texture=appearance.pop('textureData',None)
   if texture is not None:
    suffix=Path(appearance.get('textureName','texture.png')).suffix.lower()
    if suffix not in ('.png','.jpg','.jpeg','.bmp'):raise ValidationError('Unsupported texture image type')
    member='workbench/textures/'+hashlib.sha256(texture).hexdigest()+suffix;assets[doc.base_prefix+member]=texture;appearance['textureMember']=member
   n.set(WB+'appearance',json.dumps(appearance,allow_nan=False))
  else:n.attrib.pop(WB+'appearance',None)
  if c.get('materialId'):n.find("p[@name='idmat']").set('value',doc.entity(c['materialId']).native_key)
  if not parents or r['entityId']!=parents[0]:fresh(n);n.set(WB+'entity_id',r['entityId'])
  ts=groups[i][1];assets[doc.base_prefix+n.get('facesFile')]=struct.pack('<I',len(ts))+b''.join(struct.pack('<ii',i,j) for j in range(len(ts)));items.append(n)
 modelname=f'workbench/geometry/{token}.bin';assets[doc.base_prefix+modelname]=mesh
 if reference:assets[doc.base_prefix+'workbench/geometry-originals/'+hashlib.sha256(reference).hexdigest()+'/'+(reference_name or 'geometry.source')]=reference
 report={'version':1,'previousGeometry':[{'entityId':r['entityId'],'xml':ET.tostring(doc.node_for(r['entityId']),encoding='unicode'),'trianglesM':r['trianglesM']} for r in old],'surfaces':[{'index':i,'entityId':r['entityId'],'parents':resolved[i]['previousIds']} for i,r in enumerate(polys)],'parents':resolved,'removed':[eid for eid in old_groups if eid not in uses],'sourceHash':hashlib.sha256(reference or b'').hexdigest()};report['review']=revision_evidence;assets[doc.base_prefix+f'workbench/geometry-revisions/{token}.json']=json.dumps(report).encode()
 assets[doc.base_prefix+f'workbench/geometry-revisions/{token}-before.bin']=mesh_groups(old)[0] if old else b''
 reference_changes=[]
 for n,newpairs in binding_pairs:
  target=f'workbench/geometry/{token}-reference-{len(reference_changes)}.finfo';assets[doc.base_prefix+target]=struct.pack('<I',len(newpairs))+b''.join(struct.pack('<ii',*p) for p in newpairs);reference_changes.append((n,n.get('facesFile'),target))
 reference_markers=[]
 for owner in dict.fromkeys(owner for owner,_ in (reference_overrides or {}).values()):
  decisions=[decision for candidate,decision in (reference_overrides or {}).values() if candidate is owner]
  unresolved=any(decision['mode']=='unresolved' for decision in decisions)
  if owner.get(WB+'geometry_reference_unresolved'):
   unresolved=unresolved or any(not pairs for node,pairs in binding_pairs if node in set(owner.iter('gr')))
  reference_markers.append((owner,owner.get(WB+'geometry_reference_unresolved'),unresolved))
 # Selection sets follow explicit lineage. Retired IDs remain visible as missing.
 aliases={parent:[r['entityId'] for r,c in zip(polys,resolved) if parent in c['previousIds']] for parent in old_groups}
 sets_member=doc.base_prefix+'workbench/settings/selection-sets.json'
 previous_sets=doc.archive_members().get(sets_member)
 if previous_sets:
  sets=json.loads(previous_sets)
  for item in sets:item['ids']=list(dict.fromkeys(child for eid in item['ids'] for child in aliases.get(eid,[eid]) or [eid]))
  assets[sets_member]=json.dumps(sets,ensure_ascii=False,allow_nan=False).encode()
 registry=(doc._nodes.copy(),doc._node_ids.copy(),doc._parents.copy())
 previous_geometry=doc._geometry
 container=doc.root.find('Scene/donnees/sgroupes');before=list(container);url=next(n for n in doc.root.iter() if n.get('name')=='urlmodel');oldurl=url.get('textValue');previous_revision=doc.root.get(WB+'geometry_revision');beforeassets=doc._extension_assets.copy();selection=doc.selection.items
 def apply():
  for n in list(container):container.remove(n);unregister(doc,n)
  for n in items:container.append(n);register(doc,n,container)
  doc._extension_assets.update(assets)
  for n,before_path,after_path in reference_changes:n.set('facesFile',after_path)
  for owner,_,unresolved in reference_markers:
   if unresolved:owner.set(WB+'geometry_reference_unresolved',token)
   else:owner.attrib.pop(WB+'geometry_reference_unresolved',None)
  doc.root.set(WB+'geometry_revision',f'workbench/geometry-revisions/{token}.json')
  url.set('textValue',modelname);doc._geometry=None;doc.selection.set([doc.entity(eid).ref for eid in dict.fromkeys(child for ref in selection for child in aliases.get(ref.entity_id,[ref.entity_id])) if eid in doc._nodes])
 def undo():
  container[:]=before
  doc._nodes=registry[0].copy();doc._node_ids=registry[1].copy();doc._parents=registry[2].copy()
  doc._extension_assets=beforeassets.copy()
  for n,before_path,after_path in reference_changes:n.set('facesFile',before_path)
  for owner,value,_ in reference_markers:
   if value is None:owner.attrib.pop(WB+'geometry_reference_unresolved',None)
   else:owner.set(WB+'geometry_reference_unresolved',value)
  if previous_revision is None:doc.root.attrib.pop(WB+'geometry_revision',None)
  else:doc.root.set(WB+'geometry_revision',previous_revision)
  url.set('textValue',oldurl);doc._geometry=previous_geometry;doc.selection.set(selection)
 def atomic_apply():
  try:apply()
  except BaseException:
   undo()
   raise
 doc.commands.execute(EditCommand('Apply reviewed geometry revision',atomic_apply,undo));return report

def export_geometry(doc,format,ids=()):
 rows=flattened([r for r in records(doc) if not ids or r['entityId'] in ids]);points=[p for r in rows for p in r['points']];unique=list(dict.fromkeys(tuple(p) for p in points));lookup={p:i for i,p in enumerate(unique)};tris=[[lookup[tuple(p)] for p in r['points']] for r in rows];groups=list(dict.fromkeys(r['entityId'] for r in rows));group_index={g:i for i,g in enumerate(groups)};fmt=format.lower()
 if fmt=='cbin':
  from .native_surface_state import active_geometry
  from .legacy_geometry import read_face_group
  geometry=active_geometry(doc);assignments=[int(doc.entity(f.entity_id).properties['idmat'].value) if f.entity_id else 0 for f in geometry.faces]
  from .native_regions import augmented
  geometry,assignments,fitting_ids,_=augmented(doc,assignments);selected=[(i,f) for i,f in enumerate(geometry.faces) if not ids or f.entity_id in ids];receivers={}
  for receiver in doc.entities(EntityKind.SURFACE_RECEIVER):
   for group in doc.node_for(receiver.ref.entity_id).iter('gr'):
    if group.get('pointer') and group.get('facesFile'):
     for pair in read_face_group(doc.working_member(group.get('facesFile'))):
      if pair in receivers and receivers[pair]!=int(receiver.native_key):raise ValidationError('Overlapping scene receivers cannot share one CBIN face receiver index')
      receivers[pair]=int(receiver.native_key)
  vertex_block=struct.pack('<I',len(geometry.vertices))+b''.join(struct.pack('<3f',*p) for p in geometry.vertices)
  faces=[]
  for index,face in selected:
   faces.append(struct.pack('<4I2i',*face.vertices,assignments[index],receivers.get((face.group_index,face.face_index),-1),fitting_ids[index]))
  body=b'Current scene'.ljust(256,b'\0')+struct.pack('<I',len(faces))+b''.join(faces);offset=8+12+len(vertex_block)
  return struct.pack('<IIH2xII',1,0,0,0,offset)+vertex_block+struct.pack('<H2xII',1,0,0)+body
 if fmt=='bin':return mesh_groups(records(doc) if not ids else [r for r in records(doc) if r['entityId'] in ids])[0]
 if fmt in ('ply','mat.ply'):
  metadata=''.join('comment isimpa_group '+str(i)+' '+json.dumps({'name':next(r['name'] for r in rows if r['entityId']==g),'layer':next(r['layer'] for r in rows if r['entityId']==g)})+'\n' for i,g in enumerate(groups))
  layer_fields='property int layer_id\n' if fmt=='mat.ply' else 'property int material_index\n'
  layer_header=f'element layer {len(groups)}\nproperty list uchar uchar layer_name\n' if fmt=='mat.ply' else ''
  header=f'ply\nformat ascii 1.0\n'+metadata+f'element vertex {len(unique)}\nproperty double x\nproperty double y\nproperty double z\nelement face {len(tris)}\nproperty list uchar int vertex_indices\n'+layer_fields+layer_header+'end_header\n'
  body='\n'.join(' '.join(map(str,p)) for p in unique)+'\n'+'\n'.join('3 '+' '.join(map(str,t))+' '+str(group_index[r['entityId']]) for t,r in zip(tris,rows))+'\n'
  if fmt=='mat.ply':
   for g in groups:
    name=next(r['name'] for r in rows if r['entityId']==g).encode('utf-8')
    if len(name)>255:raise ValidationError('MAT.PLY layer names are limited to 255 UTF-8 bytes; rename the group before this export')
    body+=str(len(name))+' '+' '.join(map(str,name))+'\n'
  return (header+body).encode()
 if fmt=='stl':return ('solid I_Simpa\n'+''.join('facet normal 0 0 0\nouter loop\n'+''.join('vertex '+' '.join(map(str,p))+'\n' for p in r['points'])+'endloop\nendfacet\n' for r in rows)+'endsolid I_Simpa\n').encode()
 if fmt=='poly':return (f'{len(unique)} 3 0 0\n'+'\n'.join(str(i+1)+' '+' '.join(map(str,p)) for i,p in enumerate(unique))+f'\n{len(tris)} 1\n'+'\n'.join('1 0 '+str(group_index[r['entityId']]+1)+'\n3 '+' '.join(str(v+1) for v in t) for t,r in zip(tris,rows))+'\n0\n0\n').encode()
 if fmt=='mesh':return ('MeshVersionFormatted 1\nDimension 3\nVertices\n'+str(len(unique))+'\n'+'\n'.join(' '.join(map(str,p))+' 0' for p in unique)+'\nTriangles\n'+str(len(tris))+'\n'+'\n'.join(' '.join(str(v+1) for v in t)+' '+str(group_index[r['entityId']]+1) for t,r in zip(tris,rows))+'\nEnd\n').encode()
 if fmt=='nff':return ''.join('p 3\n'+'\n'.join(' '.join(map(str,p)) for p in r['points'])+'\n' for r in rows).encode()
 if fmt=='asc':return ('\n'.join(' '.join(str(v) for p in r['points'] for v in p) for r in rows)+'\n').encode()
 if fmt=='json':return json.dumps({'unit':'m','polygons':rows}).encode()
 raise ValidationError('Unsupported scene export format')
